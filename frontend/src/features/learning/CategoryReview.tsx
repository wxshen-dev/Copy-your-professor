import { useEffect, useState } from "react";
import { ArrowRight, Undo2 } from "lucide-react";
import {
  api,
  type CategoryReview as Page,
  type Decision,
  type Catalog,
  type RunCategories,
} from "../../shared/api";

const pageSize = 12;
const providers = { codex_cli: "Codex CLI", claude_cli: "Claude CLI" };
const outcomes = {
  accepted: "Applied",
  dismissed: "Dismissed",
  superseded: "Outdated",
  undone: "Undone",
  unchanged: "Unchanged",
  pending: "Suggested",
};

export function AnalyzeCategories({
  catalog,
  run,
  busy,
}: {
  catalog: Catalog;
  run: (data: RunCategories) => void;
  busy: boolean;
}) {
  const [provider, setProvider] = useState(catalog.providers[0]);
  const [all, setAll] = useState(false);
  const [model, setModel] = useState("");
  const [consent, setConsent] = useState(false);
  const count = all ? catalog.unlocked : catalog.eligible;
  return (
    <form
      className="organize-analysis"
      onSubmit={(e) => {
        e.preventDefault();
        if (consent && provider)
          run({
            provider,
            model,
            mode: all ? "all" : "changes",
            consent: true,
          });
      }}
    >
      <p>
        {catalog.eligible
          ? `${catalog.eligible} new or changed items. `
          : "No new or changed items. "}
        You choose which suggestions to apply. Locked items and classroom
        transcripts are excluded.
      </p>
      {!catalog.providers.length ? (
        <p className="organize-note">
          AI suggestions are off. To use them, enable cloud inference in local
          settings and install a supported CLI. You can still organize materials
          manually.
        </p>
      ) : !catalog.unlocked ? (
        <p className="organize-note">
          There are no unlocked materials to sort.
        </p>
      ) : (
        <fieldset disabled={busy}>
          <div className="organize-grid">
            <label>
              Review scope
              <select
                value={all ? "all" : "changes"}
                onChange={(e) => {
                  setAll(e.target.value === "all");
                  setConsent(false);
                }}
              >
                <option value="changes">
                  New or changed ({catalog.eligible})
                </option>
                <option value="all">
                  Revisit all unlocked ({catalog.unlocked})
                </option>
              </select>
            </label>
            <label>
              Provider
              <select
                value={provider}
                onChange={(e) => {
                  setProvider(e.target.value as RunCategories["provider"]);
                  setConsent(false);
                }}
              >
                {catalog.providers.map((p) => (
                  <option key={p} value={p}>
                    {providers[p]}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <label>
            Model ID (optional)
            <input
              value={model}
              onChange={(e) => {
                setModel(e.target.value);
                setConsent(false);
              }}
              maxLength={100}
              placeholder="Use CLI default"
            />
          </label>
          <label className="organize-check">
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
            />
            I authorize {providers[provider]} to send this course’s outline,
            titles, category examples and short source excerpts to the provider
            for this run. Usage may cost money.
          </label>
          <div className="organize-actions">
            <button
              className="primary"
              disabled={!consent || !count || count > 500}
            >
              Generate suggestions ({count})
            </button>
          </div>
          {count > 500 && (
            <p role="alert">
              A review can include up to 500 materials. Choose a smaller scope.
            </p>
          )}
        </fieldset>
      )}
    </form>
  );
}

export function CategoryReview({
  families,
  courseId,
  pending,
  revision,
  busy,
  decide,
}: {
  families: Catalog["families"];
  courseId: number;
  pending: boolean;
  revision: number;
  busy: boolean;
  decide: (ids: number[], action: Decision) => void;
}) {
  const [offset, setOffset] = useState(0);
  const [page, setPage] = useState<Page | null>(null);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState<number[]>([]);
  useEffect(() => {
    const ctl = new AbortController();
    setPage(null);
    setSelected([]);
    api
      .categoryReview(courseId, pending, offset, pageSize, ctl.signal)
      .then((result) => {
        if (ctl.signal.aborted) return;
        if (offset && offset >= result.total)
          setOffset(Math.max(0, offset - pageSize));
        else setPage(result);
      })
      .catch((e) => {
        if (!ctl.signal.aborted) setError(e.message);
      });
    return () => ctl.abort();
  }, [courseId, pending, offset, revision]);
  if (error) return <p role="alert">{error}</p>;
  if (!page) return <p role="status">Loading review…</p>;
  if (!page.total)
    return (
      <p>
        {pending ? "No suggestions to review." : "No category changes yet."}
      </p>
    );
  const choices = page.items
    .filter((r) => pending || r.can_undo)
    .map((r) => r.id);
  const all = choices.length > 0 && selected.length === choices.length;
  return (
    <div className="category-review">
      {!!choices.length && (
        <div className="review-tools">
          <label className="organize-check">
            <input
              type="checkbox"
              disabled={busy}
              checked={all}
              onChange={() => setSelected(all ? [] : choices)}
            />
            Select page
          </label>
          {pending && (
            <button
              disabled={!selected.length || busy}
              onClick={() => decide(selected, "dismiss")}
            >
              Dismiss
            </button>
          )}
          <button
            className="primary"
            disabled={!selected.length || busy}
            onClick={() => decide(selected, pending ? "accept" : "undo")}
          >
            {!pending && <Undo2 size={14} />}
            {pending ? "Apply" : "Undo"} ({selected.length})
          </button>
        </div>
      )}
      <div className="review-list">
        {page.items.map((row) => (
          <label className="review-entry" key={row.id}>
            {(pending || row.can_undo) && (
              <input
                type="checkbox"
                disabled={busy}
                checked={selected.includes(row.id)}
                onChange={(e) =>
                  setSelected(
                    e.target.checked
                      ? [...selected, row.id]
                      : selected.filter((i) => i !== row.id),
                  )
                }
              />
            )}
            <span className="review-copy">
              <span className="review-line">
                <strong title={row.title}>{row.title}</strong>
                <span className="review-change">
                  {(row.before || row.before_family) && (
                    <>
                      {row.before ?? families[row.before_family!]}{" "}
                      <ArrowRight size={13} />
                    </>
                  )}
                  <b>
                    {[row.after_family && families[row.after_family], row.after]
                      .filter(Boolean)
                      .join(" / ") || "Automatic"}
                  </b>
                </span>
              </span>
              <span className="review-line">
                <span>{row.reason}</span>
                <small
                  title={[row.model, row.prompt_version]
                    .filter(Boolean)
                    .join(" / ")}
                >
                  {outcomes[row.state]} {" / "}
                  {row.provider === "user"
                    ? "Manual"
                    : providers[row.provider as keyof typeof providers]}{" "}
                  {" / "}
                  {new Date(row.created_at).toLocaleDateString()}
                </small>
              </span>
              {pending && row.definition && <small>{row.definition}</small>}
            </span>
          </label>
        ))}
      </div>
      {page.total > pageSize && (
        <div className="library-pages">
          <button
            disabled={!offset}
            onClick={() => setOffset(offset - pageSize)}
          >
            Previous
          </button>
          <span>
            {offset + 1}–{offset + page.items.length} of {page.total}
          </span>
          <button
            disabled={offset + pageSize >= page.total}
            onClick={() => setOffset(offset + pageSize)}
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
