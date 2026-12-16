import {
  CalendarClock,
  CircleCheck,
  CircleHelp,
  CircleMinus,
  Users,
  CalendarDays,
  BookOpenCheck,
  CircleAlert,
  SearchCheck,
  BookOpen,
  ClipboardList,
  FileText,
  Files,
  FileSpreadsheet,
  MessagesSquare,
  Megaphone,
  NotebookPen,
  Video,
  Presentation,
  Link2,
  Mic,
  ListChecks,
  Folder,
} from "lucide-react";
import type { LibrarySource } from "../../shared/api";

export function childPurposeLabel(parent: string, child: string) {
  return parent === child ? "General " + child.toLowerCase() : child;
}

export const categoryIcons: Record<string, typeof Folder> = {
  syllabus: BookOpen,
  assignments: ClipboardList,
  exams: ListChecks,
  reading: BookOpen,
  class: Users,
  updates: Megaphone,
  info: Files,
  Unsubmitted: CalendarClock,
  Submitted: CircleCheck,
  "Grade recorded": SearchCheck,
  Missing: CircleAlert,
  Optional: CircleMinus,
  Readings: BookOpenCheck,
  "Class activities": Users,
  "Other activities": CalendarDays,
  Preparation: NotebookPen,
  "Check instructions": CircleHelp,
  "All online work": ListChecks,
  "No online submission": BookOpen,
  Excused: CircleMinus,
  Syllabus: BookOpen,
  Assignments: ClipboardList,
  Quizzes: ListChecks,
  Discussions: MessagesSquare,
  Announcements: Megaphone,
  Notes: NotebookPen,
  Pages: Files,
  PDFs: FileText,
  Slides: Presentation,
  Documents: FileText,
  "Text files": FileText,
  Captions: NotebookPen,
  "Other files": Files,
  "Other sources": Files,
  Spreadsheets: FileSpreadsheet,
  Media: Video,
  "Lecture transcripts": Mic,
  "Links & tools": Link2,
};
export const origins = {
  canvas: "Canvas",
  manual: "Added by me",
  classroom: "Classroom",
};
export const statuses = {
  ready: "Readable here",
  saved: "Original saved",
  needs_ocr: "Scan only",
  failed: "Processing failed",
  needs_access: "Restricted",
  discovered: "No local copy",
};
export function sourceKey(item: LibrarySource) {
  return item.item_id
    ? "i" + item.item_id
    : item.material_id
      ? "m" + item.material_id
      : "r" + item.resource_id;
}
export function formatOf(item: LibrarySource) {
  switch (item.source_kind) {
    case "attachment":
      return item.title.split(".").pop()?.toUpperCase() || item.category;
    case "pdf":
      return "PDF";
    case "manual_text":
      return "Pasted text";
    case "uploaded_text":
      return "Text file";
    case "lecture_transcript":
      return "Transcript";
    default:
      return item.category;
  }
}
