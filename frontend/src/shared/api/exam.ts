import { request } from "./client";
import type {
  Exam,
  ExamInput,
  ExamTopic,
  ExamTopicInput,
  ExamTopicRevision,
  Page,
  PlanItem,
  StudyPlan,
} from "./types/exam";

export const examApi = {
  exams: (courseId: number, offset = 0) =>
    request<Page<Exam>>(
      `/courses/${courseId}/assessments?limit=50&offset=${offset}`,
    ),
  createExam: (courseId: number, input: ExamInput) =>
    request<Exam>(`/courses/${courseId}/assessments`, {
      method: "POST",
      body: JSON.stringify(input),
    }),
  updateExam: (courseId: number, examId: number, input: Partial<ExamInput>) =>
    request<Exam>(`/courses/${courseId}/assessments/${examId}`, {
      method: "PATCH",
      body: JSON.stringify(input),
    }),
  examTopics: (examId: number, offset = 0) =>
    request<Page<ExamTopic>>(
      `/assessments/${examId}/topics?limit=100&offset=${offset}`,
    ),
  updateExamTopic: (examId: number, conceptId: number, input: ExamTopicInput) =>
    request<ExamTopic>(`/assessments/${examId}/topics/${conceptId}`, {
      method: "PATCH",
      body: JSON.stringify(input),
    }),
  examTopicRevisions: (examId: number, conceptId: number) =>
    request<ExamTopicRevision[]>(
      `/assessments/${examId}/topics/${conceptId}/revisions`,
    ),
  activePlan: (examId: number) =>
    request<StudyPlan | null>(`/assessments/${examId}/plan`),
  generatePlan: (examId: number, budgetMinutes: number) =>
    request<StudyPlan>(`/assessments/${examId}/plan`, {
      method: "POST",
      body: JSON.stringify({ budget_minutes: budgetMinutes }),
    }),
  updatePlanItem: (itemId: number, status: PlanItem["status"]) =>
    request<PlanItem>(`/plan-items/${itemId}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),
};
