import { useEffect, useState, type FormEvent } from "react";
import {
  api,
  type CandidateChange,
  type Course,
  type Graph,
  type InferenceStatus,
} from "../../shared/api";

type Proposal = Record<string, string | number | null>;
const defaults: Record<CandidateChange["kind"], Proposal> = {
  concept: { title: "", summary: "", group_id: null },
  relation: {
    source_id: 0,
    target_id: 0,
    relation_type: "leads_to",
    label: "",
  },
  signal: {
    concept_id: 0,
    claim_text: "",
    claim_kind: "student_note",
    speaker: null,
    source_note: null,
    signal_type: "lecture_emphasis",
    title: "",
    rationale: "",
    evidence_level: "E0",
  },
};
const value = (proposal: Proposal, key: string) => String(proposal[key] ?? "");

export function CandidateInbox({
  course,
  graph,
  onReviewed,
}: {
  course: Course;
  graph: Graph | null;
  onReviewed: () => void;
}) {
  const [items, setItems] = useState<CandidateChange[]>([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [creating, setCreating] = useState(false);
  const [sourceConceptId, setSourceConceptId] = useState("");
  const [kind, setKind] = useState<CandidateChange["kind"]>("concept");
  const [draft, setDraft] = useState<Proposal>({ ...defaults.concept });
  const [revision, setRevision] = useState(0);
  const [busy, setBusy] = useState(false);
  const [inference, setInference] = useState<InferenceStatus | null>(null);
  const [provider, setProvider] = useState<"codex_cli" | "claude_cli">(
    "codex_cli",
  );
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const selected = items.find((item) => item.id === selectedId) ?? null;
  const sourceNode = graph?.nodes.find(
    (node) => String(node.id) === sourceConceptId,
  );

  useEffect(() => {
    let live = true;
    api
      .candidates(course.id, "pending", offset)
      .then((page) => {
        if (!live) return;
        setItems(page.items);
        setTotal(page.total);
        setSelectedId((current) =>
          page.items.some((item) => item.id === current)
            ? current
            : (page.items[0]?.id ?? null),
        );
      })
      .catch((issue) => live && setError((issue as Error).message));
    return () => {
      live = false;
    };
  }, [course.id, offset, revision]);
  useEffect(() => {
    api
      .inferenceStatus()
      .then(setInference)
      .catch(() => setInference(null));
  }, []);
  useEffect(() => {
    if (selected && !creating) {
      setKind(selected.kind);
      setDraft({ ...selected.proposal });
    }
  }, [selected?.id, creating]);

  function change(key: string, next: string | number | null) {
    setDraft((current) => ({ ...current, [key]: next }));
  }
  function startCreate() {
    setCreating(true);
    setSelectedId(null);
    setKind("concept");
    const first = graph?.nodes[0]?.id;
    setSourceConceptId(first ? String(first) : "");
    setDraft({ ...defaults.concept });
    setError("");
    setNotice("");
  }
  function select(item: CandidateChange) {
    setCreating(false);
    setSelectedId(item.id);
    setKind(item.kind);
    setDraft({ ...item.proposal });
    setError("");
    setNotice("");
  }
  function changeKind(next: CandidateChange["kind"]) {
    setKind(next);
    setDraft({
      ...defaults[next],
      ...(next === "signal"
        ? { concept_id: Number(sourceConceptId) || 0 }
        : next === "relation"
          ? { source_id: Number(sourceConceptId) || 0 }
          : {}),
    });
  }
  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setNotice("");
    try {
      if (creating) {
        if (!sourceNode)
          throw new Error("Choose a source-linked concept first.");
        const result = await api.createCandidate(course.id, {
          passage_id: sourceNode.source_passage_id,
          kind,
          proposal: draft,
        });
        setCreating(false);
        setSelectedId(result.id);
        setNotice(
          "Candidate queued. The course model is unchanged until acceptance.",
        );
      } else if (selected) {
        await api.updateCandidate(course.id, selected.id, draft);
        setNotice("Candidate edits saved. Review before accepting.");
      }
      setRevision((current) => current + 1);
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function review(action: "accept" | "reject") {
    if (!selected) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      // Persist any unsaved edits before the review transition.
      await api.updateCandidate(course.id, selected.id, draft);
      await (action === "accept"
        ? api.acceptCandidate(course.id, selected.id)
        : api.rejectCandidate(course.id, selected.id));
      setNotice(
        action === "accept"
          ? "Candidate accepted and course model updated."
          : "Candidate rejected; course model unchanged.",
      );
      setSelectedId(null);
      setRevision((current) => current + 1);
      onReviewed();
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function suggest() {
    if (!sourceNode || !inference?.cloud_llm_enabled) return;
    if (
      !window.confirm(
        `Use ${provider === "codex_cli" ? "Codex" : "Claude"} to analyze this source passage? The official CLI may send its text to your cloud account and consume quota. Suggestions still require review.`,
      )
    )
      return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const detail = await api.concept(course.id, sourceNode.id);
      const result = await api.suggestConcepts(
        course.id,
        detail.material_id,
        sourceNode.source_passage_id,
        provider,
      );
      setNotice(
        `${result.items.length} source-based concept candidate(s) queued for human review.`,
      );
      setCreating(false);
      setRevision((current) => current + 1);
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }

  if (!graph?.nodes.length && !items.length && !error && !notice) return null;
  return (
    <section className="panel lens-panel candidate-inbox">
      <header>
        <h2>After-class inbox</h2>
        <span className="lens-badge">{total} pending</span>
      </header>
      <div className="candidate-body">
        <p>
          Review source-linked concept, relation and signal suggestions
          individually. Imported claims stay unverified.
        </p>
        <button onClick={startCreate} disabled={!graph?.nodes.length}>
          Draft candidate from source
        </button>
        {!items.length && !creating && (
          <div className="empty-state">
            No pending candidates. A finalized classroom transcript can add
            suggestions here; you can also draft one from an existing source.
          </div>
        )}
        {items.length > 0 && (
          <div className="candidate-list">
            {items.map((item) => (
              <button
                key={item.id}
                className={item.id === selectedId ? "selected" : ""}
                onClick={() => select(item)}
              >
                <span className="indicator-label">
                  {item.kind} ·{" "}
                  {value(item.proposal, "title") ||
                    value(item.proposal, "label") ||
                    `#${item.id}`}
                </span>
                <small className="indicator-meta">
                  {item.material_title} · {item.locator_kind}{" "}
                  {item.locator_index}
                </small>
              </button>
            ))}
          </div>
        )}
        {(creating || selected) && (
          <form
            className="candidate-form"
            onSubmit={(event) => void save(event)}
          >
            <h3>
              {creating
                ? "Draft a candidate"
                : `Review ${selected?.kind} candidate`}
            </h3>
            {creating ? (
              <>
                <label>
                  Source concept
                  <select
                    value={sourceConceptId}
                    onChange={(event) => setSourceConceptId(event.target.value)}
                    required
                  >
                    <option value="">Choose concept</option>
                    {graph?.nodes.map((node) => (
                      <option key={node.id} value={node.id}>
                        {node.title}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Change type
                  <select
                    value={kind}
                    onChange={(event) =>
                      changeKind(event.target.value as CandidateChange["kind"])
                    }
                  >
                    <option value="concept">Concept</option>
                    <option value="relation">Directed relation</option>
                    <option value="signal">Professor Lens signal</option>
                  </select>
                </label>
                {inference?.cloud_llm_enabled ? (
                  <div className="candidate-inference">
                    <label>
                      Text analysis provider
                      <select
                        value={provider}
                        onChange={(event) =>
                          setProvider(
                            event.target.value as "codex_cli" | "claude_cli",
                          )
                        }
                      >
                        <option
                          value="codex_cli"
                          disabled={!inference.codex_cli_found}
                        >
                          Codex official CLI
                        </option>
                        <option
                          value="claude_cli"
                          disabled={!inference.claude_cli_found}
                        >
                          Claude official CLI
                        </option>
                      </select>
                    </label>
                    <button
                      type="button"
                      onClick={() => void suggest()}
                      disabled={
                        busy ||
                        !sourceNode ||
                        (provider === "codex_cli"
                          ? !inference.codex_cli_found
                          : !inference.claude_cli_found)
                      }
                    >
                      Suggest concepts from this passage
                    </button>
                    <small>
                      The CLI may contact your cloud account. Suggestions remain
                      pending until accepted.
                    </small>
                  </div>
                ) : (
                  <p className="candidate-inference-note">
                    Codex/Claude text suggestions are off in local
                    configuration. Manual source-linked candidates are
                    available.
                  </p>
                )}
              </>
            ) : (
              <div className="candidate-source">
                <b>Source passage</b>
                <p>{selected?.source_text}</p>
                <a
                  href={`/api/courses/${course.id}/materials/${selected?.material_id}/original`}
                  target="_blank"
                  rel="noreferrer"
                >
                  Open original ↗
                </a>
              </div>
            )}
            {kind === "concept" && (
              <>
                <label>
                  Concept title
                  <input
                    required
                    maxLength={240}
                    value={value(draft, "title")}
                    onChange={(event) => change("title", event.target.value)}
                  />
                </label>
                <label>
                  Explanation
                  <textarea
                    required
                    rows={3}
                    maxLength={5000}
                    value={value(draft, "summary")}
                    onChange={(event) => change("summary", event.target.value)}
                  />
                </label>
                <label>
                  Group
                  <select
                    value={value(draft, "group_id")}
                    onChange={(event) =>
                      change(
                        "group_id",
                        event.target.value ? Number(event.target.value) : null,
                      )
                    }
                  >
                    <option value="">Unsorted</option>
                    {graph?.groups.map((group) => (
                      <option key={group.id} value={group.id}>
                        {group.title}
                      </option>
                    ))}
                  </select>
                </label>
              </>
            )}
            {kind === "relation" && (
              <>
                <label>
                  From concept
                  <select
                    required
                    value={value(draft, "source_id")}
                    onChange={(event) =>
                      change("source_id", Number(event.target.value))
                    }
                  >
                    <option value="0">Choose concept</option>
                    {graph?.nodes.map((node) => (
                      <option key={node.id} value={node.id}>
                        {node.title}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  To concept
                  <select
                    required
                    value={value(draft, "target_id")}
                    onChange={(event) =>
                      change("target_id", Number(event.target.value))
                    }
                  >
                    <option value="0">Choose concept</option>
                    {graph?.nodes.map((node) => (
                      <option key={node.id} value={node.id}>
                        {node.title}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Relation type
                  <select
                    value={value(draft, "relation_type")}
                    onChange={(event) =>
                      change("relation_type", event.target.value)
                    }
                  >
                    <option value="leads_to">Leads to</option>
                    <option value="prerequisite">Prerequisite</option>
                    <option value="supports">Supports</option>
                    <option value="contrasts">Contrasts</option>
                    <option value="applies_to">Applies to</option>
                  </select>
                </label>
                <label>
                  Relation label
                  <input
                    maxLength={160}
                    value={value(draft, "label")}
                    onChange={(event) => change("label", event.target.value)}
                  />
                </label>
              </>
            )}
            {kind === "signal" && (
              <>
                <label>
                  Concept
                  <select
                    required
                    value={value(draft, "concept_id")}
                    onChange={(event) =>
                      change("concept_id", Number(event.target.value))
                    }
                  >
                    <option value="0">Choose concept</option>
                    {graph?.nodes.map((node) => (
                      <option key={node.id} value={node.id}>
                        {node.title}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Claim kind
                  <select
                    value={value(draft, "claim_kind")}
                    onChange={(event) =>
                      change("claim_kind", event.target.value)
                    }
                  >
                    <option value="student_note">Student note</option>
                    <option value="source_excerpt">Source excerpt</option>
                    <option value="instructor_statement">
                      Instructor statement, unverified
                    </option>
                    <option value="rubric">Rubric, unverified</option>
                    <option value="reference_analysis">
                      Reference analysis
                    </option>
                  </select>
                </label>
                <label>
                  Claim
                  <textarea
                    required
                    rows={3}
                    maxLength={5000}
                    value={value(draft, "claim_text")}
                    onChange={(event) =>
                      change("claim_text", event.target.value)
                    }
                  />
                </label>
                <label>
                  Signal title
                  <input
                    required
                    maxLength={240}
                    value={value(draft, "title")}
                    onChange={(event) => change("title", event.target.value)}
                  />
                </label>
                <label>
                  Interpretation
                  <textarea
                    required
                    rows={3}
                    maxLength={5000}
                    value={value(draft, "rationale")}
                    onChange={(event) =>
                      change("rationale", event.target.value)
                    }
                  />
                </label>
                <label>
                  Signal type
                  <select
                    value={value(draft, "signal_type")}
                    onChange={(event) =>
                      change("signal_type", event.target.value)
                    }
                  >
                    <option value="lecture_emphasis">Lecture emphasis</option>
                    <option value="exam_related">Exam related</option>
                    <option value="reading_based">Reading based</option>
                    <option value="reasoning_pattern">Reasoning pattern</option>
                    <option value="answer_expectation">
                      Answer expectation
                    </option>
                  </select>
                </label>
                <label>
                  Evidence level
                  <select
                    value={value(draft, "evidence_level")}
                    onChange={(event) =>
                      change("evidence_level", event.target.value)
                    }
                  >
                    <option value="E0">E0</option>
                    <option value="E1">E1</option>
                    <option value="E2">E2</option>
                    <option value="E3">E3</option>
                  </select>
                </label>
              </>
            )}
            <div className="candidate-actions">
              <button className="primary" disabled={busy}>
                {creating ? "Queue candidate" : "Save edits"}
              </button>
              {selected && (
                <>
                  <button
                    type="button"
                    onClick={() => void review("accept")}
                    disabled={busy}
                  >
                    Accept into course
                  </button>
                  <button
                    type="button"
                    onClick={() => void review("reject")}
                    disabled={busy}
                  >
                    Reject
                  </button>
                </>
              )}
            </div>
          </form>
        )}
        {total > 50 && (
          <div className="lens-pagination">
            <button
              disabled={!offset}
              onClick={() => setOffset(Math.max(0, offset - 50))}
            >
              Previous
            </button>
            <span>
              {offset + 1}–{Math.min(offset + 50, total)} of {total}
            </span>
            <button
              disabled={offset + 50 >= total}
              onClick={() => setOffset(offset + 50)}
            >
              Next
            </button>
          </div>
        )}
        {error && (
          <div className="form-error" role="alert">
            {error}
          </div>
        )}
        {notice && (
          <div className="notice" role="status">
            {notice}
          </div>
        )}
      </div>
    </section>
  );
}
