import { useEffect, useState } from "react";
import { NavLink, Route, Routes, useLocation, useNavigate } from "react-router";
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
import { api, type Course } from "../shared/api";
import { MaterialsPage } from "../features/learning/MaterialsPage";
import { StudyPage } from "../features/learning/StudyPage";
import { KnowledgeGraphPage } from "../features/knowledge/KnowledgeGraphPage";
import { LensPage } from "../features/lens/LensPage";
import { LiveClassroomPage } from "../features/live/LiveClassroomPage";
import { Today } from "../features/today/TodayPage";
import { Courses } from "../features/courses/CoursesPage";
import { Overview } from "../features/overview/OverviewPage";
import { SettingsPage } from "../features/settings/SettingsPage";
import "../style.css";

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
          : location.pathname === "/materials"
            ? "Materials"
            : location.pathname === "/knowledge"
              ? "Knowledge"
              : location.pathname === "/lens"
                ? "Professor Lens"
                : location.pathname === "/study"
                  ? "Study"
                  : location.pathname === "/practice"
                    ? "Practice"
                    : location.pathname === "/live"
                      ? "Live Classroom"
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
                  onOpenTask={(courseId, conceptId) => {
                    setSelected(courseId);
                    navigate(`/study?concept=${conceptId}`);
                  }}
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
            <Route
              path="/settings"
              element={
                <SettingsPage
                  onImported={async (id) => {
                    await refreshCourses();
                    setSelected(id);
                  }}
                />
              }
            />
            <Route
              path="/materials"
              element={<MaterialsPage course={activeCourse} />}
            />
            <Route
              path="/knowledge"
              element={<KnowledgeGraphPage course={activeCourse} />}
            />
            <Route path="/lens" element={<LensPage course={activeCourse} />} />
            <Route
              path="/study"
              element={<StudyPage course={activeCourse} />}
            />
            <Route
              path="/practice"
              element={<StudyPage course={activeCourse} mode="practice" />}
            />
            <Route
              path="/live"
              element={<LiveClassroomPage course={activeCourse} />}
            />
          </Routes>
        </main>
      </div>
    </div>
  );
}
