import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router";
import {
  api,
  type Course,
  type EvidenceRecord,
  type Graph,
  type LensPage as LensData,
  type ProfessorSignal,
} from "../../shared/api";
import { CandidateInbox } from "../candidates/CandidateInbox";
import { SignalEvidenceEditor } from "./SignalEvidenceEditor";
import "./lens.css";

const signalLabel: Record<ProfessorSignal["signal_type"], string> = {
  exam_related: "Exam-related signal",
  lecture_emphasis: "Lecture emphasis",
  reading_based: "Reading-based",
  reasoning_pattern: "Reasoning pattern",
  answer_expectation: "Answer expectation",
};
const claimLabel: Record<EvidenceRecord["claim_kind"], string> = {
  rubric: "Course rubric",
  instructor_statement: "Instructor statement",
  source_excerpt: "Source excerpt",
  reference_analysis: "Reference-derived analysis",
  student_note: "Student note",
};

export function LensPage({ course }: { course: Course | null }) {
  const [data, setData] = useState<LensData | null>(null);
  const [graph, setGraph] = useState<Graph | null>(null);
  const [level, setLevel] = useState("");
  const [offset, setOffset] = useState(0);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [revision, setRevision] = useState(0);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [conceptId, setConceptId] = useState("");
  const [claimText, setClaimText] = useState("");
  const [claimKind, setClaimKind] =
    useState<EvidenceRecord["claim_kind"]>("student_note");
  const [speaker, setSpeaker] = useState("");
  const [sourceNote, setSourceNote] = useState("");
  const [signalType, setSignalType] =
    useState<ProfessorSignal["signal_type"]>("lecture_emphasis");
  const [title, setTitle] = useState("");
  const [rationale, setRationale] = useState("");
  const [evidenceLevel, setEvidenceLevel] =
    useState<ProfessorSignal["evidence_level"]>("E0");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!course) {
      setData(null);
      setGraph(null);
      return;
    }
    let live = true;
    setError("");
    Promise.all([api.lens(course.id, level, offset), api.graph(course.id)])
      .then(([lens, model]) => {
        if (!live) return;
        setData(lens);
        setGraph(model);
        setSelectedId((current) =>
          lens.items.some((item) => item.id === current)
            ? current
            : (lens.items[0]?.id ?? null),
        );
        setConceptId((current) =>
          model.nodes.some((node) => String(node.id) === current)
            ? current
            : String(model.nodes[0]?.id ?? ""),
        );
      })
      .catch((issue) => live && setError((issue as Error).message));
    return () => {
      live = false;
    };
  }, [course?.id, level, offset, revision]);

  const selected = data?.items.find((item) => item.id === selectedId) ?? null;
  const expectations =
    data?.items.filter((item) => item.signal_type === "answer_expectation") ??
    [];
  const reference = graph?.nodes.some(
    (node) => node.provenance === "reference_fixture",
  );

  async function saveSignal(event: FormEvent) {
    event.preventDefault();
    if (!course || !conceptId) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const result = await api.createSignalWithEvidence(course.id, {
        concept_id: Number(conceptId),
        claim_text: claimText.trim(),
        claim_kind: claimKind,
        speaker: speaker.trim() || undefined,
        source_note: sourceNote.trim() || undefined,
        signal_type: signalType,
        title: title.trim(),
        rationale: rationale.trim(),
        evidence_level: evidenceLevel,
      });
      setOffset(0);
      setLevel("");
      setSelectedId(result.id);
      setClaimText("");
      setTitle("");
      setRationale("");
      setSourceNote("");
      setSpeaker("");
      setNotice(
        "Signal saved with an unverified source record. Review the original before marking it verified.",
      );
      setRevision((value) => value + 1);
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow" title={course?.name}>
            {course?.code || course?.name}
          </div>
          <h1>Professor Lens</h1>
        </div>
      </div>
      {!course ? (
        <section className="panel learning-empty">
          <h2>Choose a course first</h2>
          <p>Teaching signals belong to a course and a source.</p>
          <Link to="/courses">Open Courses</Link>
        </section>
      ) : (
        <>
          {reference && (
            <div className="notice lens-reference">
              Reference dataset · {graph?.nodes.length} concepts from the
              supplied IST501A map. Lecture citations and exam signals are
              imported analysis, not independently verified. Mastery starts
              unassessed.
            </div>
          )}
          {error && (
            <div className="error-banner" role="alert">
              {error}
              <button onClick={() => setRevision((value) => value + 1)}>
                Retry
              </button>
            </div>
          )}
          {notice && (
            <div className="notice" role="status">
              {notice}
            </div>
          )}
          {graph && !graph.nodes.length && data && !data.total ? (
            <>
              <section className="panel learning-empty">
                <h2>No teaching priorities identified yet</h2>
                <p>
                  Link course concepts to their sources before reviewing what
                  the professor emphasized.
                </p>
                <Link className="link-button" to="/knowledge">
                  Open Knowledge
                </Link>
              </section>
              <CandidateInbox
                course={course}
                graph={graph}
                onReviewed={() => setRevision((v) => v + 1)}
              />
            </>
          ) : (
            graph &&
            data && (
              <>
                <div className="lens-stats" aria-label="Evidence level counts">
                  <div>
                    <small>Exam-related signals (E3)</small>
                    <strong>{data?.counts.E3 ?? "—"}</strong>
                    <span>Not guaranteed questions</span>
                  </div>
                  <div>
                    <small>Lecture emphasis (E2)</small>
                    <strong>{data?.counts.E2 ?? "—"}</strong>
                    <span>Questions / examples / corrections</span>
                  </div>
                  <div>
                    <small>Reading-based (E1)</small>
                    <strong>{data?.counts.E1 ?? "—"}</strong>
                    <span>Inferred relevance</span>
                  </div>
                </div>
                <div className="lens-grid">
                  <div className="lens-column">
                    <section className="panel lens-panel">
                      <header>
                        <h2>How this course reasons</h2>
                        <span className="lens-badge">
                          {reference
                            ? "Reference-derived inference"
                            : "Course routes"}
                        </span>
                      </header>
                      {graph?.routes.length ? (
                        <div className="lens-route-list">
                          {graph.routes.slice(0, 3).map((route, index) => (
                            <div key={route.id}>
                              <b>{String(index + 1).padStart(2, "0")}</b>
                              <span>
                                <strong>{route.title}</strong>
                                <small>
                                  {route.question ||
                                    route.steps
                                      .map(
                                        (step) =>
                                          graph.nodes.find(
                                            (node) =>
                                              node.id === step.concept_id,
                                          )?.title,
                                      )
                                      .filter(Boolean)
                                      .join(" → ")}
                                </small>
                                <Link to={`/knowledge?route=${route.id}`}>
                                  Explore route {route.position}
                                </Link>
                              </span>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <div className="empty-state">
                          No course reasoning routes yet. Build a source-linked
                          concept map in <Link to="/knowledge">Knowledge</Link>.
                        </div>
                      )}
                    </section>
                    <section className="panel lens-panel">
                      <header>
                        <h2>Answer expectations</h2>
                        <span className="lens-badge">
                          {reference
                            ? "Practice hypothesis"
                            : "Source-linked interpretation"}
                        </span>
                      </header>
                      {expectations.length ? (
                        <div className="lens-route-list">
                          {expectations.map((signal, index) => (
                            <button
                              key={signal.id}
                              className="lens-expectation"
                              onClick={() => setSelectedId(signal.id)}
                            >
                              <b>{String.fromCharCode(65 + index)}</b>
                              <span>
                                <strong>{signal.title}</strong>
                                <small>{signal.rationale}</small>
                              </span>
                            </button>
                          ))}
                        </div>
                      ) : (
                        <div className="empty-state">
                          No answer expectation is backed by a registered source
                          yet. Add a rubric or a clearly labeled practice
                          hypothesis below.
                        </div>
                      )}
                    </section>
                    <section className="panel lens-panel lens-register">
                      <header>
                        <h2>Evidence register</h2>
                        <span className="lens-badge">
                          {data?.total ?? 0} records
                        </span>
                      </header>
                      <div className="lens-register-tools">
                        <span>
                          Open a signal to inspect its claim and source.
                        </span>
                        <select
                          aria-label="Filter evidence register"
                          value={level}
                          onChange={(event) => {
                            setLevel(event.target.value);
                            setOffset(0);
                          }}
                        >
                          <option value="">All signals</option>
                          <option value="E3">E3 only</option>
                          <option value="E2">E2 only</option>
                          <option value="E1">E1 only</option>
                          <option value="E0">E0 only</option>
                        </select>
                      </div>
                      <div className="lens-table-wrap">
                        <table>
                          <thead>
                            <tr>
                              <th>Signal</th>
                              <th>Concept</th>
                              <th>Source / rationale</th>
                            </tr>
                          </thead>
                          <tbody>
                            {data?.items.map((item) => (
                              <tr
                                key={item.id}
                                className={
                                  item.id === selectedId ? "selected" : ""
                                }
                                onClick={() => setSelectedId(item.id)}
                              >
                                <td>{item.evidence_level}</td>
                                <td>
                                  <button
                                    onClick={() => setSelectedId(item.id)}
                                  >
                                    {item.concept_title}
                                  </button>
                                </td>
                                <td>
                                  {item.evidence.source_note ||
                                    item.evidence.material_title}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                      {!data?.items.length && (
                        <div className="empty-state">
                          No signals in this filter. Add one from a
                          source-linked concept.
                        </div>
                      )}
                      {(data?.total ?? 0) > 100 && (
                        <div className="lens-pagination">
                          <button
                            disabled={offset === 0}
                            onClick={() => setOffset(Math.max(0, offset - 100))}
                          >
                            Previous
                          </button>
                          <span>
                            {offset + 1}–
                            {Math.min(offset + 100, data?.total ?? 0)} of{" "}
                            {data?.total}
                          </span>
                          <button
                            disabled={offset + 100 >= (data?.total ?? 0)}
                            onClick={() => setOffset(offset + 100)}
                          >
                            Next
                          </button>
                        </div>
                      )}
                    </section>
                  </div>
                  <div className="lens-column">
                    <section className="panel lens-panel lens-inspector">
                      <header>
                        <h2>Selected signal</h2>
                      </header>
                      {selected ? (
                        <div className="lens-inspector-body" key={selected.id}>
                          <div className="eyebrow">
                            {selected.evidence_level} ·{" "}
                            {signalLabel[selected.signal_type]}
                          </div>
                          <h2>{selected.title}</h2>
                          <div className="lens-claim">
                            <b>
                              {claimLabel[selected.evidence.claim_kind]} ·{" "}
                              {selected.evidence.verification}
                            </b>
                            <p>{selected.evidence.claim_text}</p>
                          </div>
                          <div className="eyebrow">ORIGINAL SOURCE ANCHOR</div>
                          <p>
                            {selected.evidence.material_title} ·{" "}
                            {selected.evidence.locator_kind}{" "}
                            {selected.evidence.locator_index}
                          </p>
                          {selected.evidence.source_note && (
                            <p>{selected.evidence.source_note}</p>
                          )}
                          <div className="eyebrow">INTERPRETATION</div>
                          <p>{selected.rationale}</p>
                          {!selected.evidence.source_current && (
                            <div className="notice">
                              This evidence refers to an older material version.
                            </div>
                          )}
                          <div className="lens-inspector-actions">
                            <Link
                              className="primary"
                              to={`/study?concept=${selected.concept_id}`}
                            >
                              Open concept
                            </Link>
                            <a
                              href={`/api/courses/${course.id}/materials/${selected.evidence.material_id}/original`}
                              target="_blank"
                              rel="noreferrer"
                            >
                              Open original ↗
                            </a>
                          </div>
                        </div>
                      ) : (
                        <div className="empty-state">
                          Select a signal from the register to inspect its
                          source and interpretation.
                        </div>
                      )}
                      {selected && (
                        <SignalEvidenceEditor
                          course={course}
                          signal={selected}
                          onSaved={() => setRevision((value) => value + 1)}
                        />
                      )}
                    </section>
                    <CandidateInbox
                      course={course}
                      graph={graph}
                      onReviewed={() => setRevision((value) => value + 1)}
                    />
                  </div>
                </div>
                <details className="panel lens-add">
                  <summary>Add a source-backed signal</summary>
                  <p>
                    Choose a concept with an existing source passage. New claims
                    start unverified and never become professor quotes
                    automatically.
                  </p>
                  <form onSubmit={(event) => void saveSignal(event)}>
                    <label>
                      Concept
                      <select
                        value={conceptId}
                        required
                        onChange={(event) => setConceptId(event.target.value)}
                      >
                        <option value="">Choose a concept</option>
                        {graph?.nodes.map((node) => (
                          <option key={node.id} value={node.id}>
                            {node.title}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label>
                      Claim type
                      <select
                        value={claimKind}
                        onChange={(event) =>
                          setClaimKind(
                            event.target.value as EvidenceRecord["claim_kind"],
                          )
                        }
                      >
                        <option value="student_note">Student note</option>
                        <option value="source_excerpt">Source excerpt</option>
                        <option value="instructor_statement">
                          Instructor statement, unverified
                        </option>
                        <option value="rubric">
                          Course rubric, unverified
                        </option>
                        <option value="reference_analysis">
                          Reference analysis
                        </option>
                      </select>
                    </label>
                    {claimKind === "instructor_statement" && (
                      <label>
                        Speaker
                        <input
                          value={speaker}
                          maxLength={160}
                          onChange={(event) => setSpeaker(event.target.value)}
                          placeholder="As identified in the original source"
                        />
                      </label>
                    )}
                    <label>
                      Claim or excerpt
                      <textarea
                        required
                        rows={3}
                        maxLength={5000}
                        value={claimText}
                        onChange={(event) => setClaimText(event.target.value)}
                      />
                    </label>
                    <label>
                      Source note
                      <input
                        maxLength={400}
                        value={sourceNote}
                        onChange={(event) => setSourceNote(event.target.value)}
                        placeholder="Optional locator detail, not a fabricated citation"
                      />
                    </label>
                    <label>
                      Signal type
                      <select
                        value={signalType}
                        onChange={(event) =>
                          setSignalType(
                            event.target
                              .value as ProfessorSignal["signal_type"],
                          )
                        }
                      >
                        <option value="lecture_emphasis">
                          Lecture emphasis
                        </option>
                        <option value="exam_related">Exam-related</option>
                        <option value="reading_based">Reading-based</option>
                        <option value="reasoning_pattern">
                          Reasoning pattern
                        </option>
                        <option value="answer_expectation">
                          Answer expectation
                        </option>
                      </select>
                    </label>
                    <label>
                      Evidence level
                      <select
                        value={evidenceLevel}
                        onChange={(event) =>
                          setEvidenceLevel(
                            event.target
                              .value as ProfessorSignal["evidence_level"],
                          )
                        }
                      >
                        <option value="E0">E0 · ungraded</option>
                        <option value="E1">E1 · reading</option>
                        <option value="E2">E2 · lecture emphasis</option>
                        <option value="E3">E3 · exam-related</option>
                      </select>
                    </label>
                    <label>
                      Signal title
                      <input
                        required
                        maxLength={240}
                        value={title}
                        onChange={(event) => setTitle(event.target.value)}
                      />
                    </label>
                    <label>
                      Why it matters
                      <textarea
                        required
                        rows={3}
                        maxLength={5000}
                        value={rationale}
                        onChange={(event) => setRationale(event.target.value)}
                      />
                    </label>
                    <button
                      className="primary"
                      disabled={busy || !graph?.nodes.length}
                    >
                      Save source-backed signal
                    </button>
                  </form>
                </details>
              </>
            )
          )}
        </>
      )}
    </>
  );
}
