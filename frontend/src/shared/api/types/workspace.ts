export type DisplayLanguage = "en" | "bilingual" | "zh";

export type Course = {
  id: number;
  code: string | null;
  name: string;
  instructor: string | null;
  term: string | null;
  created_at: string;
};

export type CoursePage = {
  items: Course[];
  total: number;
  limit: number;
  offset: number;
};

export type ProviderResult = {
  provider: string;
  executable_found: boolean;
  inference_verified: boolean;
  detail: string;
};

export type InferenceStatus = {
  study_cli_enabled: boolean;
  cloud_llm_enabled: boolean;
  codex_cli_found: boolean;
  claude_cli_found: boolean;
  inference_verified: boolean;
};

export type StudyTask = {
  id: number;
  course_id: number;
  course_name: string;
  course_code: string | null;
  concept_id: number;
  concept_title: string;
  created_at: string;
};

export type TodayTasks = {
  items: StudyTask[];
  completed_recently: StudyTask[];
  total: number;
  planned_items: TodayPlanItem[];
  planned_total: number;
  focus_exam: {
    id: number;
    title: string;
    due_at: string | null;
    rules_source: string | null;
  } | null;
  signals: {
    id: number;
    title: string;
    rationale: string;
    evidence_level: "E0" | "E1" | "E2" | "E3";
    verification: string;
  }[];
  classroom: {
    id: number;
    status: "running" | "paused" | "ended";
    mode: string;
    origin: string;
    started_at: string;
    duration_ms: number | null;
  } | null;
};

export type TodayPlanItem = {
  id: number;
  assessment_id: number;
  exam_title: string;
  due_at: string | null;
  course_id: number;
  course_name: string;
  course_code: string | null;
  concept_id: number;
  title: string;
  task_kind: "confirm_scope" | "diagnostic" | "review";
  estimated_minutes: number;
  reason: string;
  status: "pending" | "completed" | "skipped";
  position: number;
};
