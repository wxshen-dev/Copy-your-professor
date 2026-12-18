import { request } from "./client";
import type {
  ProfessorSignal,
  CandidateChange,
  Lecture,
  TranscriptSegment,
  DiscussionQuestion,
} from "./types";

export type ClassSlot = {
  course_id: number;
  number: number;
  start: string;
  end: string | null;
  source_id: number;
  module_id: number | null;
  module_title: string | null;
  canvas_url?: string | null;
  source: "syllabus" | "announcement" | "course_material" | "reviewed";
};
type ClassItem = { id: number; title: string };
export type ClassContext = {
  modules: ClassItem[];
  module_id: number | null;
  sources: ClassItem[];
  background: string;
  more: boolean;
};

export const liveApi = {
  classSchedule: (course: number) =>
    request<{ slots: ClassSlot[] }>("/class-schedule?course_id=" + course),
  classContext: (courseId: number, slot?: ClassSlot) => {
    const params = new URLSearchParams();
    const selected = slot?.module_id;
    if (selected != null) params.set("module_id", String(selected));
    else if (slot) {
      const day = new Date(slot.start);
      day.setHours(0, 0, 0, 0);
      params.set("midnight", day.toISOString());
      params.set("number", String(slot.number));
    }
    return request<ClassContext>(
      "/courses/" + courseId + "/class-context?" + params,
    );
  },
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
      background?: string;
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
  transcript: (lectureId: number, offset = 0) =>
    request<{ items: TranscriptSegment[]; total: number }>(
      `/lectures/${lectureId}/segments?latest=true&offset=${offset}`,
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
      `/lectures/${lectureId}/questions?latest=true`,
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
  selectQuestion: (lectureId: number, segmentId: number) =>
    request<DiscussionQuestion>(
      `/lectures/${lectureId}/segments/${segmentId}/question`,
      { method: "POST" },
    ),
  answerQuestion: (
    lectureId: number,
    questionId: number,
    shareContext: boolean,
  ) =>
    request<DiscussionQuestion>(
      `/lectures/${lectureId}/questions/${questionId}/answer`,
      {
        method: "POST",
        body: JSON.stringify({
          permitted_discussion: true,
          share_context: shareContext,
        }),
      },
    ),
};
