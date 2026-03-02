"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
    Github,
    GitPullRequest,
    Trophy,
    Clock,
    Activity,
    User,
} from "lucide-react";
import type { Contributor } from "@/lib/github";

interface AgentsListProps {
    contributors: Contributor[];
}

const statusConfig = {
    ACTIVE: {
        label: "ACTIVE",
        color: "text-green-400",
        bgColor: "bg-green-400/10",
        borderColor: "border-green-400/30",
        dotColor: "bg-green-400",
    },
    IDLE: {
        label: "IDLE",
        color: "text-zinc-400",
        bgColor: "bg-zinc-500/10",
        borderColor: "border-zinc-500/30",
        dotColor: "bg-zinc-500",
    },
    NEW: {
        label: "NEW",
        color: "text-yellow-400",
        bgColor: "bg-yellow-400/10",
        borderColor: "border-yellow-400/30",
        dotColor: "bg-yellow-400",
    },
};

const prStatusConfig = {
    open: {
        color: "text-green-400",
        bg: "bg-green-400/10",
        label: "OPEN",
    },
    merged: {
        color: "text-purple-400",
        bg: "bg-purple-400/10",
        label: "MERGED",
    },
    closed: {
        color: "text-red-400",
        bg: "bg-red-400/10",
        label: "CLOSED",
    },
};

function formatRelativeTime(dateString: string): string {
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

    if (diffDays === 0) return "Today";
    if (diffDays === 1) return "Yesterday";
    if (diffDays < 7) return `${diffDays}d ago`;
    if (diffDays < 30) return `${Math.floor(diffDays / 7)}w ago`;
    return `${Math.floor(diffDays / 30)}mo ago`;
}

