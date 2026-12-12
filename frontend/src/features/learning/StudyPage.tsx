import { useEffect, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router";
import { api, type Attempt, type Concept, type Course } from "../../shared/api";
import { Heading, CourseNeeded, Locator } from "./components";
import "./learning.css";

export function StudyPage({
  course,
  mode = "study",
}: {
  course: Course | null;
  mode?: "study" | "practice";
}) {
  const [params, setParams] = useSearchParams();
  const conceptId = Number(params.get("concept"));
  const [concepts, setConcepts] = useState<Concept[]>([]);
  const [detail, setDetail] = useState<Concept | null>(null);
  const [attempts, setAttempts] = useState<Attempt[]>([]);
  const [answer, setAnswer] = useState("");
  const [rating, setRating] = useState<Attempt["self_rating"]>("unsure");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  useEffect(() => {
    if (!course) return;
    let live = true;
    api
      .concepts(course.id)
      .then((page) => {
        if (live) {
          setConcepts(page.items);
          if (!conceptId && page.items[0])
            setParams({ concept: String(page.items[0].id) }, { replace: true });
        }
      })
      .catch((issue) => live && setError((issue as Error).message));
    return () => {
      live = false;
    };
  }, [course?.id]);
  useEffect(() => {
    if (!course || !conceptId) return;
    let live = true;
    Promise.all([
      api.concept(course.id, conceptId),
      api.attempts(course.id, conceptId),
    ])
      .then(([value, history]) => {
        if (live) {
          setDetail(value);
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
        "Your recall was saved. Self rating is separate from assessed mastery.",
      );
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setSaving(false);
    }
  }
  return (
    <>
      <Heading
        eyebrow={`${course?.code || "COURSE"} / ${mode === "study" ? "GUIDED STUDY" : "RECALL PRACTICE"}`}
        title={mode === "study" ? "Study" : "Practice"}
        subtitle={
          mode === "study"
            ? "Understand the concept, its source, and how to express it in your own words."
            : "Test your recall against a source grounded course concept."
        }
        action={
          <Link className="link-button" to="/knowledge">
            Knowledge concepts
          </Link>
        }
      />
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
          <div className="learning-notice">
            Phase 1 source based recall. Instructor context, generated
            explanations and scored mastery are scheduled for later phases.
          </div>
          <div className="study-layout">
            <div>
              <section className="panel study-card">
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
                    <h2>{detail.title}</h2>
                    <div className="eyebrow">YOUR COURSE INTERPRETATION</div>
                    <p>{detail.summary}</p>
                    <hr />
                    <div className="eyebrow">
                      ORIGINAL SOURCE · {detail.source_title}
                    </div>
                    <p>
                      <Locator
                        kind={detail.locator_kind}
                        index={detail.locator_index}
                      />
                    </p>
                    <blockquote>{detail.source_text}</blockquote>
                  </>
                ) : (
                  <p>Create a concept from an anchored passage in Materials.</p>
                )}
              </section>
              {detail && (
                <form
                  className="panel recall-form"
                  onSubmit={(event) => void save(event)}
                >
                  <h3>Active recall</h3>
                  <p>
                    Explain this concept without copying the source. Your
                    response is saved as student work.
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
                        setRating(event.target.value as Attempt["self_rating"])
                      }
                    >
                      <option value="unsure">Unsure</option>
                      <option value="partial">Partly confident</option>
                      <option value="confident">Confident</option>
                    </select>
                  </label>
                  <button
                    className="primary"
                    disabled={saving || !answer.trim()}
                  >
                    Save recall
                  </button>
                </form>
              )}
            </div>
            <aside>
              <section className="panel">
                <h3>Course source</h3>
                {detail ? (
                  <>
                    <p>{detail.source_title}</p>
                    <Locator
                      kind={detail.locator_kind}
                      index={detail.locator_index}
                    />
                  </>
                ) : (
                  <p>No source selected.</p>
                )}
              </section>
              <section className="panel">
                <h3>Your evidence of learning</h3>
                {attempts.length ? (
                  attempts.map((item) => (
                    <div className="attempt-row" key={item.id}>
                      <small>
                        {new Date(item.created_at).toLocaleString()} · Self
                        rated {item.self_rating}
                      </small>
                      <p>{item.answer_text}</p>
                    </div>
                  ))
                ) : (
                  <p>
                    Not assessed. Reading a source does not count as mastery.
                  </p>
                )}
              </section>
            </aside>
          </div>
        </>
      )}
    </>
  );
}
