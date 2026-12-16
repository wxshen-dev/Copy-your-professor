import { useRef } from "react";
import { ChevronDown, FolderPen, History, Tags } from "lucide-react";
import type { LibraryPage } from "../../shared/api";
import { childPurposeLabel } from "./libraryLabels";

type Props = {
  group: LibraryPage["groups"][number];
  detail: LibraryPage["detail"];
  showAll: boolean;
  choose: (id: LibraryPage["detail"]) => void;
};

export function PurposeDetails({ group, detail, showAll, choose }: Props) {
  return (
    <section
      id={"purpose-" + group.key}
      className="purpose-details motion-rise"
      aria-label="Subcategories"
    >
      {showAll && (
        <button type="button" data-detail={0} onClick={() => choose(0)}>
          All {group.title.toLowerCase()}
        </button>
      )}
      <div className="purpose-options">
        {group.children.map((child) => {
          const label = childPurposeLabel(group.title, child.title);
          return (
            <button
              type="button"
              key={child.id}
              data-detail={child.id}
              title={label}
              aria-pressed={child.id === detail}
              onClick={() => choose(child.id)}
            >
              <strong className="indicator-label">{label}</strong>
              <span>{child.count}</span>
            </button>
          );
        })}
      </div>
    </section>
  );
}

export type CategoryAction = "categories" | "suggest" | "history";

export function CategoryMenu({
  open,
}: {
  open: (action: CategoryAction) => void;
}) {
  const menu = useRef<HTMLDetailsElement>(null);
  function close() {
    const node = menu.current!;
    node.open = false;
    node.querySelector("summary")?.focus();
  }
  function choose(action: CategoryAction) {
    close();
    open(action);
  }
  return (
    <details
      ref={menu}
      className="category-menu"
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget))
          event.currentTarget.open = false;
      }}
      onKeyDown={(event) => {
        if (event.key === "Escape") close();
      }}
    >
      <summary>
        Manage <ChevronDown size={14} aria-hidden />
      </summary>
      <div className="motion-rise">
        <button onClick={() => choose("categories")}>
          <FolderPen size={15} />
          Edit subcategories
        </button>
        <button onClick={() => choose("suggest")}>
          <Tags size={15} />
          Get AI suggestions
        </button>
        <button onClick={() => choose("history")}>
          <History size={15} />
          History &amp; undo
        </button>
      </div>
    </details>
  );
}
