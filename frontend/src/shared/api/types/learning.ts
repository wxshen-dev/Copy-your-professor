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
    | "attachment"
    | "lecture_transcript";
  status: "saved" | "ready" | "needs_ocr" | "failed";
  is_current: boolean;
  byte_size: number;
  processing_error: string | null;
  origin: "manual" | "canvas";
  canvas_url: string | null;
  canvas_modules: string[];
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

export type CanvasImage = {
  file_id: number;
  alt: string;
  available: boolean;
  unavailable_in_canvas: boolean;
};

export type CanvasFile = {
  extension: string;
  file_id: number;
  name: string;
  material_id: number | null;
};

export type Passage = {
  id: number;
  material_id: number;
  locator_kind: "paragraph" | "pdf_page" | "html_block" | "transcript_time";
  locator_index: number;
  text: string;
  unavailable_after: number[];
  images: CanvasImage[];
  files: CanvasFile[];
  pdfs: CanvasFile[];
};

export type PassagePage = {
  unavailable_links: string[];
  images: CanvasImage[];
  attachments: CanvasFile[];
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
  study_guide?: import("../studyAI").StudyGuide | null;
  translations?: import("../studyAI").Translations;
  id: number;
  course_id: number;
  provenance: string;
  evidence_level: string;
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
