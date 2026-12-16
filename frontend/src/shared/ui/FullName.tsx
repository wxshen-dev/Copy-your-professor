import { useId, useLayoutEffect, useRef, useState } from "react";
import { Info, X } from "lucide-react";

// For the selected name in a constrained header, never one observer per row.
export function FullName({ name }: { name: string }) {
  const id = useId();
  const label = useRef<HTMLElement>(null);
  const [clipped, setClipped] = useState(false);
  useLayoutEffect(() => {
    const text = label.current!;
    const frame = text.parentElement!;
    const measure = () => setClipped(text.scrollWidth > frame.clientWidth);
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(frame);
    return () => observer.disconnect();
  }, [name]);

  return (
    <div className="full-name">
      <strong ref={label} title={name}>
        {name}
      </strong>
      {clipped && (
        <>
          <button type="button" popoverTarget={id} aria-label="Show full name">
            <Info size={15} aria-hidden />
          </button>
          <div id={id} popover="auto" className="name-popover">
            <button
              type="button"
              popoverTarget={id}
              popoverTargetAction="hide"
              aria-label="Close full name"
            >
              <X size={16} aria-hidden />
            </button>
            {name}
          </div>
        </>
      )}
    </div>
  );
}
