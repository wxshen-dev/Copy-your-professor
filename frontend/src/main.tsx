import React, { useEffect, useState } from "react";
import {
  NavLink,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router";
import {
  BookOpen,
  ClipboardCheck,
  FileText,
  Folder,
  Home,
  Lightbulb,
  Mic,
  Network,
  NotebookTabs,
  PanelLeft,
  Sun,
  Target,
} from "lucide-react";
import { api, type CanvasCourse, type CanvasPreview, type CanvasStatus, type CanvasSync, type Course, type Preferences, type ProviderResult, type TodayTasks } from "./api";
import { MaterialsPage, StudyPage } from "./LearningPages";
import { KnowledgeGraphPage } from "./KnowledgeGraphPage";
import { LensPage } from "./LensPage";
import { LiveClassroomPage } from "./LiveClassroomPage";
import "./style.css";

const groups = [
  {
    label: "WORKSPACE",
    entries: [
      { title: "Today", href: "/", icon: Home },
      { title: "Courses", href: "/courses", icon: PanelLeft },
    ],
  },
  {
    label: "COURSE",
    entries: [
      { title: "Overview", href: "/overview", icon: PanelLeft },
      { title: "Materials", href: "/materials", icon: Folder },
      { title: "Professor Lens", href: "/lens", icon: Target },
      { title: "Knowledge", href: "/knowledge", icon: Network },
    ],
  },
  {
    label: "WORK",
    entries: [
      { title: "Live Classroom", href: "/live", icon: Mic },
      { title: "Assignments", icon: FileText },
    ],
  },
  {
    label: "PREPARE",
    entries: [
      { title: "Exam Prep", icon: NotebookTabs },
      { title: "Study", href: "/study", icon: BookOpen },
      { title: "Practice", href: "/practice", icon: ClipboardCheck },
    ],
  },
  {
    label: "WORKSPACE",
    entries: [{ title: "Settings", href: "/settings", icon: Sun }],
  },
];

export function App() {
  const navigate = useNavigate();
  const location = useLocation();
  const [courses, setCourses] = useState<Course[]>([]);
  const [total, setTotal] = useState(0);
  const [selected, setSelected] = useState<number | null>(() => {
    const saved = window.localStorage.getItem("cyp_course_id");
    return saved ? Number(saved) : null;
  });
  const [courseError, setCourseError] = useState("");
  const [loadingCourses, setLoadingCourses] = useState(true);

  const refreshCourses = async () => {
    setCourseError("");
    try {
      const page = await api.courses();
      setCourses(page.items);
      setTotal(page.total);
      setSelected((current) =>
        current && page.items.some((c) => c.id === current)
          ? current
          : (page.items[0]?.id ?? null),
      );
    } catch (error) {
      setCourseError((error as Error).message);
    } finally {
      setLoadingCourses(false);
    }
  };
  const loadMoreCourses = async () => {
    try {
      const page = await api.courses(courses.length);
      setCourses((current) => [...current, ...page.items]);
      setTotal(page.total);
    } catch (error) {
      setCourseError((error as Error).message);
    }
  };
  useEffect(() => {
    void refreshCourses();
  }, []);
  useEffect(() => {
    if (selected)
      window.localStorage.setItem("cyp_course_id", String(selected));
    else window.localStorage.removeItem("cyp_course_id");
  }, [selected]);

  const activeCourse = courses.find((course) => course.id === selected) ?? null;
  const section =
    location.pathname === "/"
      ? "Today"
      : location.pathname === "/courses"
        ? "Courses"
        : location.pathname === "/settings"
          ? "Settings"
          : location.pathname === "/materials" ? "Materials"
          : location.pathname === "/knowledge" ? "Knowledge"
          : location.pathname === "/lens" ? "Professor Lens"
          : location.pathname === "/study" ? "Study"
          : location.pathname === "/practice" ? "Practice"
          : location.pathname === "/live" ? "Live Classroom"
          : "Overview";

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">
            <Lightbulb size={22} />
          </div>
          <div>
            <strong>
              Copy Your
              <br />
              Professor
            </strong>
            <small>Academic intelligence</small>
          </div>
        </div>
        {groups.map((group, index) => (
          <nav
            className="nav-group"
            aria-label={group.label}
            key={`${group.label}-${index}`}
          >
            <div className="nav-heading">{group.label}</div>
            {group.entries.map(({ title, href, icon: Icon }) =>
              href ? (
                <NavLink
                  key={title}
                  className={({ isActive }) =>
                    `nav-link ${isActive ? "active" : ""}`
                  }
                  to={href}
                >
                  <Icon size={17} />
                  <span>{title}</span>
                </NavLink>
              ) : (
                <div
                  key={title}
                  className="nav-link deferred"
                  aria-disabled="true"
                  title="Planned for a later phase"
                >
                  <Icon size={17} />
                  <span>{title}</span>
                </div>
              ),
            )}
            {index === 0 && (
              <div className="course-switcher">
                <label htmlFor="course-select">CURRENT COURSE</label>
                <select
                  id="course-select"
                  value={selected ?? ""}
                  onChange={(event) => {
                    setSelected(Number(event.target.value));
                    navigate("/overview");
                  }}
                  disabled={!courses.length}
                >
                  {courses.length ? (
                    courses.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.code ? `${c.code} · ` : ""}
                        {c.name}
                      </option>
                    ))
                  ) : (
                    <option value="">No course yet</option>
                  )}
                </select>
              </div>
            )}
          </nav>
        ))}
        <div className="sidebar-footer">
          Local workspace · Single user
          <br />
          Local course workspace
        </div>
      </aside>
      <div className="workspace">
        <header className="topbar">
          <span>Workspace / {section}</span>
          <div className="topbar-right">
            <span className="status-dot">●</span>
            <span>Local workspace</span>
            <span className="topbar-course">
              {activeCourse?.code || activeCourse?.name || "No course"}
            </span>
          </div>
        </header>
        <main className="content">
          {courseError && (
            <div className="error-banner" role="alert">
              Cannot load courses: {courseError}{" "}
              <button type="button" onClick={() => void refreshCourses()}>
                Retry
              </button>
            </div>
          )}
          <Routes>
            <Route
              path="/"
              element={
                <Today
                  activeCourse={activeCourse}
                  loading={loadingCourses}
                  onCreate={() => navigate("/courses")}
                  onOpenTask={(courseId, conceptId) => { setSelected(courseId); navigate(`/study?concept=${conceptId}`); }}
                />
              }
            />
            <Route
              path="/courses"
              element={
                <Courses
                  courses={courses}
                  total={total}
                  loading={loadingCourses}
                  selected={selected}
                  onSelected={(id) => {
                    setSelected(id);
                    navigate("/overview");
                  }}
                  onCreated={async (id) => {
                    await refreshCourses();
                    setSelected(id);
                    navigate("/overview");
                  }}
                  onLoadMore={loadMoreCourses}
                />
              }
            />
            <Route
              path="/overview"
              element={
                <Overview
                  course={activeCourse}
                  loading={loadingCourses}
                  onCreate={() => navigate("/courses")}
                />
              }
            />
            <Route path="/settings" element={<SettingsPage onImported={async id => {await refreshCourses(); setSelected(id);}} />} />
            <Route path="/materials" element={<MaterialsPage course={activeCourse} />} />
            <Route path="/knowledge" element={<KnowledgeGraphPage course={activeCourse} />} />
            <Route path="/lens" element={<LensPage course={activeCourse} />} />
            <Route path="/study" element={<StudyPage course={activeCourse} />} />
            <Route path="/practice" element={<StudyPage course={activeCourse} mode="practice" />} />
            <Route path="/live" element={<LiveClassroomPage course={activeCourse} />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}

