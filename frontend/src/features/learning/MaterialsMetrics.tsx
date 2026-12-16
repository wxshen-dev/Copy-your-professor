import type { LibraryPage, CanvasSummary } from "../../shared/api";

export function MaterialsMetrics({
  page,
  summary,
  work,
}: {
  work: boolean;
  page: LibraryPage | null;
  summary: CanvasSummary | null;
}) {
  const last = summary?.last_sync;
  if (!page) return <span>Loading materials…</span>;
  const total = work ? page.work_count : page.total;
  const count = (
    <span className="library-count" aria-live="polite" aria-atomic="true">
      {page.matched === total ? total : `${page.matched} of ${total}`}{" "}
      {work
        ? total === 1
          ? "activity"
          : "activities"
        : total === 1
          ? "item"
          : "items"}
    </span>
  );
  if (!summary?.linked) return <div className="library-sync">{count}</div>;
  const checked = page.work_checked_at
    ? "Checked " +
      new Date(page.work_checked_at).toLocaleString("en-US", {
        month: "short",
        day: "numeric",
        hour: "numeric",
        minute: "2-digit",
        timeZoneName: "short",
      })
    : null;
  const syncedAt = last && new Date(last.created_at);
  const date = syncedAt?.toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year:
      syncedAt.getFullYear() === new Date().getFullYear()
        ? undefined
        : "numeric",
  });
  return (
    <div className="library-sync">
      {count}
      {work ? (
        <span>· {checked ?? "Submissions not checked"}</span>
      ) : !last ? (
        <span>· Canvas not synced</span>
      ) : (
        <span>· Last sync {date}</span>
      )}
    </div>
  );
}
