export type LanguageCode = "en" | "ur";

export interface Topic {
  id: number;
  chapter_id: number | null;
  title: string;
  subtopics: string[];
  importance_level: "major" | "minor";
  importance_score: number;
  importance_reason: string | null;
  difficulty: "Beginner" | "Intermediate" | "Advanced";
  prerequisites: string[];
  related_topics: string[];
  summary_en: string | null;
  summary_ur: string | null;
  simple_explanation_en: string | null;
  simple_explanation_ur: string | null;
  is_completed: boolean;
}

export interface Chapter {
  id: number;
  order_index: number;
  title: string;
  description: string | null;
  topics: Topic[];
}

export interface SyllabusAnalysis {
  course_title: string | null;
  course_code: string | null;
  description: string | null;
  objectives: string[];
  outcomes: string[];
  references: string[];
  overall_summary_en: string | null;
  overall_summary_ur: string | null;
  ai_model_used: string | null;
}

export interface GeneratedQuestion {
  id: number;
  topic_id: number | null;
  question_type: "mcq" | "short" | "long" | "conceptual";
  difficulty: "Beginner" | "Intermediate" | "Advanced";
  language: LanguageCode;
  question_text: string;
  options: string[];
  correct_answer: string;
  explanation: string | null;
}

export interface StudySessionItem {
  topic_id: number | null;
  title: string;
  hours: number;
  difficulty: string;
  importance_level: string;
  is_revision: boolean;
}

export interface StudyDayItem {
  day_number: number;
  date: string;
  total_hours: number;
  sessions: StudySessionItem[];
}

export interface StudyPlan {
  id?: number;
  exam_date: string;
  start_date: string;
  total_days: number;
  daily_hours: number;
  pending_topics_count: number;
  completed_topics_count: number;
  total_required_hours: number;
  total_available_hours: number;
  feasibility_status: "comfortable" | "tight" | "overloaded";
  advisory: string;
  days: StudyDayItem[];
}

export interface ChatMessage {
  id: number;
  role: "user" | "assistant";
  language: LanguageCode;
  content: string;
  created_at?: string;
}

export interface SyllabusStats {
  total_chapters: number;
  total_topics: number;
  total_subtopics: number;
  completed_topics: number;
  progress_percent: number;
  difficulty_distribution: Record<"Beginner" | "Intermediate" | "Advanced", number>;
  importance_distribution: Record<"major" | "minor", number>;
}

export interface SyllabusSummaryRow {
  id: number;
  workspace_id: string;
  filename: string;
  file_type: string;
  detected_language: string;
  extraction_method: string;
  page_count: number;
  course_title: string | null;
  course_code: string | null;
  has_analysis: boolean;
  total_topics: number;
  completed_topics: number;
  progress_percent: number;
  created_at: string | null;
}

export interface SyllabusDetail {
  id: number;
  workspace_id: string;
  filename: string;
  file_type: string;
  file_size_bytes: number;
  detected_language: string;
  extraction_method: string;
  page_count: number;
  raw_text: string;
  created_at: string | null;
  warnings: string[];
  stats: SyllabusStats;
  analysis: SyllabusAnalysis | null;
  chapters: Chapter[];
  topics: Topic[];
  questions: GeneratedQuestion[];
  study_plan: StudyPlan | null;
  chat_messages: ChatMessage[];
}

export interface ComparisonResult {
  model_used: string;
  shared_topics: {
    topic_name: string;
    courses_present: string[];
    similarity_note: string;
  }[];
  unique_topics_by_course: {
    course_label: string;
    unique_topics: string[];
  }[];
  summary: string;
}
