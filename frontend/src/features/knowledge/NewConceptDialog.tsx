import {
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type FormEvent,
} from "react";
import { Link } from "react-router";
import { api, type MaterialPage, type PassagePage } from "../../shared/api";
import { Locator } from "../../shared/ui/Locator";
import { dismiss } from "../../shared/ui/dismiss";
import { FullName } from "../../shared/ui/FullName";
import "./new-concept.css";

type Props = {
  courseId: number;
  onClose: () => void;
  onSaved: (id: number) => void;
};

export function NewConceptDialog({ courseId, onClose, onSaved }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);
  const [files, setFiles] = useState<MaterialPage | null>(null);
  const [material, setMaterial] = useState<number | null>(null);
  const [part, setPart] = useState(0);
  const [page, setPage] = useState<PassagePage | null>(null);
  const [chosen, setChosen] = useState<number | null>(null);
  const [title, setTitle] = useState("");
  const [summary, setSummary] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  useLayoutEffect(() => {
    const el = dialog.current!;
    el.showModal();
    return () => el.close();
  }, []);
  useEffect(() => {
    let live = true;
    setError("");
    setFiles(null);
    const timer = setTimeout(
      () => {
        api
          .materials(courseId, search.trim(), "ready", offset)
          .then((result) => {
            if (live) setFiles(result);
          })
          .catch((e) => {
            if (live) setError(e.message);
          });
      },
      search ? 250 : 0,
    );
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [courseId, search, offset]);
  useEffect(() => {
    if (!material) return;
    let live = true;
    setError("");
    setPage(null);
    setChosen(null);
    api
      .passages(courseId, material, part)
      .then((result) => {
        if (live) setPage(result);
      })
      .catch((e) => {
        if (live) setError(e.message);
      });
    return () => {
      live = false;
    };
  }, [courseId, material, part]);
  function reset() {
    setChosen(null);
    setPart(0);
    setPage(null);
    setMaterial(null);
    setError("");
  }
  async function save(e: FormEvent) {
    e.preventDefault();
    if (!chosen || saving) return;
    setSaving(true);
    setError("");
    try {
      const concept = await api.createConcept(courseId, {
        title,
        summary,
        source_passage_id: chosen,
      });
      dismiss(dialog.current, () => onSaved(concept.id));
    } catch (e) {
      setError((e as Error).message);
      setSaving(false);
    }
  }
  const file = files?.items.find((x) => x.id === material);
  const current = material ? page : files;
  return (
    <dialog
      className="new-concept panel"
      aria-labelledby="new-title"
      ref={dialog}
      onCancel={(e) => {
        e.preventDefault();
        if (!saving) dismiss(dialog.current, onClose);
      }}
    >
      <form onSubmit={save}>
        <h2 id="new-title">Add concept</h2>
        <fieldset disabled={saving}>
          <label>
            Concept name
            <input
              required
              maxLength={240}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          </label>
          <label>
            In your own words
            <textarea
              required
              rows={3}
              maxLength={4000}
              value={summary}
              onChange={(e) => setSummary(e.target.value)}
            />
          </label>
          {file ? (
            <div className="citation-heading">
              <button type="button" onClick={reset}>
                Change file
              </button>
              <FullName name={file.title} />
            </div>
          ) : (
            <label>
              Find a course material
              <input
                placeholder="Search by title or module"
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setOffset(0);
                }}
              />
            </label>
          )}
          <p>
            {file
              ? "Select the text that supports this concept."
              : "Choose a material to cite."}
          </p>
          <div
            className="citation-list"
            key={material ? material + "-" + part : "files-" + offset}
          >
            {!current && !error && <p role="status">Loading…</p>}
            {!material &&
              files?.items.map((f) => (
                <button
                  type="button"
                  key={f.id}
                  className="citation-file"
                  title={f.title}
                  onClick={() => setMaterial(f.id)}
                >
                  <span className="indicator-label">{f.title}</span>
                </button>
              ))}
            {file &&
              page?.items.map((p) => (
                <button
                  type="button"
                  key={p.id}
                  aria-pressed={chosen === p.id}
                  onClick={() => setChosen(p.id)}
                >
                  <Locator kind={p.locator_kind} index={p.locator_index} />
                  {p.text}
                </button>
              ))}
            {current && !current.total && (
              <p>
                {file ? (
                  "No text available. Choose another file."
                ) : search ? (
                  "No matching materials."
                ) : (
                  <>
                    Add a readable file in{" "}
                    <Link to="/materials">Materials</Link> first.
                  </>
                )}
              </p>
            )}
          </div>
          {current && current.total > current.limit && (
            <div className="citation-pages">
              <button
                type="button"
                disabled={!current.offset}
                onClick={() =>
                  material
                    ? setPart(part - current.limit)
                    : setOffset(offset - current.limit)
                }
              >
                Previous
              </button>
              <span>
                {current.offset + 1}–{current.offset + current.items.length} of{" "}
                {current.total}
              </span>
              <button
                type="button"
                disabled={current.offset + current.limit >= current.total}
                onClick={() =>
                  material
                    ? setPart(part + current.limit)
                    : setOffset(offset + current.limit)
                }
              >
                Next
              </button>
            </div>
          )}
        </fieldset>
        {error && <p role="alert">{error}</p>}
        <div className="dialog-actions">
          <button
            type="button"
            disabled={saving}
            onClick={() => dismiss(dialog.current, onClose)}
          >
            Cancel
          </button>
          <button
            className="primary"
            disabled={saving || !chosen || !title.trim() || !summary.trim()}
          >
            {saving ? "Saving…" : "Save concept"}
          </button>
        </div>
      </form>
    </dialog>
  );
}
