import { useEffect, useState } from "react";
import {
  api,
  type CanvasCourse,
  type CanvasPreview,
  type CanvasStatus,
  type CanvasSync,
  type ProviderResult,
} from "../../shared/api";
import { Link } from "react-router";
import { PageHeading } from "../../shared/ui/PageHeading";

export function SettingsPage({
  onImported,
}: {
  onImported: (id: number) => Promise<void>;
}) {
  const [canvasStatus, setCanvasStatus] = useState<CanvasStatus | null>(null);
  const [canvasCourses, setCanvasCourses] = useState<CanvasCourse[]>([]);
  const [canvasPreview, setCanvasPreview] = useState<CanvasPreview | null>(
    null,
  );
  const [canvasBusy, setCanvasBusy] = useState(false);
  const [canvasError, setCanvasError] = useState("");
  const [canvasVerified, setCanvasVerified] = useState(false);
  const [canvasLocalCourse, setCanvasLocalCourse] = useState<number | null>(
    null,
  );
  const [canvasSync, setCanvasSync] = useState<CanvasSync | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [provider, setProvider] = useState("codex_cli");
  const [providerResult, setProviderResult] = useState<ProviderResult | null>(
    null,
  );
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    api
      .canvasStatus()
      .then(setCanvasStatus)
      .catch((issue) => setCanvasError((issue as Error).message));
  }, []);
  const resetCanvasSelection = () => {
    setCanvasPreview(null);
    setCanvasLocalCourse(null);
    setCanvasSync(null);
    setNotice("");
  };
  const checkCanvas = async () => {
    setCanvasBusy(true);
    setCanvasError("");
    resetCanvasSelection();
    try {
      const result = await api.canvasTest();
      setCanvasCourses(result.items);
      setCanvasVerified(result.connected);
    } catch (issue) {
      setCanvasVerified(false);
      setCanvasError((issue as Error).message);
    } finally {
      setCanvasBusy(false);
    }
  };
  const previewCanvas = async (id: number) => {
    resetCanvasSelection();
    setCanvasBusy(true);
    setCanvasError("");
    try {
      setCanvasPreview(await api.canvasPreview(id));
    } catch (issue) {
      setCanvasError((issue as Error).message);
    } finally {
      setCanvasBusy(false);
    }
  };
  const importCanvas = async () => {
    if (!canvasPreview) return;
    setCanvasBusy(true);
    setCanvasError("");
    try {
      const result = await api.canvasImport(canvasPreview.external_course_id);
      setCanvasLocalCourse(result.course_id);
      await onImported(result.course_id);
      setNotice(
        result.created
          ? "Canvas course added to the local workspace. No resources have been synced yet."
          : "Existing local Canvas course selected.",
      );
    } catch (issue) {
      setCanvasError((issue as Error).message);
    } finally {
      setCanvasBusy(false);
    }
  };
  const syncCanvas = async (retry = false) => {
    if (!canvasLocalCourse) return;
    setNotice("");
    setCanvasSync(null);
    setCanvasBusy(true);
    setCanvasError("");
    try {
      setCanvasSync(
        retry && canvasSync
          ? await api.canvasRetry(canvasLocalCourse, canvasSync.run_id)
          : await api.canvasSync(canvasLocalCourse),
      );
    } catch {
      setCanvasError(
        "Couldn’t sync materials. Check your Canvas connection and try again.",
      );
    } finally {
      setCanvasBusy(false);
    }
  };
  const check = async () => {
    setBusy(true);
    setError("");
    setProviderResult(null);
    try {
      setProviderResult(await api.checkProvider(provider));
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <>
      <PageHeading title="Settings" />
      {error && (
        <div className="error-banner" role="alert">
          {error}
        </div>
      )}
      {notice && (
        <div className="success-banner" role="status">
          {notice}
        </div>
      )}
      <div className="settings-grid">
        <div>
          <section className="panel settings-panel">
            <div className="status-row">
              <h3>Canvas connection</h3>
              <span className="tag">
                {canvasVerified
                  ? "Verified this session"
                  : canvasStatus?.configured
                    ? "Configured, unverified"
                    : "Not configured"}
              </span>
            </div>
            {canvasStatus?.base_url && <p>{canvasStatus.base_url}</p>}
            <button
              className="primary"
              disabled={!canvasStatus?.configured || canvasBusy}
              onClick={() => void checkCanvas()}
            >
              Test read-only connection
            </button>
            {canvasBusy && <p role="status">Checking Canvas…</p>}
            {canvasError && (
              <p className="form-error" role="alert">
                {canvasError}
              </p>
            )}
          </section>
          {canvasVerified && (
            <section className="panel settings-panel">
              <h3>Choose a course</h3>
              {canvasCourses.length ? (
                <div className="canvas-choices">
                  {canvasCourses.map((course) => (
                    <div className="canvas-course" key={course.id}>
                      <div>
                        <strong>{course.name}</strong>
                        {course.course_code &&
                          course.course_code !== course.name && (
                            <span>{course.course_code}</span>
                          )}
                      </div>
                      <button
                        disabled={canvasBusy}
                        onClick={() => void previewCanvas(course.id)}
                      >
                        Preview modules
                      </button>
                    </div>
                  ))}
                </div>
              ) : (
                <p>No accessible student courses were returned.</p>
              )}
              {canvasPreview && (
                <div className="canvas-preview">
                  <h4>Preview · {canvasPreview.modules.length} modules</h4>
                  <p>
                    {
                      canvasCourses.find(
                        (c) => c.id === canvasPreview.external_course_id,
                      )?.name
                    }
                  </p>
                  {canvasPreview.modules.map((module) => (
                    <div key={module.id}>
                      <strong>{module.name}</strong>
                      <span>{module.items.length} items</span>
                      {module.items.map((item) => (
                        <small key={item.id}>
                          {item.type}: {item.title}
                        </small>
                      ))}
                    </div>
                  ))}
                </div>
              )}
              {canvasPreview && !canvasLocalCourse && (
                <button
                  disabled={canvasBusy}
                  onClick={() => void importCanvas()}
                >
                  Add this course locally
                </button>
              )}
              {canvasLocalCourse && (
                <div className="canvas-sync-actions">
                  {!canvasSync && (
                    <p>
                      Sync materials and submission status. Your submitted files
                      stay in Canvas.
                    </p>
                  )}
                  {canvasSync && !canvasSync.sync_failed ? (
                    <p role="status">
                      {canvasSync.resource_count} course items checked.{" "}
                      <Link to="/materials">Open Materials</Link>
                    </p>
                  ) : (
                    <button
                      disabled={canvasBusy}
                      onClick={() => void syncCanvas(!!canvasSync?.sync_failed)}
                    >
                      {canvasSync?.sync_failed ? "Retry sync" : "Sync sources"}
                    </button>
                  )}
                  {canvasSync?.sync_failed && (
                    <p role="alert">Canvas couldn’t finish syncing.</p>
                  )}
                </div>
              )}
            </section>
          )}
        </div>
        <div>
          <section className="panel settings-panel">
            <h3>Local AI tools</h3>
            <div className="tool-check">
              <select
                aria-label="Tool to check"
                value={provider}
                onChange={(event) => {
                  setProvider(event.target.value);
                  setProviderResult(null);
                }}
              >
                <option value="codex_cli">Codex CLI</option>
                <option value="claude_cli">Claude CLI</option>
              </select>
              <button disabled={busy} onClick={() => void check()}>
                Check local availability
              </button>
            </div>
            {providerResult && (
              <p className="check-result" role="status">
                {providerResult.detail} Inference has not been verified.
              </p>
            )}
            <p className="muted">
              This check never calls a model or sends course data to a provider.
            </p>
          </section>
          <section className="panel settings-panel">
            <h3>Data policy</h3>
            <p>
              Canvas access is read only. Original course files and study
              history remain local unless you explicitly authorize a provider to
              receive course excerpts.
            </p>
          </section>
        </div>
      </div>
    </>
  );
}
