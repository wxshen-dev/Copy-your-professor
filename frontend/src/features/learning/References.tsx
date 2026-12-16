import { useEffect, useState } from "react";
import {
  Download,
  ExternalLink,
  FileText,
  Sparkles,
  Link2,
  MessageSquareText,
  Headphones,
} from "lucide-react";
import {
  referenceApi,
  type ReferencePack,
  type ReferenceItem,
} from "../../shared/api/references";
import { OpenLocalOriginal } from "./LocalOriginal";
import { safeExternalUrl } from "./externalUrl";
import "./references.css";

function Item({ item, course }: { item: ReferenceItem; course: number }) {
  const html = item.kind === "canvas_html",
    lecture = item.kind === "lecture_transcript";
  const Icon = html ? MessageSquareText : lecture ? Headphones : FileText;
  const status = item.local_match
    ? "Text match"
    : item.attached
      ? "Attached"
      : "AI suggestion";
  const file = item.material_id;
  const pages =
    item.kind === "pdf"
      ? [
          ...new Set([
            ...(item.page ? [item.page] : []),
            ...item.related_pages,
          ]),
        ].sort((a, b) => a - b)
      : [];
  return (
    <div className="ref-item">
      <Icon size={18} aria-hidden />
      <div>
        <div className="ref-row">
          <strong>{item.title}</strong>
          {html || lecture ? (
            <a
              className="link-button"
              href={`/materials?course=${course}&material=${file}${item.passage_id ? "&passage=" + item.passage_id : ""}`}
              target="_blank"
              rel="noreferrer"
            >
              Open source <ExternalLink size={13} />
            </a>
          ) : (
            <OpenLocalOriginal
              courseId={course}
              materialId={file}
              extension={item.kind}
            />
          )}
        </div>
        <p>
          <span>{status}</span> · {item.reason}
        </p>
        {pages.length > 0 && (
          <p className="ref-pages">
            {pages.length === 1 ? "Suggested page" : "Suggested pages"}{" "}
            {pages.join(", ")}
          </p>
        )}
      </div>
    </div>
  );
}

export function References({
  course,
  material,
  title,
}: {
  course: number;
  material: number;
  title: string;
}) {
  const [pack, setPack] = useState<ReferencePack | null>(null);
  const [enabled, setEnabled] = useState(false);
  const [restricted, setRestricted] = useState(false);
  const [policy, setPolicy] = useState<string | null>(null);
  const [mode, setMode] = useState<
    "loading" | "consent" | "running" | "ready" | "error"
  >("loading");
  const [error, setError] = useState("");
  const [downloading, setDownloading] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    referenceApi
      .saved(course, material, controller.signal)
      .then((data) => {
        if (controller.signal.aborted) return;
        setPack(data.pack);
        setEnabled(data.enabled);
        setRestricted(data.restricted);
        setPolicy(data.policy_excerpt);
        setMode(data.pack ? "ready" : "consent");
      })
      .catch((e) => {
        if (!controller.signal.aborted) {
          setError(e.message);
          setMode("error");
        }
      });
    return () => controller.abort();
  }, [course, material]);
  async function find() {
    setError("");
    setMode("running");
    try {
      setPack(await referenceApi.find(course, material));
      setMode("ready");
    } catch (e) {
      setError((e as Error).message);
      setMode(pack ? "ready" : "consent");
    }
  }
  async function download() {
    setDownloading(true);
    setError("");
    try {
      await referenceApi.download(course, material, title);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setDownloading(false);
    }
  }
  const total = pack ? pack.items.length + pack.links.length : 0;
  return (
    <section className="reference-pane" aria-label="Assignment references">
      <div className="ref-row ref-top">
        <h3>References</h3>
        {(mode === "ready" || mode === "consent") && (
          <div className="ref-buttons">
            {enabled && mode === "ready" && (
              <button
                className="link-button"
                onClick={() => {
                  setError("");
                  setMode("consent");
                }}
              >
                Refresh
              </button>
            )}
            <button
              className={pack ? "link-button primary" : "link-button"}
              disabled={downloading}
              onClick={download}
              title="Assignment instructions, available rubric and local files"
            >
              <Download size={14} />
              {downloading
                ? "Preparing…"
                : pack
                  ? "Download ZIP"
                  : "Assignment ZIP"}
            </button>
          </div>
        )}
      </div>
      <div className="ref-list" tabIndex={0}>
        {error && <p role="alert">{error}</p>}
        {mode === "loading" && <p role="status">Checking saved references…</p>}
        {mode === "running" && (
          <p role="status">Finding course references with Codex…</p>
        )}
        {mode === "consent" && restricted && (
          <p>
            AI use is restricted for this assignment. The ZIP includes the
            instructions, available grading criteria and linked local files.
          </p>
        )}
        {mode === "consent" && !enabled && !restricted && (
          <p>
            To search with Codex, set CODEX_REFERENCES_ENABLED=true in the local
            .env file and restart the backend.
          </p>
        )}
        {mode === "consent" && enabled && (
          <div className="ref-confirm">
            <p>
              The assignment ZIP includes instructions, available grading
              criteria and linked local files. Search to add related course
              materials.
            </p>
            <p>
              One Codex search uses your ChatGPT account and sends the
              assignment instructions, course material titles and short excerpts
              to OpenAI. Continue only if your course allows it.
            </p>
            {policy && <p>From the instructions · {policy}</p>}
            <div className="ref-buttons">
              <button className="link-button primary" onClick={find}>
                <Sparkles size={15} />
                Find with Codex
              </button>
              {pack && (
                <button
                  className="link-button"
                  onClick={() => setMode("ready")}
                >
                  Cancel
                </button>
              )}
            </div>
          </div>
        )}
        {mode === "ready" && pack && (
          <>
            {pack.outdated && (
              <p role="status">
                Some sources changed.
                {enabled && " Refresh to check for replacements."}
              </p>
            )}
            {pack.limited && <p>Searched the 150 highest-ranked candidates.</p>}
            {!total && !pack.unmatched_titles.length && (
              <p>
                No additional sources found. The assignment ZIP is available.
              </p>
            )}
            {pack.items.map((item) => (
              <Item key={item.material_id} item={item} course={course} />
            ))}
            {pack.links.map((value) => {
              const href = safeExternalUrl(value);
              return href ? (
                <a
                  className="ref-item"
                  key={value}
                  href={href}
                  target="_blank"
                  rel="noreferrer"
                >
                  <Link2 size={18} />
                  <div>
                    <strong>
                      {new URL(href).hostname} <ExternalLink size={13} />
                    </strong>
                    <p>
                      Linked in instructions ·{" "}
                      {new URL(href).pathname
                        .split("/")
                        .filter(Boolean)
                        .pop()
                        ?.replaceAll("-", " ")}
                    </p>
                  </div>
                </a>
              ) : null;
            })}
            {pack.unmatched_titles.map((name) => (
              <div key={name} className="ref-item">
                <FileText size={18} aria-hidden />
                <div>
                  <strong>{name}</strong>
                  <p>
                    {/\bcase study\b/i.test(title) && title.endsWith(name)
                      ? "Assigned case study"
                      : "Reference from the assignment instructions"}
                  </p>
                </div>
              </div>
            ))}
          </>
        )}
      </div>
    </section>
  );
}
