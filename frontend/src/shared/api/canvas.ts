import { request } from "./client";
import type {
  CanvasStatus,
  CanvasCourse,
  CanvasPreview,
  CanvasSync,
  CanvasSummary,
  CanvasFile,
} from "./types";

export const canvasApi = {
  inlineImageUrl: (courseId: number, fileId: number) =>
    `/api/canvas/courses/${courseId}/images/${fileId}`,
  saveCanvasPDF: (courseId: number, materialId: number, fileId: number) =>
    request<CanvasFile>(
      `/canvas/courses/${courseId}/materials/${materialId}/pdfs/${fileId}`,
      { method: "POST" },
    ),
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
  refreshSubmissions: (courseId: number) =>
    request<{ checked: number }>(
      "/canvas/courses/" + courseId + "/submissions/refresh",
      { method: "POST" },
    ),
  canvasSync: (courseId: number) =>
    request<CanvasSync>(`/canvas/courses/${courseId}/sync`, { method: "POST" }),
  canvasRetry: (courseId: number, runId: number) =>
    request<CanvasSync>(`/canvas/courses/${courseId}/sync/${runId}/retry`, {
      method: "POST",
    }),
  canvasSummary: (courseId: number) =>
    request<CanvasSummary>(`/canvas/courses/${courseId}/summary`),
};
