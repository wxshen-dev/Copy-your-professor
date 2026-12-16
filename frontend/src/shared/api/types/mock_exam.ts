export type MockQuestion = {
  id: number;
  title: string;
  prompt: string;
  question_type: string;
  provenance: string;
  rubric: Array<{
    concept_id: number;
    concept_title: string;
    criterion: string;
    source_passage_id: number;
    material_id: number;
    locator_kind: string;
    locator_index: number;
  }> | null;
};

export type MockExam = {
  id: number;
  course_id: number;
  assessment_id: number;
  status: "in_progress" | "submitted";
  rules_note: string;
  questions: MockQuestion[];
  answers: Record<string, string>;
  created_at: string;
  submitted_at: string | null;
};

export type MockExamSummary = {
  id: number;
  status: MockExam["status"];
  question_count: number;
  answered_count: number;
  created_at: string;
  submitted_at: string | null;
};

export type MockExamPage = { items: MockExamSummary[]; total: number };
