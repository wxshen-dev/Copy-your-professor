import { request } from "./client";
import type {
  Category,
  Catalog,
  CategoryReview,
  Decision,
  RunCategories,
} from "./types";

const root = (course: number) => "/courses/" + course + "/categories";
export const categoryApi = {
  categoryCatalog: (course: number, signal: AbortSignal) =>
    request<Catalog>(root(course), { signal }),
  saveCategory: (
    course: number,
    data: Pick<Category, "name" | "definition" | "family">,
    id?: number,
  ) =>
    request<Category>(root(course) + (id ? "/" + id : ""), {
      method: id ? "PATCH" : "POST",
      body: JSON.stringify(data),
    }),
  assignCategory: (
    course: number,
    source_key: string,
    category_id: number | null,
    family_only: Category["family"],
    locked: boolean,
  ) =>
    request<void>(root(course) + "/assignment", {
      method: "PUT",
      body: JSON.stringify({ source_key, category_id, family_only, locked }),
    }),
  analyzeCategories: (course: number, input: RunCategories) =>
    request<{ checked: number; proposed: number }>(root(course) + "/analyze", {
      method: "POST",
      body: JSON.stringify(input),
    }),
  categoryReview: (
    course: number,
    pending: boolean,
    offset: number,
    limit: number,
    signal: AbortSignal,
  ) =>
    request<CategoryReview>(
      root(course) +
        "/review?" +
        new URLSearchParams({
          pending: String(pending),
          offset: String(offset),
          limit: String(limit),
        }),
      { signal },
    ),
  decideCategories: (course: number, ids: number[], action: Decision) =>
    request<{ changed: number }>(root(course) + "/review", {
      method: "POST",
      body: JSON.stringify({ ids, action }),
    }),
};
