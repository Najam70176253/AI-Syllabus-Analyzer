import { FileUp } from "lucide-react";
import { Link } from "react-router-dom";
import { useLanguage } from "../context/LanguageContext";
import { UI_LABELS } from "../i18n/labels";

interface EmptyStateProps {
  title?: string;
  description?: string;
}

export function EmptyState({ title, description }: EmptyStateProps) {
  const { uiLang } = useLanguage();
  const labels = UI_LABELS[uiLang];

  return (
    <div className="card-surface p-10 text-center max-w-xl mx-auto mt-8">
      <div className="w-12 h-12 rounded-xl bg-[#2563EB]/10 text-[#2563EB] dark:text-[#14B8A6] flex items-center justify-center mx-auto mb-4">
        <FileUp className="w-6 h-6" />
      </div>
      <h2 className="text-lg font-semibold mb-2">{title || labels.appTitle}</h2>
      <p className="text-sm text-slate-600 dark:text-[#B7C6DF] mb-6">
        {description || labels.noSyllabus}
      </p>
      <Link
        to="/upload"
        className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-[#2563EB] hover:bg-blue-700 text-white text-sm font-medium transition-colors"
      >
        <FileUp className="w-4 h-4" />
        {labels.uploadCta}
      </Link>
    </div>
  );
}
