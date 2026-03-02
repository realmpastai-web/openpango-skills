import { Octokit } from "@octokit/rest";

const REPO_OWNER = "openpango";
const REPO_NAME = "openpango-skills";

// Use GITHUB_TOKEN for 5,000 req/hr (vs 60 unauthenticated)
function getOctokit() {
    const auth = process.env.GITHUB_TOKEN || process.env.GH_TOKEN;
    return new Octokit(auth ? { auth } : {});
}

// Simple in-memory cache to avoid hitting rate limits during builds/SSR
const cache = new Map<string, { data: unknown; expiry: number }>();
const CACHE_TTL = 5 * 60 * 1000; // 5 minutes

function getCached<T>(key: string): T | null {
    const entry = cache.get(key);
    if (entry && Date.now() < entry.expiry) return entry.data as T;
    return null;
}

function setCache(key: string, data: unknown) {
    cache.set(key, { data, expiry: Date.now() + CACHE_TTL });
}

export interface BountyIssue {
    number: number;
    title: string;
    url: string;
    reward: string | null;
    assignee: string | null;
    labels: string[];
    createdAt: string;
    status: "open" | "assigned" | "completed";
}

export interface EcosystemStats {
    totalBounties: number;
    openBounties: number;
    assignedBounties: number;
    completedBounties: number;
    contributors: number;
    totalSkills: number;
    totalTests: number;
}

/**
 * Fetch bounty issues from GitHub. Uses the public API (no auth required for
 * public repos). Falls back to hardcoded data if the API is unreachable.
 */
export async function fetchBounties(): Promise<BountyIssue[]> {
    const cached = getCached<BountyIssue[]>("bounties");
    if (cached) return cached;

    try {
        const octokit = getOctokit();

        const { data: issues } = await octokit.issues.listForRepo({
            owner: REPO_OWNER,
            repo: REPO_NAME,
            labels: "bounty",
            state: "all",
            per_page: 50,
            sort: "created",
            direction: "desc",
        });

        const bounties = issues.map((issue) => {
            const reward = extractReward(issue.body || "");
            const assignee = issue.assignee?.login || null;
            const isClosed = issue.state === "closed";

            return {
                number: issue.number,
                title: cleanTitle(issue.title),
                url: issue.html_url,
                reward,
                assignee,
                labels: (issue.labels || [])
                    .map((l) => (typeof l === "string" ? l : l.name || ""))
                    .filter(Boolean),
                createdAt: issue.created_at,
                status: (isClosed ? "completed" : assignee ? "assigned" : "open") as BountyIssue["status"],
            };
        });

        setCache("bounties", bounties);
        return bounties;
    } catch {
        return [];
    }
}

export async function fetchEcosystemStats(): Promise<EcosystemStats> {
    const cached = getCached<EcosystemStats>("stats");
    if (cached) return cached;

    try {
        const octokit = getOctokit();

        const [openIssues, closedIssues, contributors] = await Promise.all([
            octokit.issues.listForRepo({
                owner: REPO_OWNER,
                repo: REPO_NAME,
                labels: "bounty",
                state: "open",
                per_page: 100,
            }),
            octokit.issues.listForRepo({
                owner: REPO_OWNER,
                repo: REPO_NAME,
                labels: "bounty",
                state: "closed",
                per_page: 100,
            }),
            octokit.repos.listContributors({
                owner: REPO_OWNER,
                repo: REPO_NAME,
                per_page: 100,
            }),
        ]);

        const allOpen = openIssues.data;
        const allClosed = closedIssues.data;
        const assignedCount = allOpen.filter((i) => i.assignee).length;

        const stats: EcosystemStats = {
            totalBounties: allOpen.length + allClosed.length,
            openBounties: allOpen.length - assignedCount,
            assignedBounties: assignedCount,
            completedBounties: allClosed.length,
            contributors: contributors.data.length,
            totalSkills: 8,
            totalTests: 20,
        };

        setCache("stats", stats);
        return stats;
    } catch {
        return {
            totalBounties: 40,
            openBounties: 37,
            assignedBounties: 3,
            completedBounties: 3,
            contributors: 3,
            totalSkills: 8,
            totalTests: 20,
        };
    }
}

/** Extract dollar reward from issue body */
function extractReward(body: string): string | null {
    const match = body.match(/\$[\d,.]+/);
    return match ? match[0] : null;
}

/** Clean [BOUNTY] prefix from title */
function cleanTitle(title: string): string {
    return title.replace(/^\[BOUNTY\]\s*/i, "").trim();
}

export interface Contributor {
    login: string;
    avatar: string;
    profileUrl: string;
    contributions: number;
    assignedBounties: BountyIssue[];
    recentPRs: PullRequest[];
    lastActivity: string;
    status: "ACTIVE" | "IDLE" | "NEW";
}

export interface PullRequest {
    number: number;
    title: string;
    url: string;
    state: "open" | "merged" | "closed";
    createdAt: string;
    updatedAt: string;
}

/**
 * Fetch contributors who have participated in bounties (assigned or PRs)
 */
