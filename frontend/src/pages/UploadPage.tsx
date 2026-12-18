import React, { useState } from "react";
import { FileUp, Loader2, Trash2 } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { deleteSyllabus, extractErrorMessage, uploadSyllabus } from "../api/client";
import { AlertBanner } from "../components/AlertBanner";
import { useLanguage } from "../context/LanguageContext";
import { useWorkspace } from "../context/WorkspaceContext";
import type { LanguageCode } from "../types/syllabus";

export function UploadPage() {
  const { workspaceId, syllabi, refreshList, selectSyllabus, setActiveSyllabus } = useWorkspace();
  const { aiLang } = useLanguage();
  const navigate = useNavigate();

  const [file, setFile] = useState<File | null>(null);
  const [outputLang, setOutputLang] = useState<LanguageCode>(aiLang);
  const [runAnalysis, setRunAnalysis] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [warnings, setWarnings] = useState<string[]>([]);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError("Please select a PDF or DOCX syllabus file first.");
      return;
    }
    setUploading(true);
    setError(null);
    setSuccess(null);
    setWarnings([]);

    try {
      const detail = await uploadSyllabus(file, workspaceId, outputLang, runAnalysis);
      setActiveSyllabus(detail);
      localStorage.setItem("asa_active_syllabus_id", String(detail.id));
      await refreshList();
      setWarnings(detail.warnings || []);
      setSuccess(`Successfully processed '${detail.filename}'.`);
      setFile(null);
      if (detail.analysis) {
        navigate("/analysis");
      }
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await deleteSyllabus(id);
      await refreshList();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <div className="card-surface p-6">
        <h1 className="text-xl font-bold mb-1">Upload Course Syllabus</h1>
        <p className="text-sm text-slate-600 dark:text-[#B7C6DF] mb-5">
          Upload English, Urdu, or mixed-language syllabi in PDF (native or scanned) or DOCX format.
        </p>

        {error && (
          <div className="mb-4">
            <AlertBanner type="error" message={error} />
          </div>
        )}
        {success && (
          <div className="mb-4">
            <AlertBanner type="success" message={success} />
          </div>
        )}
        {warnings.map((w, i) => (
          <div key={i} className="mb-3">
            <AlertBanner type="info" message={w} />
          </div>
        ))}

        <form onSubmit={handleUpload} className="space-y-4">
          <label className="block border-2 border-dashed border-slate-300 dark:border-slate-600 rounded-xl p-8 text-center cursor-pointer hover:border-[#2563EB] dark:hover:border-[#14B8A6] transition-colors">
            <FileUp className="w-8 h-8 mx-auto mb-2 text-[#2563EB] dark:text-[#14B8A6]" />
            <div className="text-sm font-medium">
              {file ? file.name : "Click to choose a .pdf or .docx syllabus file"}
            </div>
            <div className="text-xs text-slate-500 dark:text-[#B7C6DF] mt-1">
              Supports PDF/DOCX files up to 4 MB. Scanned PDF OCR uses OpenRouter Vision.
            </div>
            <input
              type="file"
              accept=".pdf,.docx"
              className="hidden"
              onChange={(e) => {
                const selected = e.target.files?.[0] || null;
                if (selected && selected.size > 4 * 1024 * 1024) {
                  setError("File is too large. Please upload a file smaller than 4 MB.");
                  setFile(null);
                  e.currentTarget.value = "";
                  return;
                }
                setError(null);
                setFile(selected);
              }}
            />
          </label>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold mb-1">Analysis Language</label>
              <select
                value={outputLang}
                onChange={(e) => setOutputLang(e.target.value as LanguageCode)}
                className="w-full rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-[#101B33] px-3 py-2 text-sm"
              >
                <option value="en">English</option>
                <option value="ur">Urdu (اردو)</option>
              </select>
            </div>

            <div className="flex items-end">
              <label className="flex items-center gap-2 text-sm cursor-pointer py-2">
                <input
                  type="checkbox"
                  checked={runAnalysis}
                  onChange={(e) => setRunAnalysis(e.target.checked)}
                  className="rounded border-slate-300"
                />
                <span>Run AI syllabus extraction immediately</span>
              </label>
            </div>
          </div>

          <button
            type="submit"
            disabled={uploading}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#2563EB] hover:bg-blue-700 text-white text-sm font-medium disabled:opacity-60"
          >
            {uploading && <Loader2 className="w-4 h-4 animate-spin" />}
            {uploading ? "Processing & Analyzing..." : "Upload & Analyze Syllabus"}
          </button>
        </form>
      </div>

      {/* Uploaded Syllabi Table */}
      <div className="card-surface p-6">
        <h2 className="text-base font-semibold mb-4">Uploaded Syllabi ({syllabi.length})</h2>
        {syllabi.length === 0 ? (
          <p className="text-sm text-slate-500 dark:text-[#B7C6DF]">No syllabi uploaded in this workspace yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="border-b border-slate-200 dark:border-slate-700 text-xs uppercase text-slate-500 dark:text-[#B7C6DF]">
                <tr>
                  <th className="py-2 pe-4">Course / File</th>
                  <th className="py-2 pe-4">Language</th>
                  <th className="py-2 pe-4">Extraction</th>
                  <th className="py-2 pe-4">Progress</th>
                  <th className="py-2 text-end">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-700/60">
                {syllabi.map((s) => (
                  <tr key={s.id}>
                    <td className="py-3 pe-4">
                      <div className="font-medium urdu-text">
                        {s.course_code ? `${s.course_code} — ` : ""}
                        {s.course_title || s.filename}
                      </div>
                      <div className="text-xs text-slate-500 dark:text-[#B7C6DF]">
                        {s.filename} • {s.page_count} page(s)
                      </div>
                    </td>
                    <td className="py-3 pe-4 uppercase text-xs">{s.detected_language}</td>
                    <td className="py-3 pe-4 text-xs">{s.extraction_method}</td>
                    <td className="py-3 pe-4 text-xs">
                      {s.completed_topics}/{s.total_topics} ({s.progress_percent}%)
                    </td>
                    <td className="py-3 text-end space-x-2">
                      <button
                        onClick={() => {
                          selectSyllabus(s.id);
                          navigate("/");
                        }}
                        className="px-3 py-1 rounded-md bg-[#14B8A6]/15 text-[#0F766E] dark:text-[#14B8A6] text-xs font-medium"
                      >
                        Open
                      </button>
                      <button
                        onClick={() => handleDelete(s.id)}
                        className="p-1.5 rounded-md text-red-600 hover:bg-red-50 dark:hover:bg-red-950/30 inline-flex align-middle"
                        aria-label="Delete syllabus"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
