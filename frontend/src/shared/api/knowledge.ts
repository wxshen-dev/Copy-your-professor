import { request } from "./client";
import type { ConceptGroup, GraphRelation, GraphRoute, Graph } from "./types";

export const knowledgeApi = {
  graph: (courseId: number, weeks = false) => request<Graph>(`/courses/${courseId}/graph${weeks ? "?weeks=true" : ""}`),
  createGroup: (
    courseId: number,
    value: { position: number; title: string; subtitle?: string },
  ) =>
    request<ConceptGroup>(`/courses/${courseId}/groups`, {
      method: "POST",
      body: JSON.stringify(value),
    }),
  updateGroup: (
    courseId: number,
    groupId: number,
    value: { position?: number; title?: string; subtitle?: string | null },
  ) =>
    request<ConceptGroup>(`/courses/${courseId}/groups/${groupId}`, {
      method: "PATCH",
      body: JSON.stringify(value),
    }),
  createRelation: (
    courseId: number,
    value: {
      source_id: number;
      target_id: number;
      relation_type: string;
      label: string;
    },
  ) =>
    request<GraphRelation>(`/courses/${courseId}/relations`, {
      method: "POST",
      body: JSON.stringify(value),
    }),
  updateRelation: (
    courseId: number,
    relationId: number,
    value: { relation_type?: string; label?: string },
  ) =>
    request<GraphRelation>(`/courses/${courseId}/relations/${relationId}`, {
      method: "PATCH",
      body: JSON.stringify(value),
    }),
  deleteRelation: (courseId: number, relationId: number) =>
    request<void>(`/courses/${courseId}/relations/${relationId}`, {
      method: "DELETE",
    }),
  createRoute: (
    courseId: number,
    value: {
      position: number;
      title: string;
      question?: string;
      steps: { concept_id: number; guidance: string }[];
    },
  ) =>
    request<GraphRoute>(`/courses/${courseId}/routes`, {
      method: "POST",
      body: JSON.stringify(value),
    }),
  updateRoute: (
    courseId: number,
    routeId: number,
    value: {
      position?: number;
      title?: string;
      question?: string | null;
      steps?: { concept_id: number; guidance: string }[];
    },
  ) =>
    request<GraphRoute>(`/courses/${courseId}/routes/${routeId}`, {
      method: "PATCH",
      body: JSON.stringify(value),
    }),
  deleteRoute: (courseId: number, routeId: number) =>
    request<void>(`/courses/${courseId}/routes/${routeId}`, {
      method: "DELETE",
    }),
};
