import { request } from "./client";
import type { StudyContext, StudyOption } from "./types";

export const studyApi = {
  studyOptions: (courseId: number) =>
    request<StudyOption[]>(`/courses/${courseId}/study-options`),
  studyContext: (courseId: number, conceptId: number) =>
    request<StudyContext>(`/courses/${courseId}/concepts/${conceptId}/study`),
};
