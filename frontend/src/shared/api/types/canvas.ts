export type CanvasStatus = {
  configured: boolean;
  base_url: string | null;
  real_connection_verified: boolean;
};

export type CanvasCourse = {
  id: number;
  name: string;
  course_code: string | null;
};

export type CanvasPreview = {
  external_course_id: number;
  modules: {
    id: number;
    name: string;
    position: number;
    items: { id: number; title: string; type: string; html_url?: string }[];
  }[];
};

export type CanvasSync = {
  sync_failed: boolean;
  run_id: number;
  status: string;
  resource_count: number;
  ready_count: number;
  attention_count: number;
  errors: string[];
  scope: string;
};

export type CanvasSummary = {
  linked: boolean;
  external_course_id: number | null;
  last_sync: {
    error: string | null;
    sync_failed: boolean;
    status: string;
    created_at: string;
    resource_count: number;
    attention_count: number;
  } | null;
};
