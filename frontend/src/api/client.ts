import axios from "axios";
import type {
  ComparisonResult,
  GeneratedQuestion,
  LanguageCode,
  StudyPlan,
  SyllabusDetail,
  SyllabusSummaryRow,
  Topic,
} from "../types/syllabus";

const API_BASE = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");

export const api = axios.create({
  baseURL: `${API_BASE}/api`,
  timeout: 120000,
});

api.interceptors.request.use((config) => {
  const customKey = localStorage.getItem("asa_gemini_key");
  if (customKey && customKey.trim()) {
    config.headers["X-Gemini-Api-Key"] = customKey.trim();
  }
  return config;
});

export function extractErrorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const detail = err.response?.data?.detail;
    if (typeof detail === "string" && detail.trim()) return detail;
    if (err.message) return err.message;
  }
  if (err instanceof Error) return err.message;
  return "An unexpected error occurred.";
}

export async function fetchHealth() {
  const { data } = await api.get<{
    status: string;
    app: string;
    version: string;
    ai_configured: boolean;
    primary_model: string;
    fallback_model?: string;
  }>("/health");
  return data;
}

export async function listSyllabi(workspaceId: string): Promise<SyllabusSummaryRow[]> {
  const { data } = await api.get<SyllabusSummaryRow[]>("/syllabi", {
    params: { workspace_id: workspaceId },
  });
  return data;
}

export async function getSyllabus(id: number): Promise<SyllabusDetail> {
  const { data } = await api.get<SyllabusDetail>(`/syllabi/${id}`);
  return data;
}

export async function uploadSyllabus(
  file: File,
  workspaceId: string,
  outputLanguage: LanguageCode,
  runAnalysis: boolean
): Promise<SyllabusDetail> {
  const form = new FormData();
  form.append("file", file);
  form.append("workspace_id", workspaceId);
  form.append("output_language", outputLanguage);
  form.append("run_analysis", String(runAnalysis));

  const { data } = await api.post<SyllabusDetail>("/syllabi/upload", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

export async function deleteSyllabus(id: number): Promise<void> {
  await api.delete(`/syllabi/${id}`);
}

export async function analyzeSyllabus(
  id: number,
  outputLanguage: LanguageCode
): Promise<SyllabusDetail> {
  const { data } = await api.post<SyllabusDetail>(`/syllabi/${id}/analyze`, {
    output_language: outputLanguage,
  });
  return data;
}

export async function summarizeSyllabus(
  id: number,
  language: LanguageCode
): Promise<SyllabusDetail> {
  const { data } = await api.post<SyllabusDetail>(`/syllabi/${id}/summarize`, {
    language,
  });
  return data;
}

export async function translateText(
  text: string,
  targetLanguage: LanguageCode
): Promise<string> {
  const { data } = await api.post<{ translated_text: string }>("/translate", {
    text,
    target_language: targetLanguage,
  });
  return data.translated_text;
}

export async function toggleTopic(topicId: number, isCompleted?: boolean): Promise<Topic> {
  const { data } = await api.patch<Topic>(`/topics/${topicId}/toggle`, {
    is_completed: isCompleted ?? null,
  });
  return data;
}

export async function generateQuestions(
  syllabusId: number,
  payload: {
    topic_id: number | null;
    question_type: "mcq" | "short" | "long" | "conceptual";
    difficulty: "Beginner" | "Intermediate" | "Advanced";
    language: LanguageCode;
    count: number;
  }
): Promise<{ model_used: string; generated_count: number; questions: GeneratedQuestion[] }> {
  const { data } = await api.post(`/syllabi/${syllabusId}/questions`, payload);
  return data;
}

export async function generateStudyPlan(
  syllabusId: number,
  payload: {
    exam_date: string;
    daily_hours: number;
    completed_topic_ids: number[];
    language: LanguageCode;
  }
): Promise<StudyPlan> {
  const { data } = await api.post<StudyPlan>(`/syllabi/${syllabusId}/study-plan`, payload);
  return data;
}

export async function sendChatMessage(
  syllabusId: number,
  message: string,
  language: LanguageCode
): Promise<{
  id: number;
  answer: string;
  grounded_in_syllabus: boolean;
  referenced_topics: string[];
}> {
  const { data } = await api.post(`/syllabi/${syllabusId}/chat`, { message, language });
  return data;
}

export async function compareSyllabi(
  syllabusIds: number[],
  language: LanguageCode
): Promise<ComparisonResult> {
  const { data } = await api.post<ComparisonResult>("/syllabi/compare", {
    syllabus_ids: syllabusIds,
    language,
  });
  return data;
}

export async function downloadReportPdf(
  syllabusId: number,
  section: "complete" | "analysis" | "summaries" | "questions" | "study_plan",
  language: LanguageCode
): Promise<void> {
  const response = await api.get(`/syllabi/${syllabusId}/report`, {
    params: { section, language },
    responseType: "blob",
  });
  const url = URL.createObjectURL(new Blob([response.data], { type: "application/pdf" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = `syllabus_${syllabusId}_${section}_${language}.pdf`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
