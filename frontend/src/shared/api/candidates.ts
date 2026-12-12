import { request } from "./client";
import type { CandidateChange, CandidatePage } from "./types";

export const candidatesApi = {
  candidates: (courseId: number, status = "pending", offset = 0) =>
    request<CandidatePage>(
      `/courses/${courseId}/candidates?status=${status}&limit=50&offset=${offset}`,
    ),
  suggestConcepts: (
    courseId: number,
    materialId: number,
    passageId: number,
    provider: "codex_cli" | "claude_cli",
  ) =>
    request<{
      items: CandidateChange[];
      provider: string;
      source_passage_id: number;
      review_required: boolean;
    }>(
      `/courses/${courseId}/materials/${materialId}/passages/${passageId}/suggest-concepts`,
      { method: "POST", body: JSON.stringify({ provider }) },
    ),
  createCandidate: (
    courseId: number,
    value: {
      passage_id: number;
      kind: CandidateChange["kind"];
      proposal: Record<string, string | number | null>;
    },
  ) =>
    request<CandidateChange>(`/courses/${courseId}/candidates`, {
      method: "POST",
      body: JSON.stringify(value),
    }),
  updateCandidate: (
    courseId: number,
    candidateId: number,
    proposal: Record<string, string | number | null>,
  ) =>
    request<CandidateChange>(`/courses/${courseId}/candidates/${candidateId}`, {
      method: "PATCH",
      body: JSON.stringify({ proposal }),
    }),
  acceptCandidate: (courseId: number, candidateId: number) =>
    request<CandidateChange>(
      `/courses/${courseId}/candidates/${candidateId}/accept`,
      { method: "POST" },
    ),
  rejectCandidate: (courseId: number, candidateId: number) =>
    request<CandidateChange>(
      `/courses/${courseId}/candidates/${candidateId}/reject`,
      { method: "POST" },
    ),
};
