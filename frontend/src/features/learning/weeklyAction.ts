import {
  BookOpen,
  CalendarClock,
  ClipboardCheck,
  FileText,
  GraduationCap,
  ListChecks,
  MessageSquare,
  Send,
  Users,
} from "lucide-react";
import type { LibrarySource } from "../../shared/api";

const actions = {
  read: { icon: BookOpen, label: "Read" },
  submit: { icon: Send, label: "Submit" },
  post: { icon: MessageSquare, label: "Post on Canvas" },
  discussion: { icon: MessageSquare, label: "Discussion" },
  exam: { icon: GraduationCap, label: "Exam" },
  quiz: { icon: ListChecks, label: "Quiz" },
  class: { icon: Users, label: "In class" },
  prepare: { icon: ClipboardCheck, label: "Prepare" },
  meeting: { icon: CalendarClock, label: "Arrange meeting" },
  review: { icon: FileText, label: "Check instructions" },
  resource: { icon: FileText, label: "Related material" },
};

// Describe the activity independently of Canvas's receipt or grading status.
export function weeklyAction(item: LibrarySource) {
  const state = item.submission_state;
  const kind = item.activity_kind;
  const methods = item.submission_types ?? [];
  const pending = state === "unsubmitted" || state === "missing";
  if (state === "excused") return { icon: ClipboardCheck, label: "Activity" };
  if (item.submission_rule === "review" || state === "check")
    return actions.review;
  if (kind === "appointment") return actions.meeting;
  if (kind === "class") return actions.class;
  if (kind === "reading") return actions.read;
  if (kind === "preparation") return actions.prepare;
  if (kind === "quiz" || item.resource_type === "quizzes") return actions.quiz;
  if (kind === "discussion" || methods.includes("discussion_topic")) {
    if (
      state === "no_online" ||
      !methods.includes("discussion_topic") ||
      item.submission_rule === "no_upload"
    )
      return actions.discussion;
    return pending && !item.submission_locked && !item.related_locked
      ? actions.post
      : { icon: MessageSquare, label: "Canvas post" };
  }
  if (item.family === "exams" && item.due_at && !pending) return actions.exam;
  if (state && state !== "no_online" && item.submission_rule !== "no_upload") {
    if (state === "graded_only") return actions.review;
    if (pending && !item.submission_locked)
      return item.family === "exams"
        ? { icon: GraduationCap, label: "Submit exam" }
        : actions.submit;
    return { icon: Send, label: "Submission" };
  }
  if (item.resource_type === "Discussion") return actions.discussion;
  return item.due_at ? actions.review : actions.resource;
}

export function weeklyTiming(
  item: LibrarySource,
  locale = "en-US",
  local: (key: string) => string = (key) => key,
) {
  if (!item.due_at)
    return local(item.modules.length ? "Same module" : "Linked file");
  const due = new Date(item.due_at).toLocaleString(locale, {
    weekday: "short",
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
  return local("Due") + " " + due;
}
