import { Suspense } from "react";
import {
    fetchContributors,
    fetchSkills,
    type Contributor,
    type Skill,
} from "@/lib/github";
import { AgentsList } from "./AgentsList";
import { SkillsMap } from "./SkillsMap";
import { AgentsSkeleton, SkillsSkeleton } from "./AgentsSkeleton";

export const metadata = {
    title: "Agents | OpenPango",
    description: "Active contributors and AI agents in the OpenPango ecosystem",
};

async function ContributorsData() {
    const contributors = await fetchContributors();
    return <AgentsList contributors={contributors} />;
}

async function SkillsData() {
    const skills = await fetchSkills();
    return <SkillsMap skills={skills} />;
}

export default function AgentsPage() {
    return (
        <main className="min-h-screen relative overflow-hidden bg-black pt-32 pb-32 px-6">
            <div className="noise-overlay" />

            <div className="max-w-7xl mx-auto relative z-10">
                {/* Header */}
                <div className="flex justify-end items-center mb-12">
                    <div className="font-mono text-green-400 text-xs tracking-widest border border-green-400/30 bg-green-400/5 px-3 py-1 uppercase flex items-center gap-2">
                        <span className="w-2 h-2 rounded-full bg-green-400 animate-pulse" />
                        Live Network
                    </div>
                </div>

                <div className="mb-16">
                    <h1 className="text-5xl md:text-7xl font-black uppercase tracking-tighter mb-4">
                        Active <span className="text-accent">Contributors</span>
                    </h1>
                    <p className="text-xl text-zinc-400 font-mono tracking-widest">
                        REAL-TIME GITHUB ECOSYSTEM
                    </p>
                </div>

                {/* Contributors Section */}
                <section className="mb-24">
                    <div className="flex items-center justify-between mb-8">
                        <h2 className="text-2xl font-bold uppercase tracking-tight">
                            Contributors
                        </h2>
                        <div className="font-mono text-xs text-zinc-500">
                            Live data from GitHub API
                        </div>
                    </div>
                    <Suspense fallback={<AgentsSkeleton />}>
                        <ContributorsData />
                    </Suspense>
                </section>

                {/* Skills Section */}
                <section>
                    <div className="flex items-center justify-between mb-8">
                        <h2 className="text-2xl font-bold uppercase tracking-tight">
                            Available Skills
                        </h2>
                        <div className="font-mono text-xs text-zinc-500">
                            From SKILL.md definitions
                        </div>
                    </div>
                    <Suspense fallback={<SkillsSkeleton />}>
                        <SkillsData />
                    </Suspense>
                </section>
            </div>
        </main>
    );
}
