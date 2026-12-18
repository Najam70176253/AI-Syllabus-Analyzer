import { useState } from "react";
import {
  Bar,
  BarChart,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { BookMarked, CheckCircle2, Download, Layers, ListChecks, Loader2 } from "lucide-react";
import { Link } from "react-router-dom";
import { downloadReportPdf, extractErrorMessage } from "../api/client";
import { AlertBanner } from "../components/AlertBanner";
import { EmptyState } from "../components/EmptyState";
import { useLanguage } from "../context/LanguageContext";
import { useWorkspace } from "../context/WorkspaceContext";

export function DashboardPage() {
  const { activeSyllabus, loadingDetail } = useWorkspace();
  const { aiLang } = useLanguage();
  const [downloading, setDownloading] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (loadingDetail) {
    return (
      <div className="flex items-center justify-center py-20 text-slate-500 gap-2">
        <Loader2 className="w-5 h-5 animate-spin" />
        <span>Loading syllabus dashboard...</span>
      </div>
    );
  }

  if (!activeSyllabus) {
    return <EmptyState />;
  }

  const { stats, analysis, topics, chapters } = activeSyllabus;

  const difficultyData = [
    { name: "Beginner", count: stats.difficulty_distribution.Beginner || 0 },
    { name: "Intermediate", count: stats.difficulty_distribution.Intermediate || 0 },
    { name: "Advanced", count: stats.difficulty_distribution.Advanced || 0 },
  ];

  const importanceData = [
    { name: "Major", value: stats.importance_distribution.major || 0 },
    { name: "Minor", value: stats.importance_distribution.minor || 0 },
  ];

  const topTopics = [...topics]
    .sort((a, b) => b.importance_score - a.importance_score)
    .slice(0, 6);

  const handleExport = async (
    section: "complete" | "analysis" | "summaries" | "questions" | "study_plan"
  ) => {
    setDownloading(section);
    setError(null);
    try {
      await downloadReportPdf(activeSyllabus.id, section, aiLang);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setDownloading(null);
    }
  };

  return (
    <div className="space-y-6">
      {error && <AlertBanner type="error" message={error} />}

      {/* Header & Quick Export */}
      <div className="card-surface p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2 mb-1">
            {analysis?.course_code && (
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-[#2563EB]/10 text-[#2563EB] dark:bg-[#14B8A6]/20 dark:text-[#14B8A6]">
                {analysis.course_code}
              </span>
            )}
            <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-[#B7C6DF]">
              {activeSyllabus.file_type.toUpperCase()} • {activeSyllabus.detected_language.toUpperCase()} • {activeSyllabus.extraction_method}
            </span>
          </div>
          <h1 className="text-2xl font-bold urdu-text">
            {analysis?.course_title || activeSyllabus.filename}
          </h1>
          {analysis?.description && (
            <p className="text-sm text-slate-600 dark:text-[#B7C6DF] mt-1 max-w-3xl urdu-text">
              {analysis.description}
            </p>
          )}
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => handleExport("complete")}
            disabled={downloading !== null}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#14B8A6] hover:bg-teal-600 text-white text-sm font-medium transition-colors disabled:opacity-60"
          >
            {downloading === "complete" ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Download className="w-4 h-4" />
            )}
            Export Full PDF ({aiLang.toUpperCase()})
          </button>
          <Link
            to="/upload"
            className="px-4 py-2 rounded-lg border border-slate-300 dark:border-slate-600 text-sm font-medium hover:bg-slate-50 dark:hover:bg-slate-800"
          >
            Upload Another
          </Link>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="card-surface p-5">
          <div className="flex items-center justify-between text-slate-500 dark:text-[#B7C6DF] text-xs font-medium mb-2">
            <span>Chapters / Units</span>
            <Layers className="w-4 h-4 text-[#2563EB]" />
          </div>
          <div className="text-2xl font-bold">{stats.total_chapters}</div>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between text-slate-500 dark:text-[#B7C6DF] text-xs font-medium mb-2">
            <span>Topics & Subtopics</span>
            <BookMarked className="w-4 h-4 text-[#14B8A6]" />
          </div>
          <div className="text-2xl font-bold">
            {stats.total_topics}{" "}
            <span className="text-sm font-normal text-slate-500 dark:text-[#B7C6DF]">
              ({stats.total_subtopics} subtopics)
            </span>
          </div>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between text-slate-500 dark:text-[#B7C6DF] text-xs font-medium mb-2">
            <span>Study Progress</span>
            <CheckCircle2 className="w-4 h-4 text-[#14B8A6]" />
          </div>
          <div className="text-2xl font-bold">{stats.progress_percent}%</div>
          <div className="w-full h-2 rounded-full bg-slate-200 dark:bg-slate-700 mt-2 overflow-hidden">
            <div
              className="h-full bg-[#14B8A6] transition-all"
              style={{ width: `${stats.progress_percent}%` }}
            />
          </div>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between text-slate-500 dark:text-[#B7C6DF] text-xs font-medium mb-2">
            <span>Practice Questions</span>
            <ListChecks className="w-4 h-4 text-[#2563EB]" />
          </div>
          <div className="text-2xl font-bold">{activeSyllabus.questions.length}</div>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card-surface p-5">
          <h2 className="text-base font-semibold mb-4">Topic Difficulty Distribution</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={difficultyData}>
                <XAxis dataKey="name" stroke="#94A3B8" fontSize={12} />
                <YAxis allowDecimals={false} stroke="#94A3B8" fontSize={12} />
                <Tooltip />
                <Bar dataKey="count" radius={[6, 6, 0, 0]} fill="#2563EB" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-5">
          <h2 className="text-base font-semibold mb-4">Major vs Minor Topics</h2>
          <div className="h-64 flex items-center justify-center">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={importanceData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={85}
                  paddingAngle={4}
                  label
                >
                  <Cell fill="#14B8A6" />
                  <Cell fill="#2563EB" />
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Structure, Important Topics, Outcomes & PDF Exports */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card-surface p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-base font-semibold">Top Prominent Topics</h2>
            <Link to="/important" className="text-xs font-medium text-[#2563EB] dark:text-[#14B8A6]">
              View all →
            </Link>
          </div>
          <div className="space-y-2.5">
            {topTopics.map((t) => (
              <div
                key={t.id}
                className="flex items-center justify-between p-3 rounded-lg bg-slate-50 dark:bg-[#101B33]"
              >
                <div className="min-w-0">
                  <div className="font-medium text-sm truncate urdu-text">{t.title}</div>
                  <div className="text-xs text-slate-500 dark:text-[#B7C6DF]">
                    {t.difficulty} • {t.importance_level}
                  </div>
                </div>
                <span className="text-xs font-semibold px-2 py-1 rounded bg-[#14B8A6]/15 text-[#0F766E] dark:text-[#14B8A6]">
                  {Math.round(t.importance_score * 100)}%
                </span>
              </div>
            ))}
            {topTopics.length === 0 && (
              <p className="text-sm text-slate-500 dark:text-[#B7C6DF]">
                Run AI analysis from the Analysis tab to populate topics.
              </p>
            )}
          </div>
        </div>

        <div className="card-surface p-5 space-y-4">
          <h2 className="text-base font-semibold">Learning Outcomes & Course Structure</h2>
          {analysis?.outcomes && analysis.outcomes.length > 0 ? (
            <ul className="list-disc ps-5 space-y-1.5 text-sm text-slate-700 dark:text-[#B7C6DF] urdu-text">
              {analysis.outcomes.slice(0, 5).map((o, idx) => (
                <li key={idx}>{o}</li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-slate-500 dark:text-[#B7C6DF]">
              No explicit learning outcomes extracted from this document.
            </p>
          )}

          <div className="pt-3 border-t border-slate-200 dark:border-slate-700/60">
            <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-[#B7C6DF] mb-2">
              Individual PDF Exports ({aiLang.toUpperCase()})
            </div>
            <div className="flex flex-wrap gap-2">
              {(["analysis", "summaries", "questions", "study_plan"] as const).map((sec) => (
                <button
                  key={sec}
                  onClick={() => handleExport(sec)}
                  disabled={downloading !== null}
                  className="px-3 py-1.5 rounded-lg border border-slate-300 dark:border-slate-600 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800 disabled:opacity-50"
                >
                  {downloading === sec ? "Generating..." : sec.replace("_", " ").toUpperCase()}
                </button>
              ))}
            </div>
          </div>

          <div className="text-xs text-slate-500 dark:text-[#B7C6DF]">
            Chapters detected: {chapters.map((c) => c.title).slice(0, 4).join(" • ") || "None"}
          </div>
        </div>
      </div>
    </div>
  );
}
