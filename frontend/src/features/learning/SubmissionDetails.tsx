import { useId } from "react";
import { Info, X } from "lucide-react";
import type { LibrarySource } from "../../shared/api";

export const methods: Record<string, string> = {
  online_upload: "Upload",
  online_text_entry: "Text entry",
  online_url: "Website URL",
  media_recording: "Media",
  student_annotation: "Annotation",
  discussion_topic: "Discussion",
  online_quiz: "Quiz",
  external_tool: "External tool",
  on_paper: "On paper",
  basic_lti_launch: "LTI launch",
};
const labels = {
  submitted: "Submitted",
  graded: "Graded",
  no_online: "",
  optional: "Optional",
  graded_only: "Grade recorded",
  check: "Check instructions",
  missing: "Missing",
  unsubmitted: "Unsubmitted",
  excused: "Excused",
};

export const activities = {
  reading: "Reading",
  class: "In class",
  preparation: "Preparation",
  appointment: "Appointment",
  activity: "Course activity",
  discussion: "Discussion",
  quiz: "Quiz",
  assignment: "Assignment",
};

function activityName(item: LibrarySource) {
  return item.activity_kind ? activities[item.activity_kind] : item.category;
}

function methodLabel(item: LibrarySource) {
  if (
    item.submission_state === "no_online" ||
    item.submission_state === "excused" ||
    item.submission_state === "graded_only" ||
    item.submission_rule === "review"
  )
    return "";
  return [
    ...new Set(item.submission_types?.map((m) => methods[m]).filter(Boolean)),
  ].join(" or ");
}

function hasGrade(item: LibrarySource) {
  return (
    item.grade_recorded &&
    item.grading_type !== "not_graded" &&
    item.grading_note !== "not_scored" &&
    !item.submission_types?.includes("not_graded")
  );
}

function stateLabel(item: LibrarySource) {
  const state = item.submission_state;
  if (!state) return "";
  if (state === "no_online") return hasGrade(item) ? "Grade recorded" : "";
  if (state === "graded" && !hasGrade(item)) return "Submitted";
  if (state === "graded_only" && !hasGrade(item)) return "Check instructions";
  return labels[state];
}

function date(value: string, full = false, compact = false) {
  return new Date(value).toLocaleString("en-US", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
    ...(compact ? { hourCycle: "h23" as const } : {}),
    ...(full || new Date(value).getFullYear() !== new Date().getFullYear()
      ? { year: "numeric" }
      : {}),
    ...(full ? { timeZoneName: "short" } : {}),
  });
}

function dateLabel(item: LibrarySource) {
  if (item.submission_state !== "no_online") return "Due";
  if (item.activity_kind === "reading") return "Read by";
  if (item.activity_kind === "preparation") return "Prepare by";
  return "Canvas due";
}

export function activitySummary(
  item: LibrarySource,
  group?: string,
  purpose?: string | null,
) {
  const plain = item.submission_state === "no_online";
  const when = item.due_at ? dateLabel(item) + " " + date(item.due_at) : "";
  if (purpose) return [when, purpose].filter(Boolean).join(" · ");
  if (
    when &&
    plain &&
    (item.activity_kind === "reading" || item.activity_kind === "preparation")
  )
    return when;
  const action =
    item.activity_kind === "appointment"
      ? "Arrange meeting"
      : activityName(item);
  if (
    when &&
    ((group === item.category &&
      plain &&
      item.activity_kind !== "appointment") ||
      (item.submission_state === "graded_only" && group === "Grade recorded"))
  )
    return when;
  const parts = plain ? [action, when] : [when, methodLabel(item) || action];
  return parts.filter(Boolean).join(" \u00b7 ");
}

export function SubmissionBadge({
  source,
  group,
}: {
  source: LibrarySource;
  group?: string;
}) {
  const label = stateLabel(source);
  return label && label !== group ? (
    <span className={"submission-badge " + source.submission_state}>
      {label}
    </span>
  ) : null;
}

function Stamp({ label, value }: { label: string; value: string }) {
  const full = label + " " + date(value, true);
  return (
    <time dateTime={value} title={full} aria-label={full}>
      <span className="stamp-full">
        {label} {date(value)}
      </span>
      <span className="stamp-short">
        {label === "Submitted" ? "Sent" : label} {date(value, false, true)}
      </span>
    </time>
  );
}

function InstructionSource({ quote }: { quote: string }) {
  const id = useId();
  return (
    <>
      <button
        className="instruction-source"
        aria-label="Show course instructions"
        popoverTarget={id}
        title="View course instructions"
      >
        <Info size={14} />
      </button>
      <div popover="auto" className="name-popover instruction-quote" id={id}>
        <button
          popoverTarget={id}
          popoverTargetAction="hide"
          aria-label="Close course instructions"
        >
          <X size={16} />
        </button>
        <strong>Canvas instructions</strong>
        <blockquote>{quote}</blockquote>
      </div>
    </>
  );
}

function gradingContext(source: LibrarySource) {
  if (source.grading_note === "not_scored") return "Not for points";
  if (source.grading_note === "excluded") return "Excluded from final grade";
  if (
    source.grading_type === "not_graded" ||
    source.submission_types?.includes("not_graded")
  )
    return "";
  const points = source.points_possible;
  if (source.submission_state === "no_online")
    return points != null && points > 0 ? points + " pts possible" : "";
  return !hasGrade(source) && source.grading_type === "pass_fail"
    ? "Pass / fail"
    : "";
}

export function SubmissionDetails({ source }: { source: LibrarySource }) {
  const state = source.submission_state;
  if (!state || !source.checked_at) return null;
  const method = methodLabel(source);
  const plain = state === "no_online";
  const note = gradingContext(source);
  const submitted = source.submitted_at && stateLabel(source) === "Submitted";
  const activity =
    (plain &&
      (!source.due_at ||
        !["reading", "preparation"].includes(source.activity_kind ?? ""))) ||
    state === "graded_only";
  return (
    <section className="submission-detail" aria-label="Canvas activity">
      {activity && (
        <strong>
          {source.activity_kind === "appointment"
            ? "Arrange a meeting"
            : activityName(source)}
        </strong>
      )}
      {submitted && source.submitted_at ? (
        <span className="submission-badge submitted">
          <Stamp label="Submitted" value={source.submitted_at} />
        </span>
      ) : (
        <SubmissionBadge source={source} />
      )}
      {source.submission_rule === "no_upload" && <span>No upload needed</span>}
      {source.submission_rule === "required" && !method && (
        <span>Submission required</span>
      )}
      {source.submission_rule === "optional" && state !== "optional" && (
        <span>Optional</span>
      )}
      {method && (
        <strong>
          {method}
          {source.submission_rule === "required" && " required"}
        </strong>
      )}
      {source.submission_locked && <span>Locked</span>}
      {source.submission_late && <span>Late</span>}
      {source.due_at && (
        <Stamp label={dateLabel(source)} value={source.due_at} />
      )}
      {source.submitted_at && !submitted && (
        <Stamp label="Submitted" value={source.submitted_at} />
      )}
      {(note || source.instruction_excerpt) && (
        <div className="grading-context">
          {note}
          {source.instruction_excerpt && (
            <InstructionSource quote={source.instruction_excerpt} />
          )}
        </div>
      )}
    </section>
  );
}
