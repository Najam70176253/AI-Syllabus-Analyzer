import { AlertCircle, CheckCircle2, Info } from "lucide-react";

interface AlertBannerProps {
  type?: "error" | "success" | "info";
  message: string;
}

export function AlertBanner({ type = "info", message }: AlertBannerProps) {
  const styles = {
    error:
      "bg-red-50 border-red-200 text-red-800 dark:bg-red-950/40 dark:border-red-800/60 dark:text-red-200",
    success:
      "bg-teal-50 border-teal-200 text-teal-900 dark:bg-teal-950/40 dark:border-teal-700/60 dark:text-teal-200",
    info: "bg-blue-50 border-blue-200 text-blue-900 dark:bg-blue-950/40 dark:border-blue-800/60 dark:text-blue-200",
  }[type];

  const Icon = type === "error" ? AlertCircle : type === "success" ? CheckCircle2 : Info;

  return (
    <div className={`flex items-start gap-3 rounded-xl border px-4 py-3 text-sm ${styles}`}>
      <Icon className="w-4 h-4 mt-0.5 shrink-0" />
      <div className="flex-1 whitespace-pre-wrap">{message}</div>
    </div>
  );
}
