import { useEffect, useState, type FormEvent } from "react";
import {
  api,
  type CanvasCourse,
  type CanvasPreview,
  type CanvasStatus,
  type CanvasSync,
  type Preferences,
  type ProviderResult,
} from "../../shared/api";
import { PageHeading } from "../../shared/ui/PageHeading";

export function SettingsPage({
  onImported,
}: {
  onImported: (id: number) => Promise<void>;
}) {
  const [value, setValue] = useState<Preferences | null>(null);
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
      .settings()
      .then(setValue)
      .catch((issue) => setError((issue as Error).message));
    api
      .canvasStatus()
      .then(setCanvasStatus)
      .catch((issue) => setCanvasError((issue as Error).message));
  }, []);
  const checkCanvas = async () => {
    setCanvasBusy(true);
    setCanvasError("");
    setCanvasPreview(null);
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
    setCanvasBusy(true);
    setCanvasError("");
    try {
      setCanvasSync(
        retry && canvasSync
          ? await api.canvasRetry(canvasLocalCourse, canvasSync.run_id)
          : await api.canvasSync(canvasLocalCourse),
      );
    } catch (issue) {
      setCanvasError((issue as Error).message);
    } finally {
      setCanvasBusy(false);
    }
  };
  const save = async (event: FormEvent) => {
    event.preventDefault();
    if (!value) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      setValue(await api.saveSettings(value));
      setNotice("Preferences saved to PostgreSQL.");
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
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
      <PageHeading
        eyebrow="WORKSPACE / CONFIGURATION"
        title="Settings"
        subtitle="Personal, local-first workspace configuration."
      />
      <div className="notice">
        Canvas uses read-only requests. Configure the HTTPS origin and token in
        the backend's local environment; credentials are never entered or
        displayed in this browser. No real account has been connected in
        development.
      </div>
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
            <h3>Canvas connection</h3>
            <div className="status-row">
              <span>Connection status</span>
              <span className="tag">
                {canvasVerified
                  ? "Verified this session"
                  : canvasStatus?.configured
                    ? "Configured, unverified"
                    : "Not configured"}
              </span>
            </div>
            {canvasStatus?.base_url && <p>Origin: {canvasStatus.base_url}</p>}
            <p>
              Canvas access is limited to student-readable resources. A
              configured token is tested only when you choose to connect.
            </p>
            <button
              disabled={!canvasStatus?.configured || canvasBusy}
              onClick={() => void checkCanvas()}
            >
              {canvasBusy ? "Checking…" : "Test read-only connection"}
            </button>
            {canvasError && (
              <p className="form-error" role="alert">
                {canvasError}
              </p>
            )}
          </section>
          <section className="panel settings-panel">
            <h3>Choose courses to sync</h3>
            {canvasVerified ? (
              canvasCourses.length ? (
                canvasCourses.map((course) => (
                  <div className="canvas-course" key={course.id}>
                    <strong>{course.course_code || course.name}</strong>
                    <span>{course.name}</span>
                    <button
                      disabled={canvasBusy}
                      onClick={() => void previewCanvas(course.id)}
                    >
                      Preview modules
                    </button>
                  </div>
                ))
              ) : (
                <p>No accessible student courses were returned.</p>
              )
            ) : (
              <p>
                Verify the connection to list accessible courses. Preview is
                read only and does not import data.
              </p>
            )}
            {canvasPreview && (
              <div className="canvas-preview">
                <h4>Preview · {canvasPreview.modules.length} modules</h4>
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
                <button
                  disabled={canvasBusy}
                  onClick={() => void importCanvas()}
                >
                  Add this course locally
                </button>
              </div>
            )}
            {canvasLocalCourse && (
              <div className="canvas-sync-actions">
                <p>
                  Linked local course #{canvasLocalCourse}. Sync imports
                  authorized PDF/TXT files and readable Canvas text; unsupported
                  media remains discoverable in Materials.
                </p>
                <button disabled={canvasBusy} onClick={() => void syncCanvas()}>
                  Sync sources
                </button>
                {canvasSync?.status === "partial" && (
                  <button
                    disabled={canvasBusy}
                    onClick={() => void syncCanvas(true)}
                  >
                    Retry failed sources
                  </button>
                )}
                {canvasSync && (
                  <p role="status">
                    Run #{canvasSync.run_id}: {canvasSync.status}.{" "}
                    {canvasSync.resource_count} resources discovered;{" "}
                    {canvasSync.ready_count} ready; {canvasSync.attention_count}{" "}
                    need attention. {canvasSync.errors.join("; ")}
                  </p>
                )}
              </div>
            )}
          </section>
        </div>
        <div>
          <section className="panel settings-panel">
            <h3>AI and transcription</h3>
            <label>
              LLM provider
              <select
                value={provider}
                onChange={(event) => {
                  setProvider(event.target.value);
                  setProviderResult(null);
                }}
              >
                <option value="codex_cli">Codex CLI</option>
                <option value="claude_cli">Claude CLI</option>
                <option value="openai_compatible_api">
                  OpenAI-compatible API
                </option>
              </select>
            </label>
            <button disabled={busy} onClick={() => void check()}>
              Check local availability
            </button>
            {providerResult && (
              <p className="check-result" role="status">
                {providerResult.detail} Inference has not been verified.
              </p>
            )}
            <p className="muted">
              This check never calls a model or sends course data to a provider.
            </p>
            <div className="status-row">
              <span>Transcription</span>
              <span className="tag">Not configured</span>
            </div>
          </section>
          <section className="panel settings-panel">
            <h3>Study preferences</h3>
            {value ? (
              <form onSubmit={(event) => void save(event)}>
                <label>
                  Tutor language
                  <select
                    value={value.tutor_language}
                    onChange={(event) =>
                      setValue({
                        ...value,
                        tutor_language: event.target
                          .value as Preferences["tutor_language"],
                      })
                    }
                  >
                    <option value="zh">
                      Chinese explanation + English terms
                    </option>
                    <option value="en">English</option>
                  </select>
                </label>
                <label>
                  Practice language
                  <select
                    value={value.practice_language}
                    onChange={(event) =>
                      setValue({
                        ...value,
                        practice_language: event.target
                          .value as Preferences["practice_language"],
                      })
                    }
                  >
                    <option value="en">English</option>
                    <option value="zh">Chinese</option>
                  </select>
                </label>
                <label>
                  Default daily study budget (minutes)
                  <input
                    type="number"
                    min="15"
                    max="1440"
                    value={value.daily_budget_minutes}
                    onChange={(event) =>
                      setValue({
                        ...value,
                        daily_budget_minutes: Number(event.target.value),
                      })
                    }
                  />
                </label>
                <button className="primary" disabled={busy}>
                  Save preferences
                </button>
              </form>
            ) : (
              <p>Loading preferences…</p>
            )}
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
