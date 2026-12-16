import { useEffect, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router";
import {
  api,
  type Attempt,
  type Course,
  type StudyContext,
  type StudyOption,
} from "../../shared/api";
import { CourseNeeded, Heading, Locator } from "./components";
import "./learning.css";
import "./study.css";

export function StudyPage({ course }: { course: Course | null }) {
  const [params, setParams] = useSearchParams();
  const conceptId = Number(params.get("concept"));
  const [concepts, setConcepts] = useState<StudyOption[]>([]);
  const [context, setContext] = useState<StudyContext | null>(null);
  const [attempts, setAttempts] = useState<Attempt[]>([]);
  const [answer, setAnswer] = useState("");
  const [rating, setRating] = useState<Attempt["self_rating"]>("unsure");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const detail = context?.concept;

  useEffect(() => {
    setConcepts([]);
    setContext(null);
    setAttempts([]);
    setError("");
    if (!course) return;
    let live = true;
    api
      .studyOptions(course.id)
      .then((items) => {
        if (!live) return;
        setConcepts(items);
        if (!conceptId && items[0])
          setParams({ concept: String(items[0].id) }, { replace: true });
      })
      .catch((issue) => live && setError((issue as Error).message));
    return () => {
      live = false;
    };
  }, [course?.id]);

  useEffect(() => {
    setContext(null);
    setAttempts([]);
    setAnswer("");
    setNotice("");
    if (!course || !conceptId) return;
    let live = true;
    Promise.all([
      api.studyContext(course.id, conceptId),
      api.attempts(course.id, conceptId),
    ])
      .then(([study, history]) => {
        if (live) {
          setContext(study);
          setAttempts(history.items);
        }
      })
      .catch((issue) => live && setError((issue as Error).message));
    return () => {
      live = false;
    };
  }, [course?.id, conceptId]);

  async function save(event: FormEvent) {
    event.preventDefault();
    if (!course || !detail) return;
    setSaving(true);
    setError("");
    setNotice("");
    try {
      await api.createAttempt(course.id, {
        concept_id: detail.id,
        answer_text: answer,
        self_rating: rating,
      });
      const history = await api.attempts(course.id, detail.id);
      setAttempts(history.items);
      setAnswer("");
      setNotice(
        "Your recall was saved as student work. Confidence is separate from assessed mastery.",
      );
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setSaving(false);
    }
  }

  const parts = detail?.explanation_parts?.length
    ? detail.explanation_parts
    : detail && [
        {
          title: detail.title,
          what: detail.what_text || "",
          why: detail.why_text || "",
          example: detail.example_text || "",
          english: detail.english_text || "",
        },
      ];

  return (
    <>
      <Heading eyebrow={course?.code || course?.name} title="Study" />
      {!course ? (
        <CourseNeeded />
      ) : (
        <>
          {error && (
            <div className="error-banner" role="alert">
              {error}
            </div>
          )}
          {notice && (
            <div className="learning-notice" role="status">
              {notice}
            </div>
          )}
          {detail?.provenance === "reference_fixture" && (
            <div className="learning-notice">
              Reference study card · imported analysis is unverified. Source
              excerpts and professor-like claims need independent confirmation.
              Mastery starts unassessed.
            </div>
          )}
          {!detail && !concepts.length && !conceptId ? (
            !error && (
              <section className="panel learning-empty">
                <h2>No concepts to review yet</h2>
                <Link className="link-button" to="/knowledge">
                  Open Knowledge
                </Link>
              </section>
            )
          ) : (
            <div className="study-layout">
              <div>
                <section className="panel study-card study-rich-card">
                  <label className="eyebrow" htmlFor="study-concept">
                    CHOOSE CONCEPT
                  </label>
                  <select
                    id="study-concept"
                    value={conceptId || ""}
                    onChange={(event) =>
                      setParams({ concept: event.target.value })
                    }
                  >
                    {detail &&
                      !concepts.some((item) => item.id === detail.id) && (
                        <option value={detail.id}>{detail.title}</option>
                      )}
                    {concepts.length ? (
                      concepts.map((item) => (
                        <option value={item.id} key={item.id}>
                          {item.title}
                        </option>
                      ))
                    ) : (
                      <option value="">No concepts</option>
                    )}
                  </select>
                  {detail ? (
                    <>
                      <div
                        className="study-title-row motion-rise"
                        key={detail.id}
                      >
                        <h2>{detail.title}</h2>
                        <span>
                          {detail.evidence_level} ·{" "}
                          {detail.provenance === "reference_fixture"
                            ? "Reference analysis"
                            : "Course study card"}
                        </span>
                      </div>
                      {detail.why_matters && (
                        <p className="study-why-matters">
                          {detail.why_matters}
                        </p>
                      )}
                      <p
                        className="study-summary motion-fade"
                        key={"summary-" + detail.id}
                      >
                        {detail.summary}
                      </p>
                      <div className="study-source-block">
                        <div className="eyebrow">
                          ORIGINAL SOURCE · {detail.source_title}
                        </div>
                        <p>
                          <Locator
                            kind={detail.locator_kind}
                            index={detail.locator_index}
                          />
                        </p>
                        <blockquote>
                          {detail.source_text ||
                            "Source text unavailable; inspect the original material."}
                        </blockquote>
                      </div>
                      <div className="study-explanations">
                        {parts?.some(
                          (part) =>
                            part.what ||
                            part.why ||
                            part.example ||
                            part.english,
                        ) ? (
                          parts.map((part, index) => (
                            <details
                              key={`${part.title}-${index}`}
                              open={index === 0}
                            >
                              <summary>{part.title}</summary>
                              {part.what && (
                                <p>
                                  <strong>What · </strong>
                                  {part.what}
                                </p>
                              )}
                              {part.why && (
                                <p>
                                  <strong>Why · </strong>
                                  {part.why}
                                </p>
                              )}
                              {part.example && (
                                <p>
                                  <strong>Example · </strong>
                                  {part.example}
                                </p>
                              )}
                              {part.english && (
                                <p className="study-english">
                                  <strong>Say it in English</strong>
                                  <br />
                                  {part.english}
                                </p>
                              )}
                            </details>
                          ))
                        ) : (
                          <p className="study-missing">
                            No course explanation has been written yet. Use the
                            source and add a grounded explanation in Knowledge.
                          </p>
                        )}
                      </div>
                      {detail.traps_text && (
                        <div className="study-trap">
                          <strong>COMMON MISTAKE</strong>
                          <p>{detail.traps_text}</p>
                        </div>
                      )}
                    </>
                  ) : (
                    <p>Add a concept in Knowledge to start studying.</p>
                  )}
                </section>
                {detail && (
                  <form
                    className="panel recall-form"
                    onSubmit={(event) => void save(event)}
                  >
                    <h3>Active recall</h3>
                    <p>
                      Explain the idea in your own words. Your response is saved
                      as student work.
                    </p>
                    <label>
                      Your answer
                      <textarea
                        required
                        rows={6}
                        maxLength={10000}
                        value={answer}
                        onChange={(event) => setAnswer(event.target.value)}
                      />
                    </label>
                    <label>
                      Your confidence
                      <select
                        value={rating}
                        onChange={(event) =>
                          setRating(
                            event.target.value as Attempt["self_rating"],
                          )
                        }
                      >
                        <option value="unsure">Unsure</option>
                        <option value="partial">Partly confident</option>
                        <option value="confident">Confident</option>
                      </select>
                    </label>
                    <div className="study-recall-actions">
                      <button
                        className="primary"
                        disabled={saving || !answer.trim()}
                      >
                        Save recall
                      </button>
                      {context?.practice_route_id && (
                        <Link
                          className="link-button"
                          to={`/practice?route=${context.practice_route_id}`}
                        >
                          Practice reasoning route
                        </Link>
                      )}
                    </div>
                  </form>
                )}
              </div>
              <aside>
                {!!context?.signals.length && (
                  <section className="panel study-context-panel">
                    <h3>Professor context</h3>
                    {context.signals.map((signal) => (
                      <div className="study-signal" key={signal.id}>
                        <small>
                          {signal.evidence_level} ·{" "}
                          {signal.claim_kind.replaceAll("_", " ")} ·{" "}
                          {signal.verification}
                        </small>
                        <strong>{signal.title}</strong>
                        <p>{signal.rationale}</p>
                        {signal.claim_text !== signal.rationale && (
                          <blockquote>{signal.claim_text}</blockquote>
                        )}
                        <Link to={`/knowledge?concept=${detail?.id}`}>
                          Inspect evidence and source
                        </Link>
                      </div>
                    ))}
                  </section>
                )}
                {!!context?.related.length && (
                  <section className="panel study-context-panel">
                    <h3>Connected concepts</h3>
                    {context.related.map((item) => (
                      <Link
                        className="study-related"
                        key={`${item.id}-${item.direction}`}
                        to={`/study?concept=${item.id}`}
                      >
                        <strong>{item.title}</strong>
                        <span>
                          {item.direction === "outgoing" ? "→" : "←"}{" "}
                          {item.relation}
                        </span>
                      </Link>
                    ))}
                  </section>
                )}
                <section className="panel study-context-panel">
                  <h3>Your evidence of learning</h3>
                  {attempts.length ? (
                    attempts.map((item) => (
                      <div className="attempt-row" key={item.id}>
                        <small>
                          {new Date(item.created_at).toLocaleString()} ·
                          Self-rated {item.self_rating}
                        </small>
                        <p>{item.answer_text}</p>
                      </div>
                    ))
                  ) : (
                    <>
                      <p>Not assessed</p>
                      <small>Reading alone does not establish mastery.</small>
                    </>
                  )}
                </section>
              </aside>
            </div>
          )}
        </>
      )}
    </>
  );
}
