import React, { useState } from "react";
import { NavLink } from "react-router-dom";
import {
  BookOpen,
  CalendarClock,
  FileSearch,
  FileUp,
  GitCompare,
  HelpCircle,
  LayoutDashboard,
  Menu,
  MessageSquareText,
  Moon,
  Settings,
  Sparkles,
  Sun,
  X,
} from "lucide-react";
import { useLanguage } from "../context/LanguageContext";
import { useTheme } from "../context/ThemeContext";
import { useWorkspace } from "../context/WorkspaceContext";
import { UI_LABELS } from "../i18n/labels";

export function Layout({ children }: { children: React.ReactNode }) {
  const { theme, toggleTheme } = useTheme();
  const { uiLang, setUiLang, aiLang, setAiLang } = useLanguage();
  const { syllabi, activeSyllabus, selectSyllabus } = useWorkspace();
  const [mobileOpen, setMobileOpen] = useState(false);

  const t = UI_LABELS[uiLang];

  const navItems = [
    { to: "/", label: t.nav.dashboard, icon: LayoutDashboard },
    { to: "/upload", label: t.nav.upload, icon: FileUp },
    { to: "/analysis", label: t.nav.analysis, icon: FileSearch },
    { to: "/summaries", label: t.nav.summaries, icon: BookOpen },
    { to: "/important", label: t.nav.important, icon: Sparkles },
    { to: "/questions", label: t.nav.questions, icon: HelpCircle },
    { to: "/planner", label: t.nav.planner, icon: CalendarClock },
    { to: "/chat", label: t.nav.chat, icon: MessageSquareText },
    { to: "/compare", label: t.nav.compare, icon: GitCompare },
    { to: "/settings", label: t.nav.settings, icon: Settings },
  ];

  const sidebarContent = (
    <div className="flex flex-col h-full bg-white dark:bg-[#1C2B45] border-e border-slate-200 dark:border-slate-700/60">
      <div className="px-5 py-4 border-b border-slate-200 dark:border-slate-700/60 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-[#14213D] dark:bg-[#14B8A6] text-white dark:text-[#101B33] flex items-center justify-center font-bold text-sm">
            AI
          </div>
          <span className="font-bold text-sm tracking-tight">{t.appTitle}</span>
        </div>
        <button
          onClick={() => setMobileOpen(false)}
          className="lg:hidden p-1 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-700"
          aria-label="Close navigation"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-[#2563EB] text-white shadow-sm"
                    : "text-slate-700 dark:text-[#B7C6DF] hover:bg-slate-100 dark:hover:bg-slate-800/60"
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span className="truncate">{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      <div className="p-4 border-t border-slate-200 dark:border-slate-700/60 text-xs text-slate-500 dark:text-[#B7C6DF]">
        EN / اردو • Light & Dark SaaS
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#F5F7FC] text-[#14213D] dark:bg-[#101B33] dark:text-[#F8FAFC]">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen">
        {sidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="w-64 h-full shadow-xl">{sidebarContent}</div>
          <div
            className="flex-1 bg-black/40"
            onClick={() => setMobileOpen(false)}
          />
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 bg-white/90 dark:bg-[#1C2B45]/90 backdrop-blur border-b border-slate-200 dark:border-slate-700/60 px-4 lg:px-6 py-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <button
                onClick={() => setMobileOpen(true)}
                className="lg:hidden p-2 rounded-lg border border-slate-200 dark:border-slate-700"
                aria-label="Open navigation"
              >
                <Menu className="w-5 h-5" />
              </button>

              {syllabi.length > 0 && (
                <div className="flex items-center gap-2">
                  <span className="hidden sm:inline text-xs font-medium text-slate-500 dark:text-[#B7C6DF]">
                    {t.activeCourse}:
                  </span>
                  <select
                    value={activeSyllabus?.id || ""}
                    onChange={(e) => selectSyllabus(Number(e.target.value))}
                    className="text-sm rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-[#101B33] px-2.5 py-1.5 max-w-[240px] truncate"
                  >
                    {syllabi.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.course_code ? `${s.course_code} — ` : ""}
                        {s.course_title || s.filename}
                      </option>
                    ))}
                  </select>
                </div>
              )}
            </div>

            <div className="flex items-center gap-2">
              {/* AI Output Language Selector */}
              <div className="flex items-center rounded-lg border border-slate-200 dark:border-slate-700 p-0.5 text-xs">
                <span className="px-2 text-slate-500 dark:text-[#B7C6DF] hidden md:inline">
                  {t.aiOutputLang}:
                </span>
                <button
                  onClick={() => setAiLang("en")}
                  className={`px-2 py-1 rounded-md font-medium ${
                    aiLang === "en"
                      ? "bg-[#14B8A6] text-white"
                      : "text-slate-600 dark:text-[#B7C6DF]"
                  }`}
                >
                  EN
                </button>
                <button
                  onClick={() => setAiLang("ur")}
                  className={`px-2 py-1 rounded-md font-medium ${
                    aiLang === "ur"
                      ? "bg-[#14B8A6] text-white"
                      : "text-slate-600 dark:text-[#B7C6DF]"
                  }`}
                >
                  اردو
                </button>
              </div>

              {/* UI RTL/LTR Switch */}
              <button
                onClick={() => setUiLang(uiLang === "en" ? "ur" : "en")}
                className="px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
                title="Switch Interface Language & RTL/LTR"
              >
                {uiLang === "en" ? "UI: اردو" : "UI: EN"}
              </button>

              {/* Theme Toggle */}
              <button
                onClick={toggleTheme}
                className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
                aria-label="Toggle Light/Dark theme"
              >
                {theme === "dark" ? (
                  <>
                    <Sun className="w-4 h-4 text-amber-400" />
                    <span className="hidden sm:inline">{t.themeLight}</span>
                  </>
                ) : (
                  <>
                    <Moon className="w-4 h-4 text-[#14213D]" />
                    <span className="hidden sm:inline">{t.themeDark}</span>
                  </>
                )}
              </button>
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
