import { useState } from "react";
import { BookOpen, Download, Loader2 } from "lucide-react";
import { downloadReportPdf, extractErrorMessage, summarizeSyllabus } from "../api/client";
import { AlertBanner } from "../components/AlertBanner";
import { EmptyState } from "../components/EmptyState";
import { useLanguage } from "../context/LanguageContext";
import { useWorkspace } from "../context/WorkspaceContext";
import type { LanguageCode } from "../types/syllabus";

export function SummariesPage() {
  const { activeSyllabus, setActiveSyllabus } = useWorkspace();
  const { aiLang } = useLanguage();
  const [viewLang, setViewLang] = useState<LanguageCode>(aiLang);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!activeSyllabus) return <EmptyState />;

  const handleGenerate = async (lang: LanguageCode) => {
    setLoading(true);
    setError(null);
    try {
      const updated = await summarizeSyllabus(activeSyllabus.id, lang);
      setActiveSyllabus(updated);
      setViewLang(lang);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const overall =
    viewLang === "ur"
      ? activeSyllabus.analysis?.overall_summary_ur
      : activeSyllabus.analysis?.overall_summary_en;

  return (
    <div className="space-y-6">
      {error && <AlertBanner type="error" message={error} />}

      <div className="card-surface p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold">Course & Topic Summaries</h1>
          <p className="text-sm text-slate-600 dark:text-[#B7C6DF]">
            Concise academic summaries and beginner-friendly explanations in English or Urdu.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex rounded-lg border border-slate-300 dark:border-slate-600 p-0.5 text-xs">
            <button
              onClick={() => setViewLang("en")}
              className={`px-3 py-1.5 rounded-md font-medium ${
                viewLang === "en" ? "bg-[#2563EB] text-white" : ""
              }`}
            >
              English
            </button>
            <button
              onClick={() => setViewLang("ur")}
              className={`px-3 py-1.5 rounded-md font-medium ${
                viewLang === "ur" ? "bg-[#2563EB] text-white" : ""
              }`}
            >
              اردو
            </button>
          </div>

          <button
            onClick={() => handleGenerate(viewLang)}
            disabled={loading}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#2563EB] hover:bg-blue-700 text-white text-sm font-medium disabled:opacity-60"
          >
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <BookOpen className="w-4 h-4" />}
            Generate {viewLang === "ur" ? "Urdu" : "English"} Summaries
          </button>

          <button
            onClick={() => downloadReportPdf(activeSyllabus.id, "summaries", viewLang)}
            className="inline-flex items-center gap-2 px-3 py-2 rounded-lg bg-[#14B8A6] text-white text-sm font-medium"
          >
            <Download className="w-4 h-4" />
            PDF
          </button>
        </div>
      </div>

      <div className={`card-surface p-6 ${viewLang === "ur" ? "urdu-text" : ""}`}>
        <h2 className="text-base font-semibold mb-2">
          {viewLang === "ur" ? "کورس کا مجموعی خلاصہ" : "Overall Course Summary"}
        </h2>
        <p className="text-sm text-slate-700 dark:text-[#B7C6DF] whitespace-pre-wrap">
          {overall || "No summary generated for this language yet. Click Generate above."}
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {activeSyllabus.topics.map((t) => {
          const sum = viewLang === "ur" ? t.summary_ur : t.summary_en;
          const simple =
            viewLang === "ur" ? t.simple_explanation_ur : t.simple_explanation_en;
          return (
            <div
              key={t.id}
              className={`card-surface p-5 space-y-2 ${viewLang === "ur" ? "urdu-text" : ""}`}
            >
              <div className="font-semibold text-base">{t.title}</div>
              <p className="text-sm text-slate-700 dark:text-[#B7C6DF]">
                {sum || "Summary not generated yet."}
              </p>
              {simple && (
                <div className="p-3 rounded-lg bg-[#14B8A6]/10 text-xs text-slate-800 dark:text-teal-100">
                  <strong>
                    {viewLang === "ur" ? "آسان وضاحت: " : "Simple Explanation: "}
                  </strong>
                  {simple}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
