import { useState } from "react";
import { Sparkles } from "lucide-react";
import { EmptyState } from "../components/EmptyState";
import { useWorkspace } from "../context/WorkspaceContext";

export function ImportantTopicsPage() {
  const { activeSyllabus } = useWorkspace();
  const [filter, setFilter] = useState<"all" | "major" | "minor">("all");

  if (!activeSyllabus) return <EmptyState />;

  const sorted = [...activeSyllabus.topics]
    .filter((t) => filter === "all" || t.importance_level === filter)
    .sort((a, b) => b.importance_score - a.importance_score);

  return (
    <div className="space-y-6">
      <div className="card-surface p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-[#14B8A6]" />
            Important Topics & Prerequisites
          </h1>
          <p className="text-sm text-slate-600 dark:text-[#B7C6DF]">
            Ranked by syllabus prominence, subtopic depth, and foundational dependencies (no exam predictions).
          </p>
        </div>

        <div className="flex rounded-lg border border-slate-300 dark:border-slate-600 p-0.5 text-xs">
          {(["all", "major", "minor"] as const).map((lvl) => (
            <button
              key={lvl}
              onClick={() => setFilter(lvl)}
              className={`px-3 py-1.5 rounded-md font-medium capitalize ${
                filter === lvl ? "bg-[#2563EB] text-white" : ""
              }`}
            >
              {lvl}
            </button>
          ))}
        </div>
      </div>

      <div className="space-y-4">
        {sorted.map((t, idx) => (
          <div key={t.id} className="card-surface p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-3">
                <span className="w-7 h-7 rounded-full bg-[#14213D] dark:bg-[#14B8A6] text-white dark:text-[#101B33] text-xs font-bold flex items-center justify-center">
                  {idx + 1}
                </span>
                <h2 className="font-semibold text-base urdu-text">{t.title}</h2>
              </div>

              <div className="flex items-center gap-2 text-xs">
                <span className="px-2.5 py-1 rounded-full bg-[#14B8A6]/15 text-[#0F766E] dark:text-[#14B8A6] font-semibold">
                  Prominence: {Math.round(t.importance_score * 100)}%
                </span>
                <span className="px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 font-medium">
                  {t.importance_level.toUpperCase()}
                </span>
                <span className="px-2.5 py-1 rounded-full bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200 font-medium">
                  {t.difficulty}
                </span>
              </div>
            </div>

            {t.importance_reason && (
              <p className="text-sm text-slate-700 dark:text-[#B7C6DF] urdu-text">
                <strong>Why important:</strong> {t.importance_reason}
              </p>
            )}

            <div className="flex flex-wrap gap-4 text-xs text-slate-600 dark:text-[#B7C6DF]">
              {t.prerequisites.length > 0 && (
                <div className="urdu-text">
                  <strong>Prerequisites:</strong> {t.prerequisites.join(", ")}
                </div>
              )}
              {t.related_topics.length > 0 && (
                <div className="urdu-text">
                  <strong>Related:</strong> {t.related_topics.join(", ")}
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
