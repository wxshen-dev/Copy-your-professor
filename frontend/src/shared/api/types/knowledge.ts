export type ConceptGroup = {
  id: number;
  position: number;
  title: string;
  subtitle: string | null;
};

export type GraphNode = {
  id: number;
  group_id: number | null;
  map_order: number | null;
  title: string;
  summary: string;
  source_passage_id: number;
  evidence_level: "E0" | "E1" | "E2" | "E3";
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

export type Graph = {
  groups: ConceptGroup[];
  nodes: GraphNode[];
  relations: GraphRelation[];
  routes: GraphRoute[];
  truncated: { nodes: boolean; relations: boolean; routes: boolean };
};
