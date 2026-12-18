import React, { useState } from "react";
import { Loader2, MessageSquareText, Send } from "lucide-react";
import { extractErrorMessage, sendChatMessage } from "../api/client";
import { AlertBanner } from "../components/AlertBanner";
import { EmptyState } from "../components/EmptyState";
import { useLanguage } from "../context/LanguageContext";
import { useWorkspace } from "../context/WorkspaceContext";

export function ChatbotPage() {
  const { activeSyllabus, selectSyllabus } = useWorkspace();
  const { aiLang } = useLanguage();
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [lastMeta, setLastMeta] = useState<{
    grounded: boolean;
    topics: string[];
  } | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (!activeSyllabus) return <EmptyState />;

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    const msg = input.trim();
    if (!msg) return;

    setSending(true);
    setError(null);
    try {
      const res = await sendChatMessage(activeSyllabus.id, msg, aiLang);
      setLastMeta({ grounded: res.grounded_in_syllabus, topics: res.referenced_topics });
      setInput("");
      await selectSyllabus(activeSyllabus.id);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="space-y-4">
      {error && <AlertBanner type="error" message={error} />}

      <div className="card-surface p-5">
        <h1 className="text-xl font-bold flex items-center gap-2">
          <MessageSquareText className="w-5 h-5 text-[#2563EB]" />
          AI Study Chatbot
        </h1>
        <p className="text-sm text-slate-600 dark:text-[#B7C6DF]">
          Ask questions in English or Urdu. Responses are strictly grounded in your uploaded syllabus.
        </p>
      </div>

      <div className="card-surface p-5 flex flex-col h-[520px]">
        <div className="flex-1 overflow-y-auto space-y-3 pe-1">
          {activeSyllabus.chat_messages.length === 0 && (
            <div className="text-center text-sm text-slate-500 dark:text-[#B7C6DF] py-16">
              Ask about topics, prerequisites, course objectives, or study advice for{" "}
              <strong>{activeSyllabus.analysis?.course_title || activeSyllabus.filename}</strong>.
            </div>
          )}

          {activeSyllabus.chat_messages.map((m) => (
            <div
              key={m.id}
              className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}
            >
              <div
                className={`max-w-[80%] rounded-xl px-4 py-3 text-sm whitespace-pre-wrap urdu-text ${
                  m.role === "user"
                    ? "bg-[#2563EB] text-white"
                    : "bg-slate-100 dark:bg-[#101B33] text-[#14213D] dark:text-[#F8FAFC]"
                }`}
              >
                {m.content}
              </div>
            </div>
          ))}
        </div>

        {lastMeta && (
          <div className="text-xs text-slate-500 dark:text-[#B7C6DF] py-2 border-t border-slate-200 dark:border-slate-700 mt-2">
            {lastMeta.grounded ? "Grounded in syllabus" : "Outside uploaded syllabus scope"}
            {lastMeta.topics.length > 0 && ` • Referenced: ${lastMeta.topics.join(", ")}`}
          </div>
        )}

        <form onSubmit={handleSend} className="flex gap-2 pt-3 border-t border-slate-200 dark:border-slate-700">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={
              aiLang === "ur"
                ? "اپنے سلیبس کے بارے میں سوال پوچھیں..."
                : "Ask a question about your syllabus..."
            }
            className="flex-1 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-[#101B33] px-3 py-2 text-sm urdu-text"
          />
          <button
            type="submit"
            disabled={sending}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#14B8A6] hover:bg-teal-600 text-white text-sm font-medium disabled:opacity-60"
          >
            {sending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
            Send
          </button>
        </form>
      </div>
    </div>
  );
}