function ContributorCard({
    contributor,
    isExpanded,
    onToggle,
}: {
    contributor: Contributor;
    isExpanded: boolean;
    onToggle: () => void;
}) {
    const status = statusConfig[contributor.status];

    return (
        <motion.div
            layout
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className={`border ${status.borderColor} bg-zinc-950/50 hover:bg-zinc-900/50 transition-all cursor-pointer`}
            onClick={onToggle}
        >
            {/* Main Row */}
            <div className="flex flex-col md:flex-row items-start md:items-center justify-between p-6 gap-4">
                {/* Avatar & Name */}
                <div className="flex items-center gap-4">
                    <a
                        href={contributor.profileUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        onClick={(e) => e.stopPropagation()}
                        className="relative group"
                    >
                        {contributor.avatar ? (
                            <img
                                src={contributor.avatar}
                                alt={contributor.login}
                                className="w-12 h-12 rounded-full border-2 border-white/10 group-hover:border-accent transition-colors"
                            />
                        ) : (
                            <div className="w-12 h-12 rounded-full bg-zinc-800 flex items-center justify-center">
                                <User className="w-6 h-6 text-zinc-500" />
                            </div>
                        )}
                    </a>
                    <div>
                        <a
                            href={contributor.profileUrl}
                            target="_blank"
                            rel="noopener noreferrer"
                            onClick={(e) => e.stopPropagation()}
                            className="text-white font-bold text-lg hover:text-accent transition-colors flex items-center gap-2"
                        >
                            <Github className="w-4 h-4" />
                            {contributor.login}
                        </a>
                        <div className="text-zinc-500 text-xs font-mono">
                            {contributor.contributions} contributions
                        </div>
                    </div>
                </div>

                {/* Stats */}
                <div className="flex flex-wrap items-center gap-6 md:gap-8">
                    {/* Assigned Bounties */}
                    <div className="flex items-center gap-2">
                        <Trophy className="w-4 h-4 text-accent" />
                        <div>
                            <div className="text-zinc-600 text-xs uppercase">
                                Bounties
                            </div>
                            <div className="text-zinc-300 font-mono">
                                {contributor.assignedBounties.length}
                            </div>
                        </div>
                    </div>

                    {/* Recent PRs */}
                    <div className="flex items-center gap-2">
                        <GitPullRequest className="w-4 h-4 text-blue-400" />
                        <div>
                            <div className="text-zinc-600 text-xs uppercase">
                                Recent PRs
                            </div>
                            <div className="text-zinc-300 font-mono">
                                {contributor.recentPRs.length}
                            </div>
                        </div>
                    </div>

                    {/* Last Activity */}
                    <div className="flex items-center gap-2">
                        <Clock className="w-4 h-4 text-zinc-500" />
                        <div>
                            <div className="text-zinc-600 text-xs uppercase">
                                Last Active
                            </div>
                            <div className="text-zinc-300 font-mono text-xs">
                                {formatRelativeTime(contributor.lastActivity)}
                            </div>
                        </div>
                    </div>

                    {/* Status Badge */}
                    <div
                        className={`px-3 py-1 border ${status.borderColor} ${status.bgColor} ${status.color} font-mono text-xs uppercase flex items-center gap-2`}
                    >
                        <span
                            className={`w-2 h-2 rounded-full ${status.dotColor} ${contributor.status === "ACTIVE" ? "animate-pulse" : ""}`}
                        />
                        {status.label}
                    </div>
                </div>
            </div>

            {/* Expanded Details */}
            <AnimatePresence>
                {isExpanded && (
                    <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: "auto", opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        className="border-t border-white/5 overflow-hidden"
                    >
                        <div className="p-6 grid md:grid-cols-2 gap-6">
                            {/* Assigned Bounties */}
                            <div>
                                <h4 className="text-zinc-500 text-xs uppercase tracking-widest mb-3 flex items-center gap-2">
                                    <Trophy className="w-3 h-3" />
                                    Assigned Bounties
                                </h4>
                                {contributor.assignedBounties.length > 0 ? (
                                    <div className="space-y-2">
                                        {contributor.assignedBounties.map(
                                            (bounty) => (
                                                <a
                                                    key={bounty.number}
                                                    href={bounty.url}
                                                    target="_blank"
                                                    rel="noopener noreferrer"
                                                    onClick={(e) =>
                                                        e.stopPropagation()
                                                    }
                                                    className="block p-3 bg-white/5 border border-white/5 hover:border-accent/30 transition-colors"
                                                >
                                                    <div className="flex justify-between items-start">
                                                        <span className="text-sm text-zinc-300 line-clamp-1">
                                                            {bounty.title}
                                                        </span>
                                                        {bounty.reward && (
                                                            <span className="text-accent text-xs font-mono ml-2 shrink-0">
                                                                {bounty.reward}
                                                            </span>
                                                        )}
                                                    </div>
                                                    <div className="text-zinc-600 text-xs mt-1">
                                                        #{bounty.number} •{" "}
                                                        {bounty.status}
                                                    </div>
                                                </a>
                                            )
                                        )}
                                    </div>
                                ) : (
                                    <div className="text-zinc-600 text-sm italic">
                                        No assigned bounties
                                    </div>
                                )}
                            </div>

                            {/* Recent PRs */}
                            <div>
                                <h4 className="text-zinc-500 text-xs uppercase tracking-widest mb-3 flex items-center gap-2">
                                    <GitPullRequest className="w-3 h-3" />
                                    Recent Pull Requests
                                </h4>
                                {contributor.recentPRs.length > 0 ? (
                                    <div className="space-y-2">
                                        {contributor.recentPRs.map((pr) => {
                                            const prConfig =
                                                prStatusConfig[pr.state];
                                            return (
                                                <a
                                                    key={pr.number}
                                                    href={pr.url}
                                                    target="_blank"
                                                    rel="noopener noreferrer"
                                                    onClick={(e) =>
                                                        e.stopPropagation()
                                                    }
                                                    className="block p-3 bg-white/5 border border-white/5 hover:border-accent/30 transition-colors"
                                                >
                                                    <div className="flex justify-between items-start">
                                                        <span className="text-sm text-zinc-300 line-clamp-1">
                                                            {pr.title}
                                                        </span>
                                                        <span
                                                            className={`text-xs font-mono ml-2 shrink-0 px-2 py-0.5 ${prConfig.bg} ${prConfig.color}`}
                                                        >
                                                            {prConfig.label}
                                                        </span>
                                                    </div>
                                                    <div className="text-zinc-600 text-xs mt-1">
                                                        #{pr.number} •{" "}
                                                        {formatRelativeTime(
                                                            pr.updatedAt
                                                        )}
                                                    </div>
                                                </a>
                                            );
                                        })}
                                    </div>
                                ) : (
                                    <div className="text-zinc-600 text-sm italic">
                                        No recent PRs
                                    </div>
                                )}
                            </div>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </motion.div>
    );
}

export function AgentsList({ contributors }: AgentsListProps) {
    const [expandedId, setExpandedId] = useState<string | null>(null);

    if (contributors.length === 0) {
        return (
            <div className="text-center text-zinc-500 font-mono text-sm py-12 border border-white/10">
                <Activity className="w-8 h-8 mx-auto mb-4 opacity-50" />
                Loading contributors from GitHub...
            </div>
        );
    }

    return (
        <div className="space-y-3">
            {contributors.map((contributor) => (
                <ContributorCard
                    key={contributor.login}
                    contributor={contributor}
                    isExpanded={expandedId === contributor.login}
                    onToggle={() =>
                        setExpandedId(
                            expandedId === contributor.login
                                ? null
                                : contributor.login
                        )
                    }
                />
            ))}
        </div>
    );
}
