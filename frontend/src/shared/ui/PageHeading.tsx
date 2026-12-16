import type { ReactNode } from "react";

export function PageHeading({
  eyebrow,
  title,
  subtitle,
  action,
}: {
  eyebrow?: string;
  title: string;
  subtitle?: ReactNode;
  action?: ReactNode;
}) {
  return (
    <div className="page-heading">
      <div>
        {eyebrow && (
          <div className="eyebrow" title={eyebrow}>
            {eyebrow}
          </div>
        )}
        <h1>{title}</h1>
        {typeof subtitle === "string" ? <p>{subtitle}</p> : subtitle}
      </div>
      {action}
    </div>
  );
}
