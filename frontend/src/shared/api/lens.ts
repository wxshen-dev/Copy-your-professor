import { request } from "./client";
import type {
  EvidenceRecord,
  ProfessorSignal,
  LensPage,
  EvidencePage,
} from "./types";

export const lensApi = {
  lens: (courseId: number, level = "", offset = 0) =>
    request<LensPage>(
      `/courses/${courseId}/lens?limit=100&offset=${offset}${level ? `&level=${level}` : ""}`,
    ),
  createEvidence: (
    courseId: number,
    value: {
      passage_id: number;
      claim_text: string;
      claim_kind: EvidenceRecord["claim_kind"];
      speaker?: string;
      source_note?: string;
    },
  ) =>
    request<EvidenceRecord>(`/courses/${courseId}/evidence`, {
      method: "POST",
      body: JSON.stringify(value),
    }),
  evidence: (courseId: number, offset = 0) =>
    request<EvidencePage>(
      `/courses/${courseId}/evidence?limit=100&offset=${offset}`,
    ),
  relationEvidence: (courseId: number, relationId: number) =>
    request<{ items: EvidenceRecord[] }>(
      `/courses/${courseId}/relations/${relationId}/evidence`,
    ),
  linkRelationEvidence: (
    courseId: number,
    relationId: number,
    evidenceId: number,
  ) =>
    request<EvidenceRecord>(
      `/courses/${courseId}/relations/${relationId}/evidence`,
      { method: "POST", body: JSON.stringify({ evidence_id: evidenceId }) },
    ),
  unlinkRelationEvidence: (
    courseId: number,
    relationId: number,
    evidenceId: number,
  ) =>
    request<void>(
      `/courses/${courseId}/relations/${relationId}/evidence/${evidenceId}`,
      { method: "DELETE" },
    ),
  updateEvidence: (
    courseId: number,
    evidenceId: number,
    value: {
      claim_text?: string;
      claim_kind?: EvidenceRecord["claim_kind"];
      speaker?: string | null;
      source_note?: string | null;
      verification?: EvidenceRecord["verification"];
    },
  ) =>
    request<EvidenceRecord>(`/courses/${courseId}/evidence/${evidenceId}`, {
      method: "PATCH",
      body: JSON.stringify(value),
    }),
  createSignal: (
    courseId: number,
    value: {
      concept_id: number;
      evidence_id: number;
      signal_type: ProfessorSignal["signal_type"];
      title: string;
      rationale: string;
      evidence_level: ProfessorSignal["evidence_level"];
    },
  ) =>
    request<ProfessorSignal>(`/courses/${courseId}/signals`, {
      method: "POST",
      body: JSON.stringify(value),
    }),
  createSignalWithEvidence: (
    courseId: number,
    value: {
      concept_id: number;
      claim_text: string;
      claim_kind: EvidenceRecord["claim_kind"];
      speaker?: string;
      source_note?: string;
      signal_type: ProfessorSignal["signal_type"];
      title: string;
      rationale: string;
      evidence_level: ProfessorSignal["evidence_level"];
    },
  ) =>
    request<ProfessorSignal>(`/courses/${courseId}/lens/signals`, {
      method: "POST",
      body: JSON.stringify(value),
    }),
  updateSignal: (
    courseId: number,
    signalId: number,
    value: {
      signal_type?: ProfessorSignal["signal_type"];
      title?: string;
      rationale?: string;
      evidence_level?: ProfessorSignal["evidence_level"];
    },
  ) =>
    request<ProfessorSignal>(`/courses/${courseId}/signals/${signalId}`, {
      method: "PATCH",
      body: JSON.stringify(value),
    }),
};
