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
  run_id: number;
  status: string;
  resource_count: number;
  ready_count: number;
  attention_count: number;
  errors: string[];
  scope: string;
};

export type CanvasResource = {
  id: number;
  resource_type: string;
  title: string;
  status: string;
  html_url: string | null;
  error: string | null;
  material_id: number | null;
  modules: string[];
};

export type CanvasResourcePage = {
  items: CanvasResource[];
  total: number;
  limit: number;
  offset: number;
};

export type CanvasSummary = {
  linked: boolean;
  external_course_id: number | null;
  last_sync: {
    status: string;
    created_at: string;
    resource_count: number;
    attention_count: number;
  } | null;
};

export type CanvasModule = { id: number; title: string; position: number };

export type CanvasModuleItem = {
  id: number;
  title: string;
  item_type: string;
  position: number;
  html_url: string | null;
  locked: boolean;
  status: string;
  material_id: number | null;
};
