import { useMemo, useState } from "react";
import { CalendarClock, Download, Loader2 } from "lucide-react";
import { downloadReportPdf, extractErrorMessage, generateStudyPlan } from "../api/client";
import { AlertBanner } from "../components/AlertBanner";
import { EmptyState } from "../components/EmptyState";
import { useLanguage } from "../context/LanguageContext";
import { useWorkspace } from "../context/WorkspaceContext";

export function StudyPlannerPage() {
  const { activeSyllabus, selectSyllabus } = useWorkspace();
  const { aiLang } = useLanguage();

  const defaultExam = useMemo(() => {
    const d = new Date();
    d.setDate(d.getDate() + 14);
    return d.toISOString().slice(0, 10);
  }, []);

  const [examDate, setExamDate] = useState(defaultExam);
  const [dailyHours, setDailyHours] = useState(3);
  const [completedIds, setCompletedIds] = useState<number[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!activeSyllabus) return <EmptyState />;

  const toggleCompletedSelection = (id: number) => {
    setCompletedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const handleGenerate = async () => {
    setLoading(true);
    setError(null);
    try {
      await generateStudyPlan(activeSyllabus.id, {
        exam_date: examDate,
        daily_hours: dailyHours,
        completed_topic_ids: completedIds,
        language: aiLang,
      });
      await selectSyllabus(activeSyllabus.id);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const plan = activeSyllabus.study_plan;

  return (
    <div className="space-y-6">
      {error && <AlertBanner type="error" message={error} />}

      <div className="card-surface p-6 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-xl font-bold flex items-center gap-2">
              <CalendarClock className="w-5 h-5 text-[#14B8A6]" />
              Personalized Study Planner
            </h1>
            <p className="text-sm text-slate-600 dark:text-[#B7C6DF]">
              Prioritizes prerequisites, major topics, and difficult units across days before your exam.
            </p>
          </div>
          {plan && (
            <button
              onClick={() => downloadReportPdf(activeSyllabus.id, "study_plan", aiLang)}
              className="inline-flex items-center gap-2 px-3 py-2 rounded-lg bg-[#14B8A6] text-white text-sm font-medium"
            >
              <Download className="w-4 h-4" />
              Export Schedule PDF
            </button>
          )}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1">Examination Date</label>
            <input
              type="date"
              value={examDate}
              onChange={(e) => setExamDate(e.target.value)}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-[#101B33] px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Daily Study Hours</label>
            <input
              type="number"
              min={0.5}
              max={16}
              step={0.5}
              value={dailyHours}
              onChange={(e) => setDailyHours(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-[#101B33] px-3 py-2 text-sm"
            />
          </div>
          <div className="flex items-end">
            <button
              onClick={handleGenerate}
              disabled={loading}
              className="w-full inline-flex items-center justify-center gap-2 px-4 py-2 rounded-lg bg-[#2563EB] hover:bg-blue-700 text-white text-sm font-medium disabled:opacity-60"
            >
              {loading && <Loader2 className="w-4 h-4 animate-spin" />}
              Generate Study Plan
            </button>
          </div>
        </div>

        <div>
          <div className="text-xs font-semibold mb-2">
            Exclude Topics Already Completed:
          </div>
          <div className="flex flex-wrap gap-2">
            {activeSyllabus.topics.map((t) => {
              const checked = t.is_completed || completedIds.includes(t.id);
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => !t.is_completed && toggleCompletedSelection(t.id)}
                  className={`px-3 py-1.5 rounded-lg text-xs border transition-colors urdu-text ${
                    checked
                      ? "bg-[#14B8A6]/15 border-[#14B8A6] text-[#0F766E] dark:text-[#14B8A6]"
                      : "border-slate-300 dark:border-slate-600"
                  }`}
                >
                  {checked ? "✓ " : ""}
                  {t.title}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {plan && (
        <div className="space-y-4">
          <AlertBanner
            type={plan.feasibility_status === "overloaded" ? "error" : "info"}
            message={`Status: ${plan.feasibility_status.toUpperCase()} • Required: ${plan.total_required_hours}h • Available: ${plan.total_available_hours}h — ${plan.advisory}`}
          />

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {plan.days.map((d) => (
              <div key={d.day_number} className="card-surface p-4 space-y-2">
                <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-700 pb-2">
                  <span className="font-semibold text-sm">
                    Day {d.day_number} ({d.date})
                  </span>
                  <span className="text-xs font-medium text-[#14B8A6]">{d.total_hours}h</span>
                </div>
                <ul className="space-y-1.5 text-sm">
                  {d.sessions.map((s, idx) => (
                    <li
                      key={idx}
                      className={`p-2 rounded-lg text-xs ${
                        s.is_revision
                          ? "bg-[#14B8A6]/15 text-[#0F766E] dark:text-teal-200"
                          : "bg-slate-50 dark:bg-[#101B33]"
                      }`}
                    >
                      <div className="font-medium urdu-text">{s.title}</div>
                      <div className="text-[11px] opacity-80">
                        {s.hours}h • {s.difficulty}
                      </div>
                    </li>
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
