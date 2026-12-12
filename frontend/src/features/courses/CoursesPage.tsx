import { useEffect, useState, type FormEvent } from "react";
import { api, type Course } from "../../shared/api";
import { PageHeading } from "../../shared/ui/PageHeading";

export function Courses({
  courses,
  total,
  loading,
  selected,
  onSelected,
  onCreated,
  onLoadMore,
}: {
  courses: Course[];
  total: number;
  loading: boolean;
  selected: number | null;
  onSelected: (id: number) => void;
  onCreated: (id: number) => Promise<void>;
  onLoadMore: () => Promise<void>;
}) {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [term, setTerm] = useState("");
  const [instructor, setInstructor] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open]);
  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setError("");
    try {
      const created = await api.createCourse({
        name: name.trim(),
        code: code.trim() || null,
        term: term.trim() || null,
        instructor: instructor.trim() || null,
      });
      setOpen(false);
      setName("");
      setCode("");
      setTerm("");
      setInstructor("");
      await onCreated(created.id);
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setSaving(false);
    }
  };
  return (
    <>
      <PageHeading
        eyebrow="WORKSPACE"
        title="Courses"
        subtitle="One workspace for each course."
        action={
          <button className="primary" onClick={() => setOpen(true)}>
            Add manual course
          </button>
        }
      />
      {loading ? (
        <div className="panel loading">Loading courses…</div>
      ) : courses.length ? (
        <div className="course-grid">
          {courses.map((course) => (
            <button
              className={`course-card panel ${selected === course.id ? "selected" : ""}`}
              key={course.id}
              onClick={() => onSelected(course.id)}
            >
              <div className="course-card-top">
                <span className="course-code">{course.code || "COURSE"}</span>
                <span>
                  <strong>{course.name}</strong>
                  <small>
                    {course.term || "Term not set"}
                    {course.instructor ? ` · ${course.instructor}` : ""}
                  </small>
                </span>
              </div>
              <div className="course-card-body">
                <span>Course workspace</span>
                <small>
                  {course.instructor
                    ? `Instructor: ${course.instructor}`
                    : "Add sources to begin studying"}
                </small>
              </div>
              <div className="course-card-bottom">
                <span>Open workspace</span>
                <span aria-hidden="true">→</span>
              </div>
            </button>
          ))}
        </div>
      ) : (
        <div className="panel empty-courses">
          <h2>No courses yet</h2>
          <p>
            Create a course to organize your own materials and learning record.
          </p>
          <button className="primary" onClick={() => setOpen(true)}>
            Add manual course
          </button>
        </div>
      )}
      {total > courses.length && (
        <button className="load-more" onClick={() => void onLoadMore()}>
          Load more courses ({courses.length} of {total})
        </button>
      )}
      <section className="panel organization">
        <h3>Course organization</h3>
        <p>
          Canvas courses preserve their original module structure. Manual
          sources can be added alongside them, assigned to the same course, and
          linked to knowledge points.
        </p>
        <small>A manually created course works without a Canvas account.</small>
        <div>
          <button onClick={() => setOpen(true)}>Add manual course</button>
        </div>
      </section>
      <p className="page-footnote">
        Copy Your Professor · Local single-user workspace · Sources and learning
        history stay in PostgreSQL.
      </p>
      {open && (
        <div
          className="dialog-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) setOpen(false);
          }}
        >
          <div
            className="dialog panel"
            role="dialog"
            aria-modal="true"
            aria-labelledby="create-course-title"
          >
            <div className="dialog-header">
              <h2 id="create-course-title">Add manual course</h2>
              <button
                className="quiet"
                onClick={() => setOpen(false)}
                aria-label="Close dialog"
              >
                ×
              </button>
            </div>
            <p>
              Create a course workspace. You can add materials and course
              evidence in the next phase.
            </p>
            <form onSubmit={(event) => void submit(event)}>
              <label>
                Course name{" "}
                <input
                  autoFocus
                  required
                  maxLength={200}
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  placeholder="Research Methods"
                />
              </label>
              <label>
                Course code{" "}
                <input
                  maxLength={40}
                  value={code}
                  onChange={(event) => setCode(event.target.value)}
                  placeholder="IST501A"
                />
              </label>
              <label>
                Term{" "}
                <input
                  maxLength={80}
                  value={term}
                  onChange={(event) => setTerm(event.target.value)}
                  placeholder="Fall 2026"
                />
              </label>
              <label>
                Instructor{" "}
                <input
                  maxLength={160}
                  value={instructor}
                  onChange={(event) => setInstructor(event.target.value)}
                />
              </label>
              {error && (
                <div className="form-error" role="alert">
                  {error}
                </div>
              )}
              <div className="dialog-actions">
                <button type="button" onClick={() => setOpen(false)}>
                  Cancel
                </button>
                <button className="primary" disabled={saving || !name.trim()}>
                  {saving ? "Creating…" : "Create course"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </>
  );
}
