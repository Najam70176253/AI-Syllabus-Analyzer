import { useState } from "react";
import { CheckSquare, Download, Languages, Loader2, RefreshCw, Square } from "lucide-react";
import {
  analyzeSyllabus,
  downloadReportPdf,
  extractErrorMessage,
  toggleTopic,
  translateText,
} from "../api/client";
import { AlertBanner } from "../components/AlertBanner";
import { EmptyState } from "../components/EmptyState";
import { useLanguage } from "../context/LanguageContext";
import { useWorkspace } from "../context/WorkspaceContext";

export function AnalysisPage() {
  const { activeSyllabus, setActiveSyllabus, selectSyllabus } = useWorkspace();
  const { aiLang } = useLanguage();
  const [busy, setBusy] = useState(false);
  const [translatedDesc, setTranslatedDesc] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (!activeSyllabus) return <EmptyState />;
  const { analysis, chapters } = activeSyllabus;

  const handleAnalyze = async () => {
    setBusy(true);
    setError(null);
    try {
      const updated = await analyzeSyllabus(activeSyllabus.id, aiLang);
      setActiveSyllabus(updated);
      setTranslatedDesc(null);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleToggleTopic = async (topicId: number) => {
    try {
      await toggleTopic(topicId);
      await selectSyllabus(activeSyllabus.id);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleTranslateDescription = async () => {
    const source = analysis?.description || activeSyllabus.raw_text.slice(0, 1500);
    setBusy(true);
    setError(null);
    try {
      const tr = await translateText(source, aiLang);
      setTranslatedDesc(tr);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      {error && <AlertBanner type="error" message={error} />}

      <div className="card-surface p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold urdu-text">
            {analysis?.course_code ? `${analysis.course_code} — ` : ""}
            {analysis?.course_title || activeSyllabus.filename}
          </h1>
          <p className="text-xs text-slate-500 dark:text-[#B7C6DF] mt-1">
            Model: {analysis?.ai_model_used || "Not yet analyzed"} • Detected script: {activeSyllabus.detected_language.toUpperCase()}
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            onClick={handleAnalyze}
            disabled={busy}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#2563EB] hover:bg-blue-700 text-white text-sm font-medium disabled:opacity-60"
          >
            {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
            {analysis ? `Re-analyze (${aiLang.toUpperCase()})` : `Analyze (${aiLang.toUpperCase()})`}
          </button>
          <button
            onClick={handleTranslateDescription}
            disabled={busy}
            className="inline-flex items-center gap-2 px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-600 text-sm font-medium"
          >
            <Languages className="w-4 h-4" />
            Translate Overview → {aiLang.toUpperCase()}
          </button>
          <button
            onClick={() => downloadReportPdf(activeSyllabus.id, "analysis", aiLang)}
            className="inline-flex items-center gap-2 px-3 py-2 rounded-lg bg-[#14B8A6] text-white text-sm font-medium"
          >
            <Download className="w-4 h-4" />
            PDF
          </button>
        </div>
      </div>

      {translatedDesc && (
        <div className="card-surface p-5 border-s-4 border-[#14B8A6]">
          <div className="text-xs font-semibold uppercase text-[#14B8A6] mb-1">
            Translated Overview ({aiLang.toUpperCase()})
          </div>
          <p className="text-sm whitespace-pre-wrap urdu-text">{translatedDesc}</p>
        </div>
      )}

      {analysis && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="card-surface p-5">
            <h2 className="text-base font-semibold mb-3">Course Objectives</h2>
            {analysis.objectives.length > 0 ? (
              <ul className="list-disc ps-5 space-y-1.5 text-sm urdu-text">
                {analysis.objectives.map((o, idx) => (
                  <li key={idx}>{o}</li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-slate-500 dark:text-[#B7C6DF]">Not specified in syllabus.</p>
            )}
          </div>

          <div className="card-surface p-5">
            <h2 className="text-base font-semibold mb-3">Learning Outcomes</h2>
            {analysis.outcomes.length > 0 ? (
              <ul className="list-disc ps-5 space-y-1.5 text-sm urdu-text">
                {analysis.outcomes.map((o, idx) => (
                  <li key={idx}>{o}</li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-slate-500 dark:text-[#B7C6DF]">Not specified in syllabus.</p>
            )}
          </div>
        </div>
      )}

      {/* Chapters & Topics */}
      <div className="space-y-4">
        <h2 className="text-lg font-semibold">Chapters, Units & Progress Checklists</h2>
        {chapters.map((ch) => (
          <div key={ch.id} className="card-surface p-5 space-y-3">
            <div>
              <h3 className="font-semibold text-base urdu-text">{ch.title}</h3>
              {ch.description && (
                <p className="text-xs text-slate-500 dark:text-[#B7C6DF] urdu-text">{ch.description}</p>
              )}
            </div>

            <div className="space-y-2">
              {ch.topics.map((t) => (
                <div
                  key={t.id}
                  className="p-3 rounded-lg bg-slate-50 dark:bg-[#101B33] flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                >
                  <div className="flex items-start gap-3">
                    <button
                      onClick={() => handleToggleTopic(t.id)}
                      className="mt-0.5 text-[#14B8A6]"
                      aria-label={`Toggle ${t.title}`}
                    >
                      {t.is_completed ? (
                        <CheckSquare className="w-5 h-5" />
                      ) : (
                        <Square className="w-5 h-5 text-slate-400" />
                      )}
                    </button>
                    <div>
                      <div
                        className={`font-medium text-sm urdu-text ${
                          t.is_completed ? "line-through opacity-70" : ""
                        }`}
                      >
                        {t.title}
                      </div>
                      {t.subtopics.length > 0 && (
                        <div className="text-xs text-slate-500 dark:text-[#B7C6DF] mt-1 urdu-text">
                          {t.subtopics.join(" • ")}
                        </div>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <span className="px-2 py-0.5 rounded text-xs font-medium bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200">
                      {t.difficulty}
                    </span>
                    <span
                      className={`px-2 py-0.5 rounded text-xs font-medium ${
                        t.importance_level === "major"
                          ? "bg-teal-100 text-teal-800 dark:bg-teal-900/40 dark:text-teal-200"
                          : "bg-slate-200 text-slate-700 dark:bg-slate-700 dark:text-slate-200"
                      }`}
                    >
                      {t.importance_level}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>

      {analysis && analysis.references.length > 0 && (
        <div className="card-surface p-5">
          <h2 className="text-base font-semibold mb-2">References & Recommended Books</h2>
          <ul className="list-disc ps-5 space-y-1 text-sm urdu-text">
            {analysis.references.map((r, i) => (
              <li key={i}>{r}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
