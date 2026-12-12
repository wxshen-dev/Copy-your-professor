import type { ReactNode } from "react";
import { Link } from "react-router";

export function Heading({
  eyebrow,
  title,
  subtitle,
  action,
}: {
  eyebrow: string;
  title: string;
  subtitle: string;
  action?: ReactNode;
}) {
  return (
    <div className="page-heading">
      <div>
        <div className="eyebrow">{eyebrow}</div>
        <h1>{title}</h1>
        <p>{subtitle}</p>
      </div>
      {action}
    </div>
  );
}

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

export function Locator({ kind, index }: { kind: string; index: number }) {
  return (
    <span className="source-locator">
      {kind === "pdf_page" ? `PDF viewer page ${index}` : `Paragraph ${index}`}
    </span>
  );
}
