export type PurposeFamily =
  | "syllabus"
  | "assignments"
  | "exams"
  | "reading"
  | "class"
  | "updates"
  | "info";
export type Category = {
  id: number;
  family: PurposeFamily | null;
  name: string;
  definition: string;
  origin: "user" | "imported" | "ai";
};
export type ProviderCLI = "codex_cli" | "claude_cli";
export type Catalog = {
  families: Record<PurposeFamily, string>;
  categories: Category[];
  modules: { id: number; title: string }[];
  pending: number;
  eligible: number;
  unlocked: number;
  providers: ProviderCLI[];
};
export type ReviewItem = {
  id: number;
  source_key: string;
  title: string;
  before: string | null;
  before_family: PurposeFamily | null;
  after: string | null;
  after_family: PurposeFamily | null;
  definition: string | null;
  reason: string;
  provider: string;
  model: string | null;
  prompt_version: string | null;
  created_at: string;
  state:
    | "accepted"
    | "dismissed"
    | "superseded"
    | "pending"
    | "undone"
    | "unchanged";
  batch: string | null;
  can_undo: boolean;
};
export type CategoryReview = { items: ReviewItem[]; total: number };
export type RunCategories = {
  provider: ProviderCLI;
  model: string;
  mode: "changes" | "all";
  consent: true;
};
export type Decision = "accept" | "dismiss" | "undo";
