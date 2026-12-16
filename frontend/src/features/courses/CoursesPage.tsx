import { useEffect, useRef, useState, type FormEvent } from "react";
import { ArrowRight } from "lucide-react";
import { Link } from "react-router";
import { api, type Course } from "../../shared/api";
import { dismiss } from "../../shared/ui/dismiss";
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
  const backdrop = useRef<HTMLDivElement>(null);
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
      if (event.key === "Escape")
        dismiss(backdrop.current, () => setOpen(false));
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
        title="Courses"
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
              aria-current={selected === course.id ? "true" : undefined}
              title={[course.code, course.name, course.term, course.instructor]
                .filter(Boolean)
                .join(" · ")}
              onClick={() => onSelected(course.id)}
            >
              <span className="course-card-info">
                {course.code && (
                  <span className="course-code">{course.code}</span>
                )}
                <strong>{course.name}</strong>
                {(course.term || course.instructor) && (
                  <small>
                    {[course.term, course.instructor]
                      .filter(Boolean)
                      .join(" · ")}
                  </small>
                )}
              </span>
              <ArrowRight size={17} aria-hidden />
            </button>
          ))}
        </div>
      ) : (
        <div className="panel empty-courses">
          <h2>No courses yet</h2>
          <Link to="/settings">Connect Canvas to import courses</Link>
        </div>
      )}
      {total > courses.length && (
        <button className="load-more" onClick={() => void onLoadMore()}>
          Load more courses ({courses.length} of {total})
        </button>
      )}
      {open && (
        <div
          ref={backdrop}
          className="dialog-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget)
              dismiss(backdrop.current, () => setOpen(false));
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
                onClick={() => dismiss(backdrop.current, () => setOpen(false))}
                aria-label="Close dialog"
              >
                ×
              </button>
            </div>
            <p>
              Create a course workspace, then add materials and course evidence.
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
                <button
                  type="button"
                  onClick={() =>
                    dismiss(backdrop.current, () => setOpen(false))
                  }
                >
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
