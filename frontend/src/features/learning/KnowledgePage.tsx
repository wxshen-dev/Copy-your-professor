import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router";
import { api, type Concept, type Course } from "../../shared/api";
import { Heading, CourseNeeded, Locator } from "./components";
import "./learning.css";

export function KnowledgePage({ course }: { course: Course | null }) {
  const [items, setItems] = useState<Concept[]>([]);
  const [selected, setSelected] = useState<number | null>(null);
  const [detail, setDetail] = useState<Concept | null>(null);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(false);
  const [draftTitle, setDraftTitle] = useState("");
  const [draftSummary, setDraftSummary] = useState("");
  useEffect(() => {
    if (!course) return;
    let live = true;
    api
      .concepts(course.id)
      .then((page) => {
        if (live) {
          setItems(page.items);
          setSelected((current) =>
            page.items.some((item) => item.id === current)
              ? current
              : (page.items[0]?.id ?? null),
          );
        }
      })
      .catch((issue) => live && setError((issue as Error).message));
    return () => {
      live = false;
    };
  }, [course?.id]);
  useEffect(() => {
    if (!course || !selected) {
      setDetail(null);
      return;
    }
    let live = true;
    setEditing(false);
    api
      .concept(course.id, selected)
      .then((value) => live && setDetail(value))
      .catch((issue) => live && setError((issue as Error).message));
    return () => {
      live = false;
    };
  }, [course?.id, selected]);
  async function saveEdit(event: FormEvent) {
    event.preventDefault();
    if (!course || !detail) return;
    setError("");
    try {
      const value = await api.updateConcept(course.id, detail.id, {
        title: draftTitle,
        summary: draftSummary,
      });
      setDetail(value);
      setItems((current) =>
        current.map((item) => (item.id === value.id ? value : item)),
      );
      setEditing(false);
    } catch (issue) {
      setError((issue as Error).message);
    }
  }
  return (
    <>
      <Heading
        eyebrow={`${course?.code || "COURSE"} / COURSE MODEL`}
        title="Knowledge"
        subtitle="Source grounded concepts for this course."
        action={
          <Link className="link-button" to="/materials">
            Add source or concept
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
          <div className="learning-notice">
            Phase 1 concept view. The full map, routes and instructor signal
            model arrive in Phase 3.
          </div>
          <div className="knowledge-layout">
            <section className="panel">
              <div className="panel-title">
                <h3>Concepts</h3>
                <span>{items.length}</span>
              </div>
              {items.length ? (
                items.map((item) => (
                  <button
                    className={`concept-row ${item.id === selected ? "selected" : ""}`}
                    key={item.id}
                    onClick={() => setSelected(item.id)}
                  >
                    <strong>{item.title}</strong>
                    <small>
                      {item.source_title} ·{" "}
                      <Locator
                        kind={item.locator_kind}
                        index={item.locator_index}
                      />
                    </small>
                  </button>
                ))
              ) : (
                <div className="empty-state">
                  No concepts yet. Add a source and create a concept from a real
                  passage.
                </div>
              )}
            </section>
            <section className="panel concept-inspector">
              <div className="eyebrow">CONCEPT INSPECTOR</div>
              {detail ? (
                <>
                  {editing ? (
                    <form
                      className="concept-form"
                      onSubmit={(event) => void saveEdit(event)}
                    >
                      <h3>Correct your concept</h3>
                      <label>
                        Title
                        <input
                          required
                          maxLength={240}
                          value={draftTitle}
                          onChange={(event) =>
                            setDraftTitle(event.target.value)
                          }
                        />
                      </label>
                      <label>
                        Summary
                        <textarea
                          required
                          maxLength={4000}
                          rows={5}
                          value={draftSummary}
                          onChange={(event) =>
                            setDraftSummary(event.target.value)
                          }
                        />
                      </label>
                      <div className="heading-actions">
                        <button type="button" onClick={() => setEditing(false)}>
                          Cancel
                        </button>
                        <button
                          className="primary"
                          disabled={!draftTitle.trim() || !draftSummary.trim()}
                        >
                          Save changes
                        </button>
                      </div>
                    </form>
                  ) : (
                    <>
                      <h2>{detail.title}</h2>
                      <div className="eyebrow">
                        USER AUTHORED INTERPRETATION
                      </div>
                      <p>{detail.summary}</p>
                      <button
                        onClick={() => {
                          setDraftTitle(detail.title);
                          setDraftSummary(detail.summary);
                          setEditing(true);
                        }}
                      >
                        Edit concept
                      </button>
                    </>
                  )}
                  <hr />
                  <div className="eyebrow">LINKED SOURCE</div>
                  <p>
                    <strong>{detail.source_title}</strong> ·{" "}
                    <Locator
                      kind={detail.locator_kind}
                      index={detail.locator_index}
                    />
                  </p>
                  <blockquote>{detail.source_text}</blockquote>
                  <Link
                    className="link-button primary"
                    to={`/study?concept=${detail.id}`}
                  >
                    Study this concept
                  </Link>
                </>
              ) : (
                <p>Select a concept to inspect its source.</p>
              )}
            </section>
          </div>
        </>
      )}
    </>
  );
}
