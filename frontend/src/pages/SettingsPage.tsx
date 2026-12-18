import { useEffect, useState } from "react";
import { Settings as SettingsIcon } from "lucide-react";
import { fetchHealth } from "../api/client";
import { AlertBanner } from "../components/AlertBanner";
import { useLanguage } from "../context/LanguageContext";
import { useTheme } from "../context/ThemeContext";
import { useWorkspace } from "../context/WorkspaceContext";

export function SettingsPage() {
  const { theme, setTheme } = useTheme();
  const { uiLang, setUiLang, aiLang, setAiLang } = useLanguage();
  const { workspaceId, setWorkspaceId } = useWorkspace();

  const [wsInput, setWsInput] = useState(workspaceId);
  const [apiKeyInput, setApiKeyInput] = useState(
    () => localStorage.getItem("asa_gemini_key") || ""
  );
  const [savedNotice, setSavedNotice] = useState<string | null>(null);
  const [health, setHealth] = useState<{
    status: string;
    ai_configured: boolean;
    primary_model: string;
  } | null>(null);

  useEffect(() => {
    fetchHealth()
      .then(setHealth)
      .catch(() => setHealth(null));
  }, []);

  const handleSave = () => {
    setWorkspaceId(wsInput);
    if (apiKeyInput.trim()) {
      localStorage.setItem("asa_gemini_key", apiKeyInput.trim());
    } else {
      localStorage.removeItem("asa_gemini_key");
    }
    setSavedNotice("Settings saved.");
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div className="card-surface p-6 space-y-5">
        <h1 className="text-xl font-bold flex items-center gap-2">
          <SettingsIcon className="w-5 h-5 text-[#2563EB]" />
          Application Settings
        </h1>

        {savedNotice && <AlertBanner type="success" message={savedNotice} />}

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1">Theme Mode</label>
            <select
              value={theme}
              onChange={(e) => setTheme(e.target.value as "light" | "dark")}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-[#101B33] px-3 py-2 text-sm"
            >
              <option value="light">Light Mode (#F5F7FC)</option>
              <option value="dark">Dark Mode (#101B33)</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1">Interface Language & Layout</label>
            <select
              value={uiLang}
              onChange={(e) => setUiLang(e.target.value as "en" | "ur")}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-[#101B33] px-3 py-2 text-sm"
            >
              <option value="en">English (LTR)</option>
              <option value="ur">Urdu — اردو (RTL)</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1">Default AI Output Language</label>
            <select
              value={aiLang}
              onChange={(e) => setAiLang(e.target.value as "en" | "ur")}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-[#101B33] px-3 py-2 text-sm"
            >
              <option value="en">English</option>
              <option value="ur">Urdu (اردو)</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1">Workspace ID</label>
            <input
              type="text"
              value={wsInput}
              onChange={(e) => setWsInput(e.target.value)}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-[#101B33] px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold mb-1">
            Optional Browser Gemini API Key Override (kept locally in browser only)
          </label>
          <input
            type="password"
            value={apiKeyInput}
            onChange={(e) => setApiKeyInput(e.target.value)}
            placeholder="Leave empty to use server .env GEMINI_API_KEY"
            className="w-full rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-[#101B33] px-3 py-2 text-sm"
          />
        </div>

        <button
          onClick={handleSave}
          className="px-4 py-2 rounded-lg bg-[#2563EB] hover:bg-blue-700 text-white text-sm font-medium"
        >
          Save Settings
        </button>
      </div>

      <div className="card-surface p-5 text-sm space-y-1">
        <div className="font-semibold">Backend Service Status</div>
        {health ? (
          <div className="text-slate-600 dark:text-[#B7C6DF]">
            API: <strong>{health.status}</strong> • Model: <strong>{health.primary_model}</strong> •
            Server API Key Configured: <strong>{health.ai_configured ? "Yes" : "No"}</strong>
          </div>
        ) : (
          <div className="text-red-500">Backend API unreachable. Start uvicorn on port 8000.</div>
        )}
      </div>
    </div>
  );
}
