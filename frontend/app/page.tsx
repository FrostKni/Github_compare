import Link from "next/link";

export default function HomePage() {
  return (
    <div className="flex flex-col items-center justify-center min-h-[80vh] px-6 text-center gap-8">
      <div className="space-y-4 max-w-2xl">
        <h1 className="text-5xl font-bold tracking-tight">
          Understand any GitHub repo{" "}
          <span className="text-indigo-400">deeply</span>
        </h1>
        <p className="text-lg text-muted-foreground">
          RepoLens uses a multi-agent AI pipeline to compare 2–10 repositories
          across architecture, code quality, semantics, and dependencies —
          in minutes, not days.
        </p>
      </div>

      <div className="flex gap-4">
        <Link
          href="/compare"
          className="px-6 py-3 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg font-medium transition-colors"
        >
          Start comparison →
        </Link>
        <a
          href="http://localhost:8000/docs"
          target="_blank"
          rel="noopener noreferrer"
          className="px-6 py-3 border border-border hover:bg-accent rounded-lg font-medium transition-colors"
        >
          API docs
        </a>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-4 w-full max-w-3xl">
        {[
          { icon: "🏗️", label: "Architecture", desc: "Patterns, layers, coupling" },
          { icon: "🧠", label: "Semantics", desc: "Logic, naming, abstractions" },
          { icon: "✅", label: "Quality", desc: "Tests, docs, CI/CD" },
          { icon: "📦", label: "Dependencies", desc: "Health, CVEs, freshness" },
        ].map((d) => (
          <div key={d.label} className="border border-border rounded-lg p-4 text-left bg-card">
            <div className="text-2xl mb-2">{d.icon}</div>
            <div className="font-medium text-sm">{d.label}</div>
            <div className="text-xs text-muted-foreground mt-1">{d.desc}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
