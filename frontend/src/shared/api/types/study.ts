import type { Concept } from "./learning";

export type StudyContext = {
  concept: Concept;
  signals: {
    id: number;
    title: string;
    rationale: string;
    evidence_level: string;
    claim_kind: string;
    claim_text: string;
    verification: string;
    source_passage_id: number;
  }[];
  related: {
    id: number;
    title: string;
    relation: string;
    direction: "incoming" | "outgoing";
  }[];
  practice_route_id: number | null;
};

export type StudyOption = { id: number; title: string };