function PageHeading({
  eyebrow,
  title,
  subtitle,
  action,
}: {
  eyebrow: string;
  title: string;
  subtitle: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="page-heading">
      <div>
        <div className="eyebrow">{eyebrow}</div>
        <h1>{title}</h1>
        <p>{subtitle}</p>
      </div>
      {action}
    </div>
  );
}

function Today({
  activeCourse,
  loading,
  onCreate,
  onOpenTask,
}: {
  activeCourse: Course | null;
  loading: boolean;
  onCreate: () => void;
  onOpenTask: (courseId: number, conceptId: number) => void;
}) {
  const [tasks, setTasks] = useState<TodayTasks | null>(null);
  const [taskError, setTaskError] = useState("");
  useEffect(() => {
    let live = true;
    api.today().then(value => live && setTasks(value)).catch(issue => live && setTaskError((issue as Error).message));
    return () => { live = false; };
  }, []);
  return (
    <>
      <PageHeading
        eyebrow="PERSONAL WORKSPACE"
        title="Today"
        subtitle="Your next best study session, grounded in the way each course is taught."
      />
      {loading ? (
        <div className="panel loading">Loading your workspace…</div>
      ) : !activeCourse ? (
        <div className="panel welcome">
          <div className="eyebrow">GET STARTED</div>
          <h2>Study what your professor values.</h2>
          <p>
            Create a course to begin building an evidence based study workspace.
          </p>
          <button className="primary" onClick={onCreate}>
            Add a course
          </button>
        </div>
      ) : (
        <>
          <div className="panel focus">
            <div>
              <div className="eyebrow">
                CURRENT FOCUS · {activeCourse.code || activeCourse.name}
              </div>
              <h2>Study what your professor values.</h2>
              <p>
                {activeCourse.name} is ready. Study tasks appear when you create a concept from a source passage.
              </p>
            </div>
            <div className="focus-side">
              <div className="eyebrow">COURSE STATUS</div>
              <strong>{tasks?.total ?? 0} open tasks</strong>
              <span>Source grounded recall</span>
            </div>
          </div>
          <div className="two-column">
            <section className="panel">
              <div className="panel-header">
                <h3>Your next study session</h3>
              </div>
              {taskError ? <div className="form-error" role="alert">{taskError}</div> : tasks?.items.length ? <div className="today-tasks">{tasks.items.map(task => <button onClick={() => onOpenTask(task.course_id, task.concept_id)} key={task.id} className="today-task"><strong>{task.concept_title}</strong><span>{task.course_code || task.course_name} · Open recall →</span></button>)}</div> : <div className="empty-state">No open recall tasks. Add a source in Materials, then create a concept from its passage.</div>}
              {!!tasks?.completed_recently.length && <div className="today-completed"><strong>Recently completed</strong>{tasks.completed_recently.map(task => <button onClick={() => onOpenTask(task.course_id, task.concept_id)} key={task.id}>{task.concept_title} · Review your answer →</button>)}</div>}
            </section>
            <section className="panel">
              <div className="panel-header">
                <h3>Professor signals</h3>
              </div>
              <div className="empty-state">
                No verified professor evidence yet.
              </div>
            </section>
          </div>
        </>
      )}
    </>
  );
}

