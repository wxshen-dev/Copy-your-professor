import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router";
import type {
  ExamTopic,
  ExamTopicInput,
  ExamTopicRevision,
} from "../../shared/api";

export function ExamTopicEditor({
  topic,
  courseId,
  revisions,
  busy,
  onSave,
}: {
  topic: ExamTopic;
  courseId: number;
  revisions: ExamTopicRevision[];
  busy: boolean;
  onSave: (value: ExamTopicInput) => Promise<void>;
}) {
  const [scope, setScope] = useState<ExamTopic["scope"]>(topic.scope);
  const [importance, setImportance] = useState<ExamTopic["importance"]>(
    topic.importance,
  );
  const [reason, setReason] = useState(topic.rationale ?? "");
  const [sourceId, setSourceId] = useState(
    topic.source_passage_id ? String(topic.source_passage_id) : "",
  );
  useEffect(() => {
    setScope(topic.scope);
    setImportance(topic.importance);
    setReason(topic.rationale ?? "");
    setSourceId(topic.source_passage_id ? String(topic.source_passage_id) : "");
  }, [topic]);
  function submit(event: FormEvent) {
    event.preventDefault();
    void onSave({
      scope,
      importance,
      reason: reason.trim(),
      source_passage_id: sourceId ? Number(sourceId) : null,
    });
  }
  return (
    <section
      className="exam-topic-editor"
      aria-label={`Exam decision for ${topic.title}`}
    >
      <h3>{topic.title}</h3>
      <p>
        <b>Course source:</b> {topic.source_title} ·{" "}
        {topic.locator_kind === "pdf_page" ? "page" : "paragraph"}{" "}
        {topic.locator_index}
      </p>
      <div className="exam-actions">
        <a
          href={`/api/courses/${courseId}/materials/${topic.material_id}/original`}
          target="_blank"
          rel="noreferrer"
        >
          Open source ↗
        </a>
        <Link to={`/study?concept=${topic.concept_id}`}>Study concept →</Link>
      </div>
      <p className="source-note">
        {topic.evidence_level} is an evidence label, not an exam probability.
        Mastery is unassessed until practice provides evidence.
      </p>
      <form onSubmit={submit}>
        <div className="exam-editor-fields">
          <label>
            Exam scope
            <select
              value={scope}
              onChange={(event) =>
                setScope(event.target.value as ExamTopic["scope"])
              }
            >
              <option value="unknown">Unknown</option>
              <option value="in">In scope</option>
              <option value="out">Explicitly out</option>
            </select>
          </label>
          <label>
            Importance
            <select
              value={importance}
              onChange={(event) =>
                setImportance(event.target.value as ExamTopic["importance"])
              }
            >
              <option value="unknown">Unknown</option>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
            </select>
          </label>
        </div>
        <label>
          Reason for this decision
          <textarea
            required
            rows={2}
            maxLength={4000}
            value={reason}
            onChange={(event) => setReason(event.target.value)}
            placeholder="State the instruction or your own reason; do not invent a quote"
          />
        </label>
        <label>
          Supporting passage
          <select
            value={sourceId}
            onChange={(event) => setSourceId(event.target.value)}
          >
            <option value="">No passage attached</option>
            <option value={topic.concept_source_passage_id}>
              {topic.provenance === "reference_fixture"
                ? "Unverified reference · "
                : ""}
              {topic.source_title} · {topic.locator_kind} {topic.locator_index}
            </option>
          </select>
        </label>
        <button className="primary" disabled={busy || !reason.trim()}>
          {busy ? "Saving…" : "Save scope and importance"}
        </button>
      </form>
      {revisions.length > 0 && (
        <details>
          <summary>Decision history ({revisions.length})</summary>
          <ol>
            {revisions.map((revision) => (
              <li key={revision.id}>
                {new Date(revision.created_at).toLocaleString()}:{" "}
                {revision.old_scope} → {revision.new_scope};{" "}
                {revision.old_importance} → {revision.new_importance}.{" "}
                {revision.reason}
              </li>
            ))}
          </ol>
        </details>
      )}
    </section>
  );
}
