export type ConceptGroup = {
  id: number;
  position: number;
  title: string;
  subtitle: string | null;
};

export type GraphNode = {
  review_scope?: string | null;
  guide?: import("../studyAI").StudyPriority | null;
  id: number;
  group_id: number | null;
  map_order: number | null;
  title: string;
  summary: string;
  source_passage_id: number;
  evidence_level: "E0" | "E1" | "E2" | "E3";
  signal?: {
    title: string;
    rationale: string;
    signal_type: "exam_related" | "lecture_emphasis" | "reasoning_pattern" | "answer_expectation" | "reading_based";
    verification: "verified" | "unverified";
    claim_kind: string;
    evidence_level: "E0" | "E1" | "E2" | "E3";
    passage_id: number;
    material_id: number;
    locator_index: number;
    source_title: string;
    quote: string;
    timestamp?: string | null;
  } | null;
  assessment_scope: "unknown" | "in" | "out";
  provenance: "student" | "reference_fixture" | "accepted_candidate";
};

export type GraphRelation = {
  id: number;
  source_id: number;
  target_id: number;
  relation_type: string;
  label: string;
  provenance: string;
};

export type GraphRoute = {
  id: number;
  position: number;
  title: string;
  question: string | null;
  provenance: string;
  steps: {
    id: number;
    concept_id: number;
    position: number;
    guidance: string;
  }[];
};

export type MapWeek = { day: string; ids: number[] };
export type Graph = {
  weeks?: MapWeek[];
  review_links?: { source_id: number; target_id: number }[];
  groups: ConceptGroup[];
  nodes: GraphNode[];
  relations: GraphRelation[];
  routes: GraphRoute[];
  truncated: { nodes: boolean; relations: boolean; routes: boolean };
};
