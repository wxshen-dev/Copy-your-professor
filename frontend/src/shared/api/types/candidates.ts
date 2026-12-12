export type CandidateChange = {
  id: number;
  course_id: number;
  passage_id: number;
  kind: "concept" | "relation" | "signal";
  status: "pending" | "accepted" | "rejected";
  proposal: Record<string, string | number | null>;
  accepted_id: number | null;
  material_id: number;
  material_title: string;
  locator_kind: string;
  locator_index: number;
  source_text: string;
  source_current: boolean;
};

export type CandidatePage = {
  items: CandidateChange[];
  total: number;
  limit: number;
  offset: number;
};
