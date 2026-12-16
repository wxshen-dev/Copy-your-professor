export type PracticeRoute = {
  id: number;
  title: string;
  provenance: string;
  question_id: number | null;
};

export type PracticeQuestion = {
  id: number;
  course_id: number;
  route_id: number | null;
  question_type: "recall" | "comparison" | "case" | "route";
  title: string;
  prompt: string;
  provenance: string;
  step_count: number;
};

export type ManualQuestionInput = {
  title: string;
  prompt: string;
  question_type: "recall" | "comparison" | "case";
  criteria: { concept_id: number; criterion: string }[];
};

export type RubricStep = {
  concept_id: number;
  concept_title: string;
  criterion: string;
  source_passage_id: number;
  material_id: number;
  locator_kind: string;
  locator_index: number;
};

export type PracticeResult = {
  id: number;
  question_id: number;
  course_id: number;
  answer_text: string;
  self_rating: "unsure" | "partial" | "confident";
  rubric: RubricStep[];
  checked_steps: number[] | null;
  mistake_note: string | null;
  reviewed_at: string | null;
  created_at: string;
};

export type PracticeResultSummary = {
  id: number;
  question_id: number;
  course_id: number;
  self_rating: PracticeResult["self_rating"];
  checked_count: number;
  reviewed_at: string | null;
  created_at: string;
};

export type PracticePage<T> = {
  items: T[];
  total: number;
  limit: number;
  offset: number;
};
