import { useEffect, useState, type FormEvent } from "react";
import type { Exam, ExamInput } from "../../shared/api";

function inputDate(value: string | null): string {
  if (!value) return "";
  const date = new Date(value);
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60_000);
  return local.toISOString().slice(0, 16);
}

export function ExamSettingsPanel({
  exam,
  onSave,
  onCancel,
  busy,
}: {
  exam: Exam | null;
  onSave: (input: ExamInput) => Promise<void>;
  onCancel?: () => void;
  busy: boolean;
}) {
  const [title, setTitle] = useState("");
  const [date, setDate] = useState("");
  const [format, setFormat] = useState("");
  const [aids, setAids] = useState("");
  const [scope, setScope] = useState("");
  const [source, setSource] = useState("");
  useEffect(() => {
    setTitle(exam?.title ?? "");
    setDate(inputDate(exam?.due_at ?? null));
    setFormat(exam?.format_note ?? "");
    setAids(exam?.allowed_aids ?? "");
    setScope(exam?.scope_note ?? "");
    setSource(exam?.rules_source ?? "");
  }, [
    exam?.id,
    exam?.title,
    exam?.due_at,
    exam?.format_note,
    exam?.allowed_aids,
    exam?.scope_note,
    exam?.rules_source,
  ]);
  function submit(event: FormEvent) {
    event.preventDefault();
    void onSave({
      title: title.trim(),
      due_at: date ? new Date(date).toISOString() : null,
      format_note: format.trim() || null,
      allowed_aids: aids.trim() || null,
      scope_note: scope.trim() || null,
      rules_source: source.trim() || null,
    });
  }
  return (
    <section className="panel exam-settings">
      <h3>{exam ? "Exam settings" : "Add an assessment"}</h3>
      <form onSubmit={submit}>
        <label>
          Title
          <input
            required
            disabled={exam?.origin === "canvas_quiz"}
            maxLength={240}
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            placeholder="e.g. Final exam"
          />
        </label>
        <label>
          Date and time
          <input
            type="datetime-local"
            disabled={exam?.origin === "canvas_quiz"}
            value={date}
            onChange={(event) => setDate(event.target.value)}
          />
        </label>
        <label>
          Format
          <input
            value={format}
            onChange={(event) => setFormat(event.target.value)}
            placeholder="Unknown until confirmed"
          />
        </label>
        <label>
          Permitted aids
          <input
            value={aids}
            onChange={(event) => setAids(event.target.value)}
            placeholder="Unknown until confirmed"
          />
        </label>
        <label>
          Scope note
          <textarea
            rows={2}
            value={scope}
            onChange={(event) => setScope(event.target.value)}
            placeholder="Write only what the course instructions actually say"
          />
        </label>
        <label>
          Rules source
          <textarea
            rows={2}
            value={source}
            onChange={(event) => setSource(event.target.value)}
            placeholder="Where did you verify these rules?"
          />
        </label>
        <div className="exam-actions">
          {onCancel && (
            <button type="button" onClick={onCancel}>
              Cancel
            </button>
          )}
          <button className="primary" disabled={busy || !title.trim()}>
            {busy ? "Saving…" : exam ? "Save settings" : "Create assessment"}
          </button>
        </div>
      </form>
      {exam?.origin === "canvas_quiz" && (
        <p className="source-note">
          Canvas quiz title and date are read only. Your rule notes stay local.
          {exam.html_url && (
            <>
              {" "}
              <a href={exam.html_url} target="_blank" rel="noreferrer">
                Open Canvas quiz ↗
              </a>
            </>
          )}
        </p>
      )}
      <p className="source-note">
        Blank fields remain unknown. Your notes are not treated as verified
        professor statements.
      </p>
    </section>
  );
}
