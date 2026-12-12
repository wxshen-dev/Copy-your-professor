export type EvidenceRecord = {
  id: number;
  course_id: number;
  passage_id: number;
  claim_text: string;
  claim_kind:
    | "rubric"
    | "instructor_statement"
    | "source_excerpt"
    | "reference_analysis"
    | "student_note";
  speaker: string | null;
  verification: "unverified" | "verified" | "conflicted";
  source_note: string | null;
  material_id: number;
  material_title: string;
  locator_kind: string;
  locator_index: number;
  source_text: string;
  source_current: boolean;
};

export type ProfessorSignal = {
  id: number;
  concept_id: number;
  concept_title: string;
  evidence_id: number;
  signal_type:
    | "exam_related"
    | "lecture_emphasis"
    | "reading_based"
    | "reasoning_pattern"
    | "answer_expectation";
  title: string;
  rationale: string;
  evidence_level: "E0" | "E1" | "E2" | "E3";
  evidence: EvidenceRecord;
};

export type LensPage = {
  items: ProfessorSignal[];
  counts: Record<"E0" | "E1" | "E2" | "E3", number>;
  total: number;
  limit: number;
  offset: number;
};

export type EvidencePage = {
  items: EvidenceRecord[];
  total: number;
  limit: number;
  offset: number;
};
