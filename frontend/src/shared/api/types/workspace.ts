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

export type Preferences = {
  tutor_language: "zh" | "en";
  practice_language: "zh" | "en";
  daily_budget_minutes: number;
  classroom_mode: "off" | "captions_only";
};

export type ProviderResult = {
  provider: string;
  executable_found: boolean;
  inference_verified: boolean;
  detail: string;
};

export type InferenceStatus = {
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
};
