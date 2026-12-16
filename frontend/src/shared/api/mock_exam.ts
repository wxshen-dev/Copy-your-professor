import { request } from "./client";
import type { MockExam, MockExamPage } from "./types/mock_exam";

export const mockExamApi = {
  mockExams: (assessmentId: number) =>
    request<MockExamPage>(`/assessments/${assessmentId}/mock-exams`),
  startMockExam: (assessmentId: number, questionCount: number) =>
    request<MockExam>(`/assessments/${assessmentId}/mock-exams`, {
      method: "POST",
      body: JSON.stringify({ question_count: questionCount }),
    }),
  mockExam: (runId: number) => request<MockExam>(`/mock-exams/${runId}`),
  saveMockAnswer: (runId: number, questionId: number, answerText: string) =>
    request<MockExam>(`/mock-exams/${runId}/answers/${questionId}`, {
      method: "PUT",
      body: JSON.stringify({ answer_text: answerText }),
    }),
  submitMockExam: (runId: number) =>
    request<MockExam>(`/mock-exams/${runId}/submit`, { method: "POST" }),
};
