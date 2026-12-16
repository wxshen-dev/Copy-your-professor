import type { PurposeFamily } from "./categories";

export type LibraryDetailKey = number | `auto:${string}`;

export type LibraryQuery = {
  include_page_assets: boolean;
  week_offset: number;
  focus_id?: number;
  detail: LibraryDetailKey;
  canvas_type: string;
  format: string;
  submission:
    "all" | "activities" | "online" | "submitted" | "unsubmitted" | "missing";
  view: "week" | "category" | "module" | "all" | "work";
  method:
    | "basic_lti_launch"
    | "all"
    | "online_upload"
    | "online_text_entry"
    | "online_url"
    | "media_recording"
    | "discussion_topic"
    | "online_quiz"
    | "external_tool"
    | "on_paper"
    | "student_annotation";
  deadline: "all" | "past" | "week" | "upcoming" | "undated";
  group: string;
  sort: "course" | "title" | "recent" | "due";
  search: string;
  offset: number;
  group_offset: number;
};
export type LibrarySource = {
  source_key: string | null;
  resource_type: string | null;
  file_format: string | null;
  purpose_id: number | null;
  purpose: string | null;
  purpose_origin: string | null;
  purpose_locked: boolean;
  family_only: PurposeFamily | null;
  family: PurposeFamily | null;
  family_label: string | null;
  pending_review: boolean;
  material_id: number | null;
  resource_id: number | null;
  item_id: number | null;
  origin: "canvas" | "manual" | "classroom";
  title: string;
  category: string;
  source_kind: string | null;
  status:
    "saved" | "ready" | "needs_access" | "discovered" | "failed" | "needs_ocr";
  modules: string[];
  byte_size: number | null;
  locked: boolean;
  file_count: number;
  activity_kind:
    | "reading"
    | "preparation"
    | "class"
    | "appointment"
    | "activity"
    | "quiz"
    | "discussion"
    | "assignment"
    | null;
  submission_rule: "required" | "optional" | "no_upload" | "review" | null;
  grading_type: string | null;
  grading_note: "not_scored" | "excluded" | null;
  grade_recorded: boolean | null;
  instruction_excerpt: string | null;
  points_possible: number | null;
  related_url: string | null;
  related_locked: boolean;
  submission_types: string[] | null;
  submission_state:
    | "no_online"
    | "optional"
    | "submitted"
    | "graded"
    | "graded_only"
    | "excused"
    | "unsubmitted"
    | "missing"
    | "check"
    | null;
  submitted_at: string | null;
  checked_at: string | null;
  submission_late: boolean | null;
  submission_locked: boolean | null;
  due_at: string | null;
  html_url: string | null;
  error: string | null;
};
export type LibraryPage = {
  week_start: string | null;
  page_asset_count: number;
  review_count: number;
  activities: NonNullable<LibrarySource["activity_kind"]>[];
  category_count: number;
  formats: string[];
  canvas_types: string[];
  focused: LibrarySource | null;
  total: number;
  ready: number;
  saved: number;
  methods: string[];
  work_count: number;
  work_checked_at: string | null;
  discovered: number;
  attention: number;
  matched: number;
  module_count: number;
  group_count: number;
  groups: {
    key: string;
    title: string;
    count: number;
    attention: number;
    children: { id: LibraryDetailKey; title: string; count: number }[];
  }[];
  active: string;
  detail: LibraryDetailKey;
  items: LibrarySource[];
  offset: number;
  limit: number;
};