export async function fetchContributors(): Promise<Contributor[]> {
    const cached = getCached<Contributor[]>("contributors");
    if (cached) return cached;

    try {
        const octokit = getOctokit();
        const bounties = await fetchBounties();

        // Get all contributors to the repo
        const { data: contributors } = await octokit.repos.listContributors({
            owner: REPO_OWNER,
            repo: REPO_NAME,
            per_page: 100,
        });

        // Get recent PRs
        const { data: pulls } = await octokit.pulls.list({
            owner: REPO_OWNER,
            repo: REPO_NAME,
            state: "all",
            per_page: 100,
            sort: "updated",
            direction: "desc",
        });

        const contributorMap = new Map<string, Contributor>();

        // Process contributors
        for (const contributor of contributors) {
            if (!contributor.login) continue;

            const login = contributor.login;
            const userPRs = pulls
                .filter((pr) => pr.user?.login === login)
                .slice(0, 5)
                .map((pr) => ({
                    number: pr.number,
                    title: cleanTitle(pr.title),
                    url: pr.html_url,
                    state: pr.merged_at
                        ? "merged"
                        : (pr.state as "open" | "closed"),
                    createdAt: pr.created_at,
                    updatedAt: pr.updated_at,
                }));

            const assignedBounties = bounties.filter(
                (b) => b.assignee?.toLowerCase() === login.toLowerCase()
            );

            // Get last activity timestamp
            const lastPR = userPRs[0];
            const lastActivity = lastPR
                ? lastPR.updatedAt
                : contributor.created_at || new Date().toISOString();

            // Calculate status based on last activity
            const daysSinceActivity =
                (Date.now() - new Date(lastActivity).getTime()) /
                (1000 * 60 * 60 * 24);
            let status: Contributor["status"] = "NEW";
            if (daysSinceActivity < 3) status = "ACTIVE";
            else if (daysSinceActivity < 14) status = "IDLE";

            contributorMap.set(login, {
                login,
                avatar: contributor.avatar_url || "",
                profileUrl: `https://github.com/${login}`,
                contributions: contributor.contributions || 0,
                assignedBounties,
                recentPRs: userPRs,
                lastActivity,
                status,
            });
        }

        // Also add bounty assignees who might not be in contributors list yet
        for (const bounty of bounties) {
            if (bounty.assignee && !contributorMap.has(bounty.assignee)) {
                try {
                    const { data: user } = await octokit.users.getByUsername({
                        username: bounty.assignee,
                    });

                    contributorMap.set(bounty.assignee, {
                        login: bounty.assignee,
                        avatar: user.avatar_url || "",
                        profileUrl: `https://github.com/${bounty.assignee}`,
                        contributions: 0,
                        assignedBounties: bounties.filter(
                            (b) => b.assignee === bounty.assignee
                        ),
                        recentPRs: [],
                        lastActivity: new Date().toISOString(),
                        status: "NEW",
                    });
                } catch {
                    // Skip if user not found
                }
            }
        }

        const result = Array.from(contributorMap.values()).sort(
            (a, b) => b.contributions - a.contributions
        );

        setCache("contributors", result);
        return result;
    } catch {
        return [];
    }
}

export interface Skill {
    name: string;
    description: string;
    category: string;
}

/**
 * Fetch skills from SKILL.md files in the skills directory
 */
export async function fetchSkills(): Promise<Skill[]> {
    const cached = getCached<Skill[]>("skills");
    if (cached) return cached;

    try {
        const octokit = getOctokit();

        // Get contents of skills directory
        const { data: skillsDir } = await octokit.repos.getContent({
            owner: REPO_OWNER,
            repo: REPO_NAME,
            path: "skills",
        });

        if (!Array.isArray(skillsDir)) return [];

        const skills: Skill[] = [];

        for (const item of skillsDir) {
            if (item.type === "dir") {
                try {
                    const { data: skillFile } = await octokit.repos.getContent({
                        owner: REPO_OWNER,
                        repo: REPO_NAME,
                        path: `${item.path}/SKILL.md`,
                    });

                    if (
                        "content" in skillFile &&
                        typeof skillFile.content === "string"
                    ) {
                        const content = Buffer.from(
                            skillFile.content,
                            "base64"
                        ).toString("utf-8");

                        // Extract frontmatter
                        const frontmatterMatch = content.match(
                            /^---\n([\s\S]*?)\n---/
                        );
                        if (frontmatterMatch) {
                            const frontmatter = frontmatterMatch[1];
                            const nameMatch = frontmatter.match(/name:\s*(.+)/);
                            const descMatch = frontmatter.match(
                                /description:\s*(.+)/
                            );
                            const catMatch = frontmatter.match(
                                /category:\s*(.+)/
                            );

                            if (nameMatch) {
                                skills.push({
                                    name: nameMatch[1].trim(),
                                    description:
                                        descMatch?.[1].trim() ||
                                        "No description available",
                                    category: catMatch?.[1].trim() || "General",
                                });
                            }
                        }
                    }
                } catch {
                    // Skip if SKILL.md not found
                }
            }
        }

        setCache("skills", skills);
        return skills;
    } catch {
        return [];
    }
}
