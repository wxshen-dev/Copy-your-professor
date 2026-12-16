import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { Folder, Plus, X, Pencil, LockKeyhole } from "lucide-react";
import {
  api,
  type Category,
  type Catalog,
  type LibrarySource,
} from "../../shared/api";
import { dismiss } from "../../shared/ui/dismiss";
import { AnalyzeCategories, CategoryReview } from "./CategoryReview";

import type { CategoryAction } from "./PurposeDetails";

export type CategoryPanel = CategoryAction | "assign" | "review";
const titles = {
  categories: "Edit subcategories",
  suggest: "Get AI suggestions",
  history: "History & undo",
  assign: "Change category",
  review: "Review suggestions",
};
type Props = {
  courseId: number;
  panel: CategoryPanel;
  source: LibrarySource | null;
  onUpdate: (assigned?: boolean) => void;
  onClose: () => void;
};

export function CategoryDialog({
  courseId,
  panel,
  source: currentSource,
  onUpdate,
  onClose,
}: Props) {
  // Freeze the selected item while creating the first category changes the directory.
  const [source] = useState(currentSource);
  const modal = useRef<HTMLDialogElement>(null);
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [screen, setScreen] = useState<CategoryPanel>(panel);
  const [revision, setRevision] = useState(0);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState("");
  const [editing, setEditing] = useState<Category | "new" | null>(null);
  const [choice, setChoice] = useState(
    String(source?.purpose_id ?? source?.family_only ?? ""),
  );
  const [locked, setLocked] = useState(true);
  const assigning = panel === "assign";
  const close = () => dismiss(modal.current, onClose);
  useLayoutEffect(() => {
    const el = modal.current!;
    el.showModal();
    return () => el.close();
  }, []);
  useEffect(() => {
    const ctl = new AbortController();
    api
      .categoryCatalog(courseId, ctl.signal)
      .then((c) => {
        if (ctl.signal.aborted) return;
        setCatalog(c);
      })
      .catch((e) => {
        if (!ctl.signal.aborted) setError(e.message);
      });
    return () => ctl.abort();
  }, [revision, courseId]);
  async function run(label: string, task: () => Promise<void>) {
    if (busy) return;
    setError("");
    setNotice("");
    setBusy(label);
    try {
      await task();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy("");
    }
  }
  function save(form: FormData) {
    const family = (form.get("family") || null) as Category["family"];
    void run("Saving…", async () => {
      const saved = await api.saveCategory(
        courseId,
        {
          name: String(form.get("name")),
          definition: String(form.get("definition")),
          family,
        },
        editing && editing !== "new" ? editing.id : undefined,
      );
      if (assigning) setChoice(String(saved.id));
      setEditing(null);
      setRevision((n) => n + 1);
      onUpdate();
      setNotice("Category saved.");
    });
  }
  const title = editing
    ? editing === "new"
      ? "New subcategory"
      : "Edit subcategory"
    : titles[screen];
  return (
    <dialog
      ref={modal}
      className="panel organize-dialog"
      aria-label={title}
      onCancel={(e) => {
        e.preventDefault();
        if (!busy) close();
      }}
    >
      <header>
        <h2>{title}</h2>
        <button disabled={!!busy} aria-label="Close" onClick={close}>
          <X size={17} />
        </button>
      </header>
      {error && (
        <p className="organize-note" role="alert">
          {error}
        </p>
      )}
      {(busy || notice) && (
        <p role="status" className="organize-note">
          {busy || notice}
        </p>
      )}
      {!catalog && !error && <p role="status">Loading categories…</p>}
      {catalog && (
        <div className="organize-scroll motion-fade" key={screen}>
          {editing ? (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                save(new FormData(e.currentTarget));
              }}
            >
              <label>
                Subcategory name
                <input
                  name="name"
                  autoFocus
                  required
                  maxLength={80}
                  defaultValue={editing === "new" ? "" : editing.name}
                />
              </label>
              <label>
                Parent group
                <select
                  name="family"
                  defaultValue={editing === "new" ? "" : (editing.family ?? "")}
                >
                  <option value="">Keep each item in its own group</option>
                  {Object.entries(catalog.families).map(([key, label]) => (
                    <option value={key} key={key}>
                      {label}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                What belongs in this subcategory?
                <textarea
                  name="definition"
                  required
                  maxLength={400}
                  rows={3}
                  defaultValue={editing === "new" ? "" : editing.definition}
                />
              </label>
              {editing !== "new" && (
                <p className="edit-scope">
                  Changes apply to every item in this subcategory.
                </p>
              )}
              <div className="organize-actions">
                <button type="button" onClick={() => setEditing(null)}>
                  Cancel
                </button>
                <button className="primary" disabled={!!busy}>
                  Save category
                </button>
              </div>
            </form>
          ) : assigning && source?.source_key ? (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                void run("Saving…", async () => {
                  await api.assignCategory(
                    courseId,
                    source.source_key!,
                    Number(choice) || null,
                    Object.hasOwn(catalog.families, choice)
                      ? (choice as Category["family"])
                      : null,
                    locked,
                  );
                  onUpdate(true);
                  close();
                });
              }}
            >
              <h3>{source.title}</h3>
              <label>
                Category for this item
                <select
                  value={choice}
                  onChange={(e) => setChoice(e.target.value)}
                >
                  <option value="">
                    Use the original activity or file type
                  </option>
                  <optgroup label="Main groups">
                    {Object.entries(catalog.families).map(([key, label]) => (
                      <option value={key} key={key}>
                        {label}
                      </option>
                    ))}
                  </optgroup>
                  {!!catalog.categories.length && (
                    <optgroup label="Course subcategories">
                      {catalog.categories.map((c) => (
                        <option value={c.id} key={c.id}>
                          {c.family && catalog.families[c.family] + " / "}
                          {c.name}
                        </option>
                      ))}
                    </optgroup>
                  )}
                </select>
              </label>
              <label className="organize-check">
                <input
                  type="checkbox"
                  checked={locked}
                  onChange={(e) => setLocked(e.target.checked)}
                />
                <LockKeyhole size={14} />
                Keep my choice when AI suggests changes
              </label>
              <div className="organize-actions">
                <button type="button" onClick={() => setEditing("new")}>
                  <Plus size={14} />
                  New subcategory
                </button>
                <button className="primary" disabled={!!busy}>
                  Save choice
                </button>
              </div>
            </form>
          ) : screen === "categories" ? (
            <>
              <div className="category-intro">
                <p>To move one item, select its category beside the preview.</p>
                <button className="primary" onClick={() => setEditing("new")}>
                  <Plus size={14} />
                  New subcategory
                </button>
              </div>
              {!catalog.categories.length && (
                <p>No custom subcategories yet.</p>
              )}
              {catalog.categories.map((c) => (
                <button
                  key={c.id}
                  className="category-edit-row"
                  onClick={() => setEditing(c)}
                  aria-label={"Edit " + c.name}
                >
                  <Folder size={17} />
                  <span title={c.name}>
                    <strong>{c.name}</strong>
                    <small>
                      {c.family
                        ? catalog.families[c.family]
                        : "Multiple groups"}
                    </small>
                  </span>
                  <Pencil size={14} />
                </button>
              ))}
            </>
          ) : screen === "suggest" ? (
            <AnalyzeCategories
              catalog={catalog}
              busy={!!busy}
              run={(input) =>
                void run("Preparing suggestions…", async () => {
                  const result = await api.analyzeCategories(courseId, input);
                  setNotice(
                    result.checked +
                      " reviewed · " +
                      result.proposed +
                      " new suggestions. Your categories are unchanged.",
                  );
                  if (result.proposed) {
                    setScreen("review");
                    onUpdate();
                  }
                  setRevision((n) => n + 1);
                })
              }
            />
          ) : (
            <CategoryReview
              families={catalog.families}
              courseId={courseId}
              pending={screen === "review"}
              revision={revision}
              busy={!!busy}
              decide={(ids, action) =>
                void run("Saving…", async () => {
                  const result = await api.decideCategories(
                    courseId,
                    ids,
                    action,
                  );
                  setNotice(
                    result.changed +
                      " " +
                      (result.changed === 1 ? "item" : "items") +
                      " " +
                      {
                        undo: "restored",
                        dismiss: "dismissed",
                        accept: "applied",
                      }[action] +
                      ".",
                  );
                  setRevision((n) => n + 1);
                  onUpdate();
                })
              }
            />
          )}
        </div>
      )}
    </dialog>
  );
}
