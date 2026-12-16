export type Exam = {
  id: number;
  course_id: number;
  title: string;
  due_at: string | null;
  format_note: string | null;
  allowed_aids: string | null;
  scope_note: string | null;
  rules_source: string | null;
  kind: "exam";
  origin: "manual" | "canvas_quiz";
  html_url: string | null;
};

export type ExamInput = Pick<
  Exam,
  "title" | "format_note" | "allowed_aids" | "scope_note" | "rules_source"
> & { due_at: string | null };

export type ExamTopic = {
  topic_id: number | null;
  concept_id: number;
  title: string;
  concept_source_passage_id: number;
  material_id: number;
  source_title: string;
  locator_kind: string;
  locator_index: number;
  provenance: string;
  evidence_level: "E0" | "E1" | "E2" | "E3";
  scope: "unknown" | "in" | "out";
  importance: "unknown" | "low" | "medium" | "high";
  rationale: string | null;
  source_passage_id: number | null;
  updated_at: string | null;
};

export type ExamTopicInput = Pick<ExamTopic, "scope" | "importance"> & {
  reason: string;
  source_passage_id: number | null;
};

export type ExamTopicRevision = {
  id: number;
  topic_id: number;
  old_scope: ExamTopic["scope"];
  new_scope: ExamTopic["scope"];
  old_importance: ExamTopic["importance"];
  new_importance: ExamTopic["importance"];
  reason: string;
  source_passage_id: number | null;
  created_at: string;
};

export type PlanItem = {
  id: number;
  concept_id: number;
  title: string;
  task_kind: "confirm_scope" | "diagnostic" | "review";
  estimated_minutes: number;
  reason: string;
  status: "pending" | "completed" | "skipped";
  position: number;
};

export type StudyPlan = {
  id: number;
  assessment_id: number;
  budget_minutes: number;
  scheduled_minutes: number;
  remaining_minutes: number;
  created_at: string;
  items: PlanItem[];
};

export type Page<T> = {
  items: T[];
  total: number;
  limit: number;
  offset: number;
};
