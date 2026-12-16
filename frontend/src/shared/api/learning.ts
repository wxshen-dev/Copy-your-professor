import { request } from "./client";
import type {
  Material,
  LibraryQuery,
  LibraryPage,
  MaterialPage,
  Passage,
  PassagePage,
  ExplanationPart,
  Concept,
  ConceptPage,
  Attempt,
  AttemptPage,
} from "./types";

export const learningApi = {
  library: (courseId: number, query: LibraryQuery, signal: AbortSignal) => {
    const params = new URLSearchParams();
    for (const [key, value] of Object.entries(query)) {
      if (value !== "" && value !== 0) params.set(key, String(value));
    }
    return request<LibraryPage>(`/courses/${courseId}/library?${params}`, {
      signal,
    });
  },
  materials: (courseId: number, search = "", status = "", offset = 0) =>
    request<MaterialPage>(
      `/courses/${courseId}/materials?limit=50&offset=${offset}&search=${encodeURIComponent(search)}${status ? `&status=${status}` : ""}`,
    ),
  material: (courseId: number, materialId: number) =>
    request<Material & { passage_count: number }>(
      `/courses/${courseId}/materials/${materialId}`,
    ),
  passage: (courseId: number, passageId: number, signal: AbortSignal) =>
    request<Passage>(`/courses/${courseId}/passages/${passageId}`, { signal }),
  passages: (
    courseId: number,
    materialId: number,
    offset = 0,
    anchor?: number | null,
  ) =>
    request<PassagePage>(
      `/courses/${courseId}/materials/${materialId}/passages?limit=20&offset=${offset}${anchor ? "&anchor_id=" + anchor : ""}`,
    ),
  uploadMaterial: (courseId: number, file: File) => {
    const body = new FormData();
    body.append("file", file);
    return request<Material>(`/courses/${courseId}/materials`, {
      method: "POST",
      body,
    });
  },
  concepts: (courseId: number, offset = 0) =>
    request<ConceptPage>(
      `/courses/${courseId}/concepts?limit=50&offset=${offset}`,
    ),
  concept: (courseId: number, conceptId: number) =>
    request<Concept>(`/courses/${courseId}/concepts/${conceptId}`),
  createConcept: (
    courseId: number,
    value: { title: string; summary: string; source_passage_id: number },
  ) =>
    request<Concept>(`/courses/${courseId}/concepts`, {
      method: "POST",
      body: JSON.stringify(value),
    }),
  updateConcept: (
    courseId: number,
    conceptId: number,
    value: {
      title?: string;
      summary?: string;
      source_passage_id?: number;
      group_id?: number | null;
      map_order?: number | null;
      what_text?: string | null;
      why_text?: string | null;
      example_text?: string | null;
      english_text?: string | null;
      traps_text?: string | null;
      why_matters?: string | null;
      explanation_parts?: ExplanationPart[] | null;
    },
  ) =>
    request<Concept>(`/courses/${courseId}/concepts/${conceptId}`, {
      method: "PATCH",
      body: JSON.stringify(value),
    }),
  attempts: (courseId: number, conceptId: number) =>
    request<AttemptPage>(
      `/courses/${courseId}/attempts?concept_id=${conceptId}`,
    ),
  createAttempt: (
    courseId: number,
    value: {
      concept_id: number;
      answer_text: string;
      self_rating: Attempt["self_rating"];
    },
  ) =>
    request<Attempt>(`/courses/${courseId}/attempts`, {
      method: "POST",
      body: JSON.stringify(value),
    }),
};
