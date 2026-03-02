export function AgentsSkeleton() {
    return (
        <div className="space-y-3">
            {[1, 2, 3, 4].map((i) => (
                <div
                    key={i}
                    className="flex items-center justify-between p-6 border border-white/10 bg-zinc-950/30"
                >
                    <div className="flex items-center gap-4">
                        <div className="w-12 h-12 rounded-full bg-zinc-800" />
                        <div>
                            <div className="h-5 bg-zinc-800 rounded w-32 mb-1" />
                            <div className="h-3 bg-zinc-800 rounded w-24" />
                        </div>
                    </div>
                    <div className="flex gap-6">
                        <div className="h-8 bg-zinc-800 rounded w-16" />
                        <div className="h-8 bg-zinc-800 rounded w-16" />
                        <div className="h-8 bg-zinc-800 rounded w-20" />
                    </div>
                </div>
            ))}
        </div>
    );
}

export function SkillsSkeleton() {
    return (
        <div className="grid md:grid-cols-3 gap-4">
            {[1, 2, 3, 4, 5, 6].map((i) => (
                <div
                    key={i}
                    className="p-6 border border-white/10 bg-zinc-950/30"
                >
                    <div className="h-5 bg-zinc-800 rounded w-3/4 mb-2" />
                    <div className="h-3 bg-zinc-800 rounded w-full" />
                </div>
            ))}
        </div>
    );
}
