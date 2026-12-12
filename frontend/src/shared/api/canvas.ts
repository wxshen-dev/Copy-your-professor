import { request } from "./client";
import type {
  CanvasStatus,
  CanvasCourse,
  CanvasPreview,
  CanvasSync,
  CanvasResourcePage,
  CanvasSummary,
  CanvasModule,
  CanvasModuleItem,
} from "./types";

export const canvasApi = {
  canvasStatus: () => request<CanvasStatus>("/canvas/status"),
  canvasTest: () =>
    request<{
      connected: boolean;
      accessible_course_count: number;
      scope: string;
      items: CanvasCourse[];
    }>("/canvas/test", { method: "POST" }),
  canvasCourses: () => request<{ items: CanvasCourse[] }>("/canvas/courses"),
  canvasPreview: (externalId: number) =>
    request<CanvasPreview>(`/canvas/courses/${externalId}/preview`),
  canvasImport: (externalId: number) =>
    request<{ course_id: number; created: boolean }>(
      `/canvas/courses/${externalId}/import`,
      { method: "POST" },
    ),
  canvasSync: (courseId: number) =>
    request<CanvasSync>(`/canvas/courses/${courseId}/sync`, { method: "POST" }),
  canvasRetry: (courseId: number, runId: number) =>
    request<CanvasSync>(`/canvas/courses/${courseId}/sync/${runId}/retry`, {
      method: "POST",
    }),
  canvasResources: (courseId: number, offset = 0, limit = 50) =>
    request<CanvasResourcePage>(
      `/canvas/courses/${courseId}/resources?limit=${limit}&offset=${offset}`,
    ),
  canvasSummary: (courseId: number) =>
    request<CanvasSummary>(`/canvas/courses/${courseId}/summary`),
  canvasModules: (courseId: number, offset = 0) =>
    request<{ items: CanvasModule[]; total: number }>(
      `/canvas/courses/${courseId}/modules?limit=50&offset=${offset}`,
    ),
  canvasModuleItems: (courseId: number, moduleId: number, offset = 0) =>
    request<{ items: CanvasModuleItem[]; total: number }>(
      `/canvas/courses/${courseId}/modules/${moduleId}/items?limit=100&offset=${offset}`,
    ),
};
