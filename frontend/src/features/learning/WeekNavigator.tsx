import { ChevronLeft, ChevronRight } from "lucide-react";

function weekRange(start: string) {
  const monday = new Date(start + "T00:00:00");
  const sunday = new Date(monday);
  sunday.setDate(monday.getDate() + 6);
  const year = new Date().getFullYear();
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    year:
      monday.getFullYear() !== sunday.getFullYear()
        ? "2-digit"
        : monday.getFullYear() !== year
          ? "numeric"
          : undefined,
  }).formatRange(monday, sunday);
}

export function WeekNavigator({
  start,
  offset,
  move,
}: {
  start: string;
  offset: number;
  move: (offset: number) => void;
}) {
  return (
    <div className="week-navigation" role="group" aria-label="Week navigation">
      <button
        aria-label="Previous week"
        title="Previous week"
        disabled={offset <= -5200}
        onClick={() => move(offset - 1)}
      >
        <ChevronLeft size={17} />
      </button>
      <strong aria-live="polite" aria-atomic="true">
        <span key={start} className="motion-fade">
          {weekRange(start)}
        </span>
      </strong>
      <button
        aria-label="Next week"
        title="Next week"
        disabled={offset >= 5200}
        onClick={() => move(offset + 1)}
      >
        <ChevronRight size={17} />
      </button>
      <button
        className="week-today"
        aria-label="Back to this week"
        title="Back to this week"
        disabled={offset === 0}
        onClick={() => move(0)}
      >
        Today
      </button>
    </div>
  );
}
