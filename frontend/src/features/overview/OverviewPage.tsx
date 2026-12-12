import type { Course } from "../../shared/api";
import { PageHeading } from "../../shared/ui/PageHeading";

export function Overview({
  course,
  loading,
  onCreate,
}: {
  course: Course | null;
  loading: boolean;
  onCreate: () => void;
}) {
  return (
    <>
      <PageHeading
        eyebrow="COURSE"
        title="Overview"
        subtitle={
          course
            ? `${course.code ? `${course.code} · ` : ""}${course.name}`
            : "Select a course to see its workspace."
        }
      />
      {loading ? (
        <div className="panel loading">Loading…</div>
      ) : course ? (
        <div className="two-column">
          <section className="panel overview-card">
            <h3>Course model</h3>
            <p>
              Your course workspace has been created. Materials, concepts,
              professor evidence, and study tasks will appear here as they are
              added.
            </p>
            <dl>
              <dt>Course</dt>
              <dd>{course.name}</dd>
              <dt>Code</dt>
              <dd>{course.code || "Not set"}</dd>
              <dt>Instructor</dt>
              <dd>{course.instructor || "Not set"}</dd>
              <dt>Term</dt>
              <dd>{course.term || "Not set"}</dd>
            </dl>
          </section>
          <section className="panel overview-card">
            <h3>Next assessment</h3>
            <p>No assessment has been recorded for this course yet.</p>
          </section>
        </div>
      ) : (
        <div className="panel empty-courses">
          <h2>No course selected</h2>
          <button className="primary" onClick={onCreate}>
            Go to courses
          </button>
        </div>
      )}
    </>
  );
}
