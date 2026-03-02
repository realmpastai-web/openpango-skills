"use client";

import { motion } from "framer-motion";
import { Box, Sparkles, Terminal, Database, Globe } from "lucide-react";
import type { Skill } from "@/lib/github";

interface SkillsMapProps {
    skills: Skill[];
}

const categoryIcons: Record<string, React.ReactNode> = {
    General: <Box className="w-5 h-5" />,
    AI: <Sparkles className="w-5 h-5" />,
    DevOps: <Terminal className="w-5 h-5" />,
    Data: <Database className="w-5 h-5" />,
    Web: <Globe className="w-5 h-5" />,
};

const categoryColors: Record<string, string> = {
    General: "border-zinc-500/30 text-zinc-400",
    AI: "border-purple-500/30 text-purple-400",
    DevOps: "border-blue-500/30 text-blue-400",
    Data: "border-green-500/30 text-green-400",
    Web: "border-orange-500/30 text-orange-400",
};

export function SkillsMap({ skills }: SkillsMapProps) {
    // Group skills by category
    const grouped = skills.reduce<Record<string, Skill[]>>((acc, skill) => {
        const cat = skill.category || "General";
        if (!acc[cat]) acc[cat] = [];
        acc[cat].push(skill);
        return acc;
    }, {});

    if (skills.length === 0) {
        return (
            <div className="grid md:grid-cols-3 gap-4">
                {[1, 2, 3].map((i) => (
                    <div
                        key={i}
                        className="p-6 border border-white/10 bg-zinc-950/30"
                    >
                        <div className="w-10 h-10 bg-zinc-800 rounded mb-4" />
                        <div className="h-5 bg-zinc-800 rounded w-1/2 mb-2" />
                        <div className="h-3 bg-zinc-800 rounded w-full" />
                    </div>
                ))}
            </div>
        );
    }

    return (
        <div className="space-y-8">
            {Object.entries(grouped).map(([category, categorySkills]) => (
                <div key={category}>
                    <h3 className="text-zinc-500 text-xs uppercase tracking-widest mb-4 flex items-center gap-2">
                        {categoryIcons[category] || categoryIcons.General}
                        {category}
                    </h3>
                    <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
                        {categorySkills.map((skill, index) => (
                            <motion.div
                                key={skill.name}
                                initial={{ opacity: 0, y: 10 }}
                                animate={{ opacity: 1, y: 0 }}
                                transition={{ delay: index * 0.05 }}
                                className={`p-5 border ${categoryColors[category] || categoryColors.General} bg-zinc-950/30 hover:bg-zinc-900/30 transition-colors`}
                            >
                                <h4 className="font-bold mb-2">{skill.name}</h4>
                                <p className="text-sm opacity-70">
                                    {skill.description}
                                </p>
                            </motion.div>
                        ))}
                    </div>
                </div>
            ))}
        </div>
    );
}
