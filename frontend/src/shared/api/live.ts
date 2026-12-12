import { request } from "./client";
import type {
  ProfessorSignal,
  CandidateChange,
  Lecture,
  TranscriptSegment,
  DiscussionQuestion,
} from "./types";

export const liveApi = {
  lectures: (courseId: number) =>
    request<{ items: Lecture[]; total: number }>(
      `/courses/${courseId}/lectures`,
    ),
  startLecture: (
    courseId: number,
    value: {
      mode: Lecture["mode"];
      origin: Lecture["origin"];
      provider: Lecture["provider"];
      permission_confirmed: boolean;
    },
  ) =>
    request<Lecture>(`/courses/${courseId}/lectures`, {
      method: "POST",
      body: JSON.stringify(value),
    }),
  lecture: (lectureId: number) => request<Lecture>(`/lectures/${lectureId}`),
  pauseLecture: (lectureId: number) =>
    request<Lecture>(`/lectures/${lectureId}/pause`, { method: "POST" }),
  resumeLecture: (lectureId: number) =>
    request<Lecture>(`/lectures/${lectureId}/resume`, { method: "POST" }),
  endLecture: (lectureId: number) =>
    request<Lecture>(`/lectures/${lectureId}/end`, { method: "POST" }),
  transcript: (lectureId: number) =>
    request<{ items: TranscriptSegment[]; total: number }>(
      `/lectures/${lectureId}/segments`,
    ),
  reviewTranscriptSegment: (
    lectureId: number,
    segmentId: number,
    value: {
      concept_id: number;
      signal_type: ProfessorSignal["signal_type"];
      title: string;
      rationale: string;
    },
  ) =>
    request<CandidateChange>(
      `/lectures/${lectureId}/segments/${segmentId}/candidate`,
      { method: "POST", body: JSON.stringify(value) },
    ),
  lectureQuestions: (lectureId: number) =>
    request<{ items: DiscussionQuestion[]; total: number }>(
      `/lectures/${lectureId}/questions`,
    ),
  addFixtureSegment: (
    lectureId: number,
    value: { sequence: number; start_ms: number; end_ms: number; text: string },
  ) =>
    request<{
      segment: TranscriptSegment;
      question: DiscussionQuestion | null;
    }>(`/lectures/${lectureId}/segments`, {
      method: "POST",
      body: JSON.stringify(value),
    }),
  pinQuestion: (lectureId: number, questionId: number, pinned: boolean) =>
    request<DiscussionQuestion>(
      `/lectures/${lectureId}/questions/${questionId}`,
      { method: "PATCH", body: JSON.stringify({ pinned }) },
    ),
  answerQuestion: (lectureId: number, questionId: number) =>
    request<DiscussionQuestion>(
      `/lectures/${lectureId}/questions/${questionId}/answer`,
      { method: "POST" },
    ),
};