function Courses({
  courses,
  total,
  loading,
  selected,
  onSelected,
  onCreated,
  onLoadMore,
}: {
  courses: Course[];
  total: number;
  loading: boolean;
  selected: number | null;
  onSelected: (id: number) => void;
  onCreated: (id: number) => Promise<void>;
  onLoadMore: () => Promise<void>;
}) {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [term, setTerm] = useState("");
  const [instructor, setInstructor] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open]);
  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setError("");
    try {
      const created = await api.createCourse({
        name: name.trim(),
        code: code.trim() || null,
        term: term.trim() || null,
        instructor: instructor.trim() || null,
      });
      setOpen(false);
      setName("");
      setCode("");
      setTerm("");
      setInstructor("");
      await onCreated(created.id);
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setSaving(false);
    }
  };
  return (
    <>
      <PageHeading
        eyebrow="WORKSPACE"
        title="Courses"
        subtitle="One workspace for each course."
        action={
          <button className="primary" onClick={() => setOpen(true)}>
            Add manual course
          </button>
        }
      />
      {loading ? (
        <div className="panel loading">Loading courses…</div>
      ) : courses.length ? (
        <div className="course-grid">
          {courses.map((course) => (
            <button
              className={`course-card panel ${selected === course.id ? "selected" : ""}`}
              key={course.id}
              onClick={() => onSelected(course.id)}
            >
              <div className="course-card-top">
                <span className="course-code">{course.code || "COURSE"}</span>
                <span>
                  <strong>{course.name}</strong>
                  <small>
                    {course.term || "Term not set"}
                    {course.instructor ? ` · ${course.instructor}` : ""}
                  </small>
                </span>
              </div>
              <div className="course-card-body">
                <span>Course workspace</span>
                <small>
                  {course.instructor
                    ? `Instructor: ${course.instructor}`
                    : "Add sources to begin studying"}
                </small>
              </div>
              <div className="course-card-bottom">
                <span>Open workspace</span>
                <span aria-hidden="true">→</span>
              </div>
            </button>
          ))}
        </div>
      ) : (
        <div className="panel empty-courses">
          <h2>No courses yet</h2>
          <p>
            Create a course to organize your own materials and learning record.
          </p>
          <button className="primary" onClick={() => setOpen(true)}>
            Add manual course
          </button>
        </div>
      )}
      {total > courses.length && (
        <button className="load-more" onClick={() => void onLoadMore()}>
          Load more courses ({courses.length} of {total})
        </button>
      )}
      <section className="panel organization">
        <h3>Course organization</h3>
        <p>
          Canvas courses preserve their original module structure. Manual
          sources can be added alongside them, assigned to the same course, and
          linked to knowledge points.
        </p>
        <small>A manually created course works without a Canvas account.</small>
        <div>
          <button onClick={() => setOpen(true)}>Add manual course</button>
        </div>
      </section>
      <p className="page-footnote">
        Copy Your Professor · Local single-user workspace · Sources and learning
        history stay in PostgreSQL.
      </p>
      {open && (
        <div
          className="dialog-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) setOpen(false);
          }}
        >
          <div
            className="dialog panel"
            role="dialog"
            aria-modal="true"
            aria-labelledby="create-course-title"
          >
            <div className="dialog-header">
              <h2 id="create-course-title">Add manual course</h2>
              <button
                className="quiet"
                onClick={() => setOpen(false)}
                aria-label="Close dialog"
              >
                ×
              </button>
            </div>
            <p>
              Create a course workspace. You can add materials and course
              evidence in the next phase.
            </p>
            <form onSubmit={(event) => void submit(event)}>
              <label>
                Course name{" "}
                <input
                  autoFocus
                  required
                  maxLength={200}
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  placeholder="Research Methods"
                />
              </label>
              <label>
                Course code{" "}
                <input
                  maxLength={40}
                  value={code}
                  onChange={(event) => setCode(event.target.value)}
                  placeholder="IST501A"
                />
              </label>
              <label>
                Term{" "}
                <input
                  maxLength={80}
                  value={term}
                  onChange={(event) => setTerm(event.target.value)}
                  placeholder="Fall 2026"
                />
              </label>
              <label>
                Instructor{" "}
                <input
                  maxLength={160}
                  value={instructor}
                  onChange={(event) => setInstructor(event.target.value)}
                />
              </label>
              {error && (
                <div className="form-error" role="alert">
                  {error}
                </div>
              )}
              <div className="dialog-actions">
                <button type="button" onClick={() => setOpen(false)}>
                  Cancel
                </button>
                <button className="primary" disabled={saving || !name.trim()}>
                  {saving ? "Creating…" : "Create course"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </>
  );
}

