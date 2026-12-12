import { request } from "./client";
import type {
  Course,
  CoursePage,
  Preferences,
  ProviderResult,
  InferenceStatus,
  TodayTasks,
} from "./types";

export const workspaceApi = {
  courses: (offset = 0) =>
    request<CoursePage>(`/courses?limit=100&offset=${offset}`),
  course: (id: number) => request<Course>(`/courses/${id}`),
  createCourse: (value: Omit<Course, "id" | "created_at">) =>
    request<Course>("/courses", {
      method: "POST",
      body: JSON.stringify(value),
    }),
  settings: () => request<Preferences>("/settings"),
  saveSettings: (value: Preferences) =>
    request<Preferences>("/settings", {
      method: "PUT",
      body: JSON.stringify(value),
    }),
  checkProvider: (provider: string) =>
    request<ProviderResult>("/settings/providers/test", {
      method: "POST",
      body: JSON.stringify({ provider }),
    }),
  inferenceStatus: () => request<InferenceStatus>("/settings/inference"),
  today: () => request<TodayTasks>("/today"),
};
