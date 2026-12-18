import { useState } from "react";
import { GitCompare, Loader2 } from "lucide-react";
import { compareSyllabi, extractErrorMessage } from "../api/client";
import { AlertBanner } from "../components/AlertBanner";
import { useLanguage } from "../context/LanguageContext";
import { useWorkspace } from "../context/WorkspaceContext";
import type { ComparisonResult } from "../types/syllabus";

export function ComparisonPage() {
  const { syllabi } = useWorkspace();
  const { aiLang } = useLanguage();
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [result, setResult] = useState<ComparisonResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const toggleId = (id: number) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id].slice(0, 5)
    );
  };

  const handleCompare = async () => {
    if (selectedIds.length < 2) {
      setError("Select at least 2 uploaded syllabi to compare.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await compareSyllabi(selectedIds, aiLang);
      setResult(res);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {error && <AlertBanner type="error" message={error} />}

      <div className="card-surface p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-xl font-bold flex items-center gap-2">
              <GitCompare className="w-5 h-5 text-[#2563EB]" />
              Multiple Syllabus Comparison & Topic Overlap
            </h1>
            <p className="text-sm text-slate-600 dark:text-[#B7C6DF]">
              Select 2 to 5 courses to detect shared topics and unique differences.
            </p>
          </div>
          <button
            onClick={handleCompare}
            disabled={loading || syllabi.length < 2}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#2563EB] hover:bg-blue-700 text-white text-sm font-medium disabled:opacity-60"
          >
            {loading && <Loader2 className="w-4 h-4 animate-spin" />}
            Compare Selected ({selectedIds.length})
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {syllabi.map((s) => {
            const active = selectedIds.includes(s.id);
            return (
              <button
                key={s.id}
                type="button"
                onClick={() => toggleId(s.id)}
                className={`p-3 rounded-xl border text-start transition-colors ${
                  active
                    ? "border-[#2563EB] bg-[#2563EB]/10"
                    : "border-slate-200 dark:border-slate-700"
                }`}
              >
                <div className="font-medium text-sm urdu-text">
                  {s.course_code ? `${s.course_code} — ` : ""}
                  {s.course_title || s.filename}
                </div>
                <div className="text-xs text-slate-500 dark:text-[#B7C6DF]">
                  {s.total_topics} topics • {s.detected_language.toUpperCase()}
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {result && (
        <div className="space-y-6">
          <div className="card-surface p-5 urdu-text">
            <h2 className="text-base font-semibold mb-2">Comparison Summary</h2>
            <p className="text-sm text-slate-700 dark:text-[#B7C6DF]">{result.summary}</p>
          </div>

          <div className="card-surface p-5 space-y-3">
            <h2 className="text-base font-semibold">
              Shared / Overlapping Topics ({result.shared_topics.length})
            </h2>
            {result.shared_topics.map((item, idx) => (
              <div key={idx} className="p-3 rounded-lg bg-slate-50 dark:bg-[#101B33] urdu-text">
                <div className="font-medium text-sm">{item.topic_name}</div>
                <div className="text-xs text-[#14B8A6] mt-0.5">
                  Present in: {item.courses_present.join(" • ")}
                </div>
                <div className="text-xs text-slate-600 dark:text-[#B7C6DF] mt-1">
                  {item.similarity_note}
                </div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {result.unique_topics_by_course.map((c, idx) => (
              <div key={idx} className="card-surface p-5 urdu-text">
                <h3 className="font-semibold text-sm mb-2">Unique to {c.course_label}</h3>
                <ul className="list-disc ps-5 text-sm space-y-1 text-slate-700 dark:text-[#B7C6DF]">
                  {c.unique_topics.map((u, i) => (
                    <li key={i}>{u}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