function Overview({
  course,
  loading,
  onCreate,
}: {
  course: Course | null;
  loading: boolean;
  onCreate: () => void;
}) {
  return (
    <>
      <PageHeading
        eyebrow="COURSE"
        title="Overview"
        subtitle={
          course
            ? `${course.code ? `${course.code} · ` : ""}${course.name}`
            : "Select a course to see its workspace."
        }
      />
      {loading ? (
        <div className="panel loading">Loading…</div>
      ) : course ? (
        <div className="two-column">
          <section className="panel overview-card">
            <h3>Course model</h3>
            <p>
              Your course workspace has been created. Materials, concepts,
              professor evidence, and study tasks will appear here as they are
              added.
            </p>
            <dl>
              <dt>Course</dt>
              <dd>{course.name}</dd>
              <dt>Code</dt>
              <dd>{course.code || "Not set"}</dd>
              <dt>Instructor</dt>
              <dd>{course.instructor || "Not set"}</dd>
              <dt>Term</dt>
              <dd>{course.term || "Not set"}</dd>
            </dl>
          </section>
          <section className="panel overview-card">
            <h3>Next assessment</h3>
            <p>No assessment has been recorded for this course yet.</p>
          </section>
        </div>
      ) : (
        <div className="panel empty-courses">
          <h2>No course selected</h2>
          <button className="primary" onClick={onCreate}>
            Go to courses
          </button>
        </div>
      )}
    </>
  );
}

