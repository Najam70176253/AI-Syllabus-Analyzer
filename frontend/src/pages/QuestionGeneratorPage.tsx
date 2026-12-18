import { useState } from "react";
import { Download, Eye, EyeOff, HelpCircle, Loader2 } from "lucide-react";
import { downloadReportPdf, extractErrorMessage, generateQuestions } from "../api/client";
import { AlertBanner } from "../components/AlertBanner";
import { EmptyState } from "../components/EmptyState";
import { useLanguage } from "../context/LanguageContext";
import { useWorkspace } from "../context/WorkspaceContext";
import type { LanguageCode } from "../types/syllabus";

export function QuestionGeneratorPage() {
  const { activeSyllabus, selectSyllabus } = useWorkspace();
  const { aiLang } = useLanguage();

  const [topicId, setTopicId] = useState<string>("");
  const [qType, setQType] = useState<"mcq" | "short" | "long" | "conceptual">("mcq");
  const [difficulty, setDifficulty] = useState<"Beginner" | "Intermediate" | "Advanced">("Intermediate");
  const [lang, setLang] = useState<LanguageCode>(aiLang);
  const [count, setCount] = useState(5);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [revealed, setRevealed] = useState<Record<number, boolean>>({});

  if (!activeSyllabus) return <EmptyState />;

  const handleGenerate = async () => {
    setLoading(true);
    setError(null);
    try {
      await generateQuestions(activeSyllabus.id, {
        topic_id: topicId ? Number(topicId) : null,
        question_type: qType,
        difficulty,
        language: lang,
        count,
      });
      await selectSyllabus(activeSyllabus.id);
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
              <HelpCircle className="w-5 h-5 text-[#2563EB]" />
              AI Question Generator
            </h1>
            <p className="text-sm text-slate-600 dark:text-[#B7C6DF]">
              Generate deduplicated MCQs, short, long, or conceptual questions grounded in your syllabus.
            </p>
          </div>
          <button
            onClick={() => downloadReportPdf(activeSyllabus.id, "questions", lang)}
            className="inline-flex items-center gap-2 px-3 py-2 rounded-lg bg-[#14B8A6] text-white text-sm font-medium"
          >
            <Download className="w-4 h-4" />
            Export Q&A PDF
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <select
            value={topicId}
            onChange={(e) => setTopicId(e.target.value)}
            className="rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-[#101B33] px-3 py-2 text-sm"
          >
            <option value="">Entire Syllabus</option>
            {activeSyllabus.topics.map((t) => (
              <option key={t.id} value={t.id}>
                {t.title}
              </option>
            ))}
          </select>

          <select
            value={qType}
            onChange={(e) => setQType(e.target.value as typeof qType)}
            className="rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-[#101B33] px-3 py-2 text-sm"
          >
            <option value="mcq">MCQs</option>
            <option value="short">Short Answer</option>
            <option value="long">Long / Descriptive</option>
            <option value="conceptual">Conceptual</option>
          </select>

          <select
            value={difficulty}
            onChange={(e) => setDifficulty(e.target.value as typeof difficulty)}
            className="rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-[#101B33] px-3 py-2 text-sm"
          >
            <option value="Beginner">Beginner</option>
            <option value="Intermediate">Intermediate</option>
            <option value="Advanced">Advanced</option>
          </select>

          <select
            value={lang}
            onChange={(e) => setLang(e.target.value as LanguageCode)}
            className="rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-[#101B33] px-3 py-2 text-sm"
          >
            <option value="en">English</option>
            <option value="ur">Urdu (اردو)</option>
          </select>

          <div className="flex gap-2">
            <input
              type="number"
              min={1}
              max={15}
              value={count}
              onChange={(e) => setCount(Number(e.target.value))}
              className="w-20 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-[#101B33] px-3 py-2 text-sm"
            />
            <button
              onClick={handleGenerate}
              disabled={loading}
              className="flex-1 inline-flex items-center justify-center gap-2 px-4 py-2 rounded-lg bg-[#2563EB] hover:bg-blue-700 text-white text-sm font-medium disabled:opacity-60"
            >
              {loading && <Loader2 className="w-4 h-4 animate-spin" />}
              Generate
            </button>
          </div>
        </div>
      </div>

      <div className="space-y-4">
        {activeSyllabus.questions.map((q, idx) => {
          const isShown = !!revealed[q.id];
          const isUrdu = q.language === "ur";
          return (
            <div key={q.id} className={`card-surface p-5 space-y-3 ${isUrdu ? "urdu-text" : ""}`}>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2 text-xs">
                  <span className="px-2 py-0.5 rounded bg-[#2563EB]/10 text-[#2563EB] dark:text-[#14B8A6] font-semibold uppercase">
                    {q.question_type}
                  </span>
                  <span className="px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800">
                    {q.difficulty}
                  </span>
                  <span className="px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 uppercase">
                    {q.language}
                  </span>
                </div>
                <button
                  onClick={() => setRevealed((p) => ({ ...p, [q.id]: !p[q.id] }))}
                  className="inline-flex items-center gap-1.5 text-xs font-medium text-[#2563EB] dark:text-[#14B8A6]"
                >
                  {isShown ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                  {isShown ? "Hide Answer" : "Show Answer"}
                </button>
              </div>

              <div className="font-medium text-sm">
                {idx + 1}. {q.question_text}
              </div>

              {q.options.length > 0 && (
                <ul className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-sm">
                  {q.options.map((opt, i) => (
                    <li
                      key={i}
                      className="px-3 py-2 rounded-lg bg-slate-50 dark:bg-[#101B33] border border-slate-200 dark:border-slate-700"
                    >
                      {opt}
                    </li>
                  ))}
                </ul>
              )}

              {isShown && (
                <div className="p-3 rounded-lg bg-[#14B8A6]/10 border border-[#14B8A6]/30 text-sm space-y-1">
                  <div>
                    <strong>Answer:</strong> {q.correct_answer}
                  </div>
                  {q.explanation && (
                    <div className="text-xs text-slate-700 dark:text-[#B7C6DF]">
                      <strong>Explanation:</strong> {q.explanation}
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
