import { request } from "./client";
import type {
  DisplayLanguage,
  Course,
  CoursePage,
  ProviderResult,
  InferenceStatus,
  TodayTasks,
} from "./types";

export const workspaceApi = {
  settings: () => request<{ display_language: DisplayLanguage }>("/settings"),
  setLanguage: (display_language: DisplayLanguage) =>
    request<{ display_language: DisplayLanguage }>("/settings", {
      method: "PATCH",
      body: JSON.stringify({ display_language }),
    }),
  courses: (offset = 0) =>
    request<CoursePage>(`/courses?limit=100&offset=${offset}`),
  course: (id: number) => request<Course>(`/courses/${id}`),
  createCourse: (value: Omit<Course, "id" | "created_at">) =>
    request<Course>("/courses", {
      method: "POST",
      body: JSON.stringify(value),
    }),
  checkProvider: (provider: string) =>
    request<ProviderResult>("/settings/providers/test", {
      method: "POST",
      body: JSON.stringify({ provider }),
    }),
  inferenceStatus: () => request<InferenceStatus>("/settings/inference"),
  today: (courseId?: number) =>
    request<TodayTasks>(`/today${courseId ? `?course_id=${courseId}` : ""}`),
};
