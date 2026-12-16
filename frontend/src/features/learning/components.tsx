import { Link } from "react-router";
export { PageHeading as Heading } from "../../shared/ui/PageHeading";

export function CourseNeeded() {
  return (
    <section className="panel learning-empty">
      <h2>Choose a course first</h2>
      <p>Materials, concepts and study records belong to a specific course.</p>
      <Link className="link-button" to="/courses">
        Open courses
      </Link>
    </section>
  );
}

export { Locator } from "../../shared/ui/Locator";
