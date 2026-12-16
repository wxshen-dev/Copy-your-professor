import { request } from "./client";
import type {
  ManualQuestionInput,
  PracticePage,
  PracticeQuestion,
  PracticeResult,
  PracticeResultSummary,
  PracticeRoute,
} from "./types";

export const practiceApi = {
  practiceRoutes: (courseId: number) =>
    request<PracticeRoute[]>(`/courses/${courseId}/practice-routes`),
  questions: (courseId: number) =>
    request<PracticePage<PracticeQuestion>>(`/courses/${courseId}/questions`),
  publishQuestion: (courseId: number, routeId: number) =>
    request<PracticeQuestion>(`/courses/${courseId}/questions/generate`, {
      method: "POST",
      body: JSON.stringify({ route_id: routeId }),
    }),
  createPracticeQuestion: (courseId: number, value: ManualQuestionInput) =>
    request<PracticeQuestion>(`/courses/${courseId}/questions`, {
      method: "POST",
      body: JSON.stringify(value),
    }),
  practiceResults: (courseId: number, questionId?: number) =>
    request<PracticePage<PracticeResultSummary>>(
      `/courses/${courseId}/practice-attempts${questionId ? `?question_id=${questionId}` : ""}`,
    ),
  practiceResult: (attemptId: number) =>
    request<PracticeResult>(`/practice-attempts/${attemptId}`),
  submitPractice: (
    questionId: number,
    answerText: string,
    selfRating: PracticeResult["self_rating"],
  ) =>
    request<PracticeResult>(`/questions/${questionId}/attempts`, {
      method: "POST",
      body: JSON.stringify({
        answer_text: answerText,
        self_rating: selfRating,
      }),
    }),
  reviewPractice: (
    attemptId: number,
    checkedSteps: number[],
    mistakeNote: string,
  ) =>
    request<PracticeResult>(`/practice-attempts/${attemptId}/review`, {
      method: "PATCH",
      body: JSON.stringify({
        checked_steps: checkedSteps,
        mistake_note: mistakeNote,
      }),
    }),
};