function SettingsPage({onImported}: {onImported: (id: number) => Promise<void>}) {
  const [value, setValue] = useState<Preferences | null>(null);
  const [canvasStatus, setCanvasStatus] = useState<CanvasStatus | null>(null);
  const [canvasCourses, setCanvasCourses] = useState<CanvasCourse[]>([]);
  const [canvasPreview, setCanvasPreview] = useState<CanvasPreview | null>(null);
  const [canvasBusy, setCanvasBusy] = useState(false);
  const [canvasError, setCanvasError] = useState("");
  const [canvasVerified, setCanvasVerified] = useState(false);
  const [canvasLocalCourse, setCanvasLocalCourse] = useState<number | null>(null);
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
    api.canvasStatus().then(setCanvasStatus).catch((issue) => setCanvasError((issue as Error).message));
  }, []);
  const checkCanvas = async () => {
    setCanvasBusy(true); setCanvasError(""); setCanvasPreview(null);
    try { const result = await api.canvasTest(); setCanvasCourses(result.items); setCanvasVerified(result.connected); }
    catch (issue) { setCanvasVerified(false); setCanvasError((issue as Error).message); }
    finally { setCanvasBusy(false); }
  };
  const previewCanvas = async (id: number) => {
    setCanvasBusy(true); setCanvasError("");
    try { setCanvasPreview(await api.canvasPreview(id)); }
    catch (issue) { setCanvasError((issue as Error).message); }
    finally { setCanvasBusy(false); }
  };
  const importCanvas = async () => {
    if (!canvasPreview) return;
    setCanvasBusy(true); setCanvasError("");
    try {const result = await api.canvasImport(canvasPreview.external_course_id); setCanvasLocalCourse(result.course_id); await onImported(result.course_id); setNotice(result.created ? "Canvas course added to the local workspace. No resources have been synced yet." : "Existing local Canvas course selected.");}
    catch (issue) {setCanvasError((issue as Error).message);}
    finally {setCanvasBusy(false);}
  };
  const syncCanvas = async (retry = false) => {
    if (!canvasLocalCourse) return;
    setCanvasBusy(true); setCanvasError("");
    try {setCanvasSync(retry && canvasSync ? await api.canvasRetry(canvasLocalCourse, canvasSync.run_id) : await api.canvasSync(canvasLocalCourse));}
    catch (issue) {setCanvasError((issue as Error).message);}
    finally {setCanvasBusy(false);}
  };
  const save = async (event: React.FormEvent) => {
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
      <div className="notice">Canvas uses read-only requests. Configure the HTTPS origin and token in the backend's local environment; credentials are never entered or displayed in this browser. No real account has been connected in development.</div>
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
              <span className="tag">{canvasVerified ? "Verified this session" : canvasStatus?.configured ? "Configured, unverified" : "Not configured"}</span>
            </div>
            {canvasStatus?.base_url && <p>Origin: {canvasStatus.base_url}</p>}
            <p>Canvas access is limited to student-readable resources. A configured token is tested only when you choose to connect.</p>
            <button disabled={!canvasStatus?.configured || canvasBusy} onClick={() => void checkCanvas()}>{canvasBusy ? "Checking…" : "Test read-only connection"}</button>
            {canvasError && <p className="form-error" role="alert">{canvasError}</p>}
          </section>
          <section className="panel settings-panel">
            <h3>Choose courses to sync</h3>
            {canvasVerified ? canvasCourses.length ? canvasCourses.map(course => <div className="canvas-course" key={course.id}><strong>{course.course_code || course.name}</strong><span>{course.name}</span><button disabled={canvasBusy} onClick={() => void previewCanvas(course.id)}>Preview modules</button></div>) : <p>No accessible student courses were returned.</p> : <p>Verify the connection to list accessible courses. Preview is read only and does not import data.</p>}
            {canvasPreview && <div className="canvas-preview"><h4>Preview · {canvasPreview.modules.length} modules</h4>{canvasPreview.modules.map(module => <div key={module.id}><strong>{module.name}</strong><span>{module.items.length} items</span>{module.items.map(item => <small key={item.id}>{item.type}: {item.title}</small>)}</div>)}<button disabled={canvasBusy} onClick={() => void importCanvas()}>Add this course locally</button></div>}
            {canvasLocalCourse && <div className="canvas-sync-actions"><p>Linked local course #{canvasLocalCourse}. Sync imports authorized PDF/TXT files and readable Canvas text; unsupported media remains discoverable in Materials.</p><button disabled={canvasBusy} onClick={() => void syncCanvas()}>Sync sources</button>{canvasSync?.status === "partial" && <button disabled={canvasBusy} onClick={() => void syncCanvas(true)}>Retry failed sources</button>}{canvasSync && <p role="status">Run #{canvasSync.run_id}: {canvasSync.status}. {canvasSync.resource_count} resources discovered; {canvasSync.ready_count} ready; {canvasSync.attention_count} need attention. {canvasSync.errors.join("; ")}</p>}</div>}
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

