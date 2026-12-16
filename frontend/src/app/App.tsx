import { useEffect, useState } from "react";
import {
  Navigate,
  NavLink,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router";
import {
  BookOpen,
  ClipboardCheck,
  Folder,
  Home,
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
import { PracticePage } from "../features/learning/PracticePage";
import { KnowledgeGraphPage } from "../features/knowledge/KnowledgeGraphPage";
import { LensPage } from "../features/lens/LensPage";
import { LiveClassroomPage } from "../features/live/LiveClassroomPage";
import { Today } from "../features/today/TodayPage";
import { Courses } from "../features/courses/CoursesPage";
import { SettingsPage } from "../features/settings/SettingsPage";
import { ExamPrepPage } from "../features/exam/ExamPrepPage";
import "../style.css";
import "../shared/ui/motion.css";
import "../shared/ui/indicators.css";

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
      { title: "Materials", href: "/materials", icon: Folder },
      { title: "Professor Lens", href: "/lens", icon: Target },
      { title: "Knowledge", href: "/knowledge", icon: Network },
      { title: "Live Classroom", href: "/live", icon: Mic },
    ],
  },
  {
    label: "PREPARE",
    entries: [
      { title: "Exam Prep", href: "/exam", icon: NotebookTabs },
      { title: "Study", href: "/study", icon: BookOpen },
      { title: "Practice", href: "/practice", icon: ClipboardCheck },
    ],
  },
  {
    label: "",
    entries: [{ title: "Settings", href: "/settings", icon: Sun }],
  },
];

export function App() {
  const navigate = useNavigate();
  const location = useLocation();
  const [courses, setCourses] = useState<Course[]>([]);
  const [total, setTotal] = useState(0);
  const [selected, setSelected] = useState<number | null>(() => {
    if (location.pathname === "/materials") {
      const target = Number(new URLSearchParams(location.search).get("course"));
      if (Number.isSafeInteger(target) && target > 0) return target;
    }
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
  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <img className="brand-mark" src="/courselens.svg" alt="" />
          <div>
            <strong>CourseLens</strong>
            <small>AI Study Assistant</small>
          </div>
        </div>
        {groups.map((group, index) => (
          <nav
            className="nav-group"
            aria-label={group.label || "Settings"}
            key={`${group.label}-${index}`}
          >
            {group.label && <div className="nav-heading">{group.label}</div>}
            {group.entries.map(({ title, href, icon: Icon }) => (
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
            ))}
          </nav>
        ))}
      </aside>
      <div className="workspace">
        <main className="content" key={location.pathname}>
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
                  onOpenExam={(courseId, assessmentId, conceptId) => {
                    setSelected(courseId);
                    navigate(
                      `/exam?assessment=${assessmentId}&concept=${conceptId}`,
                    );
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
                    navigate("/materials");
                  }}
                  onCreated={async (id) => {
                    await refreshCourses();
                    setSelected(id);
                    navigate("/materials");
                  }}
                  onLoadMore={loadMoreCourses}
                />
              }
            />
            <Route
              path="/overview"
              element={<Navigate replace to="/materials" />}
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
              element={
                <MaterialsPage key={activeCourse?.id} course={activeCourse} />
              }
            />
            <Route
              path="/knowledge"
              element={<KnowledgeGraphPage course={activeCourse} />}
            />
            <Route path="/lens" element={<LensPage course={activeCourse} />} />
            <Route
              path="/exam"
              element={<ExamPrepPage course={activeCourse} />}
            />
            <Route
              path="/study"
              element={<StudyPage course={activeCourse} />}
            />
            <Route
              path="/practice"
              element={<PracticePage course={activeCourse} />}
            />
            <Route
              path="/assignments"
              element={<Navigate replace to="/materials" />}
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
