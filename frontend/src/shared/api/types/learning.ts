export type Material = {
  id: number;
  course_id: number;
  title: string;
  original_name: string | null;
  source_kind:
    | "manual_text"
    | "uploaded_text"
    | "pdf"
    | "canvas_html"
    | "lecture_transcript";
  status: "ready" | "needs_ocr" | "failed";
  is_current: boolean;
  byte_size: number;
  processing_error: string | null;
  origin: "manual" | "canvas";
  created_at: string;
};

export type MaterialPage = {
  items: Material[];
  total: number;
  ready: number;
  needs_attention: number;
  limit: number;
  offset: number;
};

export type Passage = {
  id: number;
  material_id: number;
  locator_kind: "paragraph" | "pdf_page";
  locator_index: number;
  text: string;
};

export type PassagePage = {
  items: Passage[];
  total: number;
  limit: number;
  offset: number;
};

export type ExplanationPart = {
  title: string;
  what: string;
  why: string;
  example: string;
  english: string;
};

export type Concept = {
  id: number;
  course_id: number;
  title: string;
  summary: string;
  what_text: string | null;
  why_text: string | null;
  example_text: string | null;
  english_text: string | null;
  traps_text: string | null;
  why_matters: string | null;
  explanation_parts: ExplanationPart[] | null;
  source_passage_id: number;
  source_title: string;
  material_id: number;
  group_id: number | null;
  map_order: number | null;
  locator_kind: string;
  locator_index: number;
  source_text: string | null;
  created_at: string;
};

export type ConceptPage = {
  items: Concept[];
  total: number;
  limit: number;
  offset: number;
};

export type Attempt = {
  id: number;
  course_id: number;
  concept_id: number;
  answer_text: string;
  self_rating: "unsure" | "partial" | "confident";
  created_at: string;
};

export type AttemptPage = {
  items: Attempt[];
  total: number;
  limit: number;
  offset: number;
};
