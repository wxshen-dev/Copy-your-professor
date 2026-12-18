import type { ReactNode } from "react";
import type { Course } from "../api";

export function PageHeading({
  course,
  className,
  title,
  subtitle,
  action,
}: {
  course?: Pick<Course, "code" | "name"> | null;
  className?: string;
  title: string;
  subtitle?: ReactNode;
  action?: ReactNode;
}) {
  return (
    <div className={className ? `page-heading ${className}` : "page-heading"}>
      <div>
        {course && (
          <div className="eyebrow course-identity" title={course.name}>
            {course.code || course.name}
            {course.code && course.code !== course.name && (
              <span className="mobile-course-name"> · {course.name}</span>
            )}
          </div>
        )}
        <h1>{title}</h1>
        {typeof subtitle === "string" ? <p>{subtitle}</p> : subtitle}
      </div>
      {action}
    </div>
  );
}
