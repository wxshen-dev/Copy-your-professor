import { request } from "./client";

export type ReferenceItem = {
  material_id: number;
  title: string;
  kind: string;
  page: number | null;
  passage_id: number | null;
  attached: boolean;
  reason: string;
  requirement: string | null;
  evidence: string | null;
  related_pages: number[];
  local_match: boolean;
};
export type ReferencePack = {
  items: ReferenceItem[];
  links: string[];
  unmatched_titles: string[];
  limited: boolean;
  outdated: boolean;
};
const path = (course: number, material: number) =>
  `/courses/${course}/materials/${material}`;
const consent = { method: "POST", body: JSON.stringify({ consent: true }) };
export const referenceApi = {
  saved: (course: number, id: number, signal: AbortSignal) =>
    request<{
      pack: ReferencePack | null;
      enabled: boolean;
      restricted: boolean;
      policy_excerpt: string | null;
    }>(path(course, id) + "/references", { signal }),
  find: (course: number, id: number) =>
    request<ReferencePack>(path(course, id) + "/references", consent),
  slides: (course: number, id: number) =>
    request<void>(path(course, id) + "/open-slides", consent),
  original: (course: number, id: number, page?: number) =>
    "/api" + path(course, id) + "/original" + (page ? "#page=" + page : ""),
  async download(course: number, id: number, title: string) {
    const res = await fetch("/api" + path(course, id) + "/references/archive");
    if (!res.ok)
      throw new Error(
        (await res.json().catch(() => null))?.detail ||
          "Could not prepare the ZIP.",
      );
    const link = document.createElement("a");
    link.href = URL.createObjectURL(await res.blob());
    const name = title
      .replace(/[<>:"/\\|?*]/g, " ")
      .replace(/\s+/g, " ")
      .slice(0, 88)
      .trim();
    link.download = (name || "Assignment") + " - " + id + ".zip";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  },
};
