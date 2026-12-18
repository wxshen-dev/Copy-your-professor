import { MapLanguage } from "../shared/ui/MapLanguage";
import { LanguageProvider, useLanguage } from "../shared/ui/Language";
import { lazy, Suspense, useEffect, useState } from "react";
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
  Menu,
  Network,
  NotebookTabs,
  PanelLeft,
  Sun,
  Target,
} from "lucide-react";
import { api, type Course } from "../shared/api";
import { MaterialsPage } from "../features/learning/MaterialsPage";

import { Today } from "../features/today/TodayPage";
import { Courses } from "../features/courses/CoursesPage";
import { SettingsPage } from "../features/settings/SettingsPage";

import "../style.css";
import "../shared/ui/motion.css";
import "../shared/ui/indicators.css";
import "../shared/ui/design/notebook.css";

const KnowledgeGraphPage = lazy(() =>
  import("../features/knowledge/KnowledgeGraphPage").then((module) => ({
    default: module.KnowledgeGraphPage,
  })),
);
const LiveClassroomPage = lazy(() =>
  import("../features/live/LiveClassroomPage").then((module) => ({
    default: module.LiveClassroomPage,
  })),
);
const LensPage = lazy(() =>
  import("../features/lens/LensPage").then((module) => ({
    default: module.LensPage,
  })),
);
const ExamPrepPage = lazy(() =>
  import("../features/exam/ExamPrepPage").then((module) => ({
    default: module.ExamPrepPage,
  })),
);
const PracticePage = lazy(() =>
  import("../features/learning/PracticePage").then((module) => ({
    default: module.PracticePage,
  })),
);
const StudyPage = lazy(() =>
  import("../features/learning/StudyPage").then((module) => ({
    default: module.StudyPage,
  })),
);

const groups = [
  {
    label: "WORKSPACE",
    zh: "工作区",
    entries: [
      { title: "Today", zh: "今天", href: "/", icon: Home },
      { title: "Courses", zh: "我的课程", href: "/courses", icon: PanelLeft },
    ],
  },
  {
    label: "COURSE",
    zh: "课程",
    entries: [
      { title: "Materials", zh: "课程资料", href: "/materials", icon: Folder },
      { title: "Professor Lens", zh: "教授重点", href: "/lens", icon: Target },
      { title: "Knowledge", zh: "知识地图", href: "/knowledge", icon: Network },
      { title: "Live Classroom", zh: "实时课堂", href: "/live", icon: Mic },
    ],
  },
  {
    label: "PREPARE",
    zh: "备考",
    entries: [
      { title: "Exam Prep", zh: "考试准备", href: "/exam", icon: NotebookTabs },
      { title: "Study", zh: "复习", href: "/study", icon: BookOpen },
      {
        title: "Practice",
        zh: "练习",
        href: "/practice",
        icon: ClipboardCheck,
      },
    ],
  },
  {
    label: "",
    zh: "",
    entries: [{ title: "Settings", zh: "设置", href: "/settings", icon: Sun }],
  },
];

export function App() {
  return (
    <LanguageProvider>
      <Workspace />
    </LanguageProvider>
  );
}

const compactNav = window.matchMedia("(max-width: 760px)");

function Workspace() {
  const [mobile, setMobile] = useState(compactNav.matches);
  useEffect(() => {
    const resize = () => setMobile(compactNav.matches);
    compactNav.addEventListener("change", resize);
    return () => compactNav.removeEventListener("change", resize);
  }, []);
  const { t } = useLanguage();
  const navigate = useNavigate();
  const location = useLocation();
  const [courses, setCourses] = useState<Course[]>([]);
  const [offPageCourse, setOffPageCourse] = useState<Course | null>(null);
  const [total, setTotal] = useState(0);
  const [selected, setSelected] = useState<number | null>(() => {
    if (location.pathname === "/materials") {
      const target = Number(new URLSearchParams(location.search).get("course"));
      if (Number.isSafeInteger(target) && target > 0) return target;
    }
    const saved =
      window.localStorage.getItem("saidtwice_course_id") ??
      window.localStorage.getItem("cyp_course_id");
    return saved ? Number(saved) : null;
  });
  const [courseError, setCourseError] = useState("");
  const [loadingCourses, setLoadingCourses] = useState(true);

  const refreshCourses = async () => {
    setCourseError("");
    try {
      const page = await api.courses();
      setCourses(page.items);
      setOffPageCourse(null);
      setTotal(page.total);
      setSelected((current) =>
        current &&
        (page.total > page.items.length ||
          page.items.some((c) => c.id === current))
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
      window.localStorage.setItem("saidtwice_course_id", String(selected));
    else window.localStorage.removeItem("saidtwice_course_id");
    window.localStorage.removeItem("cyp_course_id");
  }, [selected]);

  // A saved selection or Today link can point beyond the loaded course list.
  // Keep it separate so the next page still uses the correct list offset.
  const listed = courses.find((course) => course.id === selected);
  const activeCourse =
    listed ?? (offPageCourse?.id === selected ? offPageCourse : null);
  useEffect(() => {
    if (!selected || activeCourse || courses.length >= total) return;
    let current = true;
    api.course(selected).then(
      (course) => {
        if (current) setOffPageCourse(course);
      },
      (error: Error) => {
        if (current) setCourseError(error.message);
      },
    );
    return () => {
      current = false;
    };
  }, [selected, activeCourse, courses, total]);
  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <img className="brand-mark" src="/saidtwice.svg" alt="" />
          <div>
            <strong>SaidTwice</strong>
          </div>
          {mobile && (
            <button
              className="menu-toggle"
              popoverTarget="course-navigation"
              aria-label={t("Navigation menu", "导航菜单")}
            >
              <Menu size={21} />
            </button>
          )}
        </div>
        <div
          id="course-navigation"
          popover={mobile ? "auto" : undefined}
          onClick={(event) => {
            if (mobile && (event.target as Element).closest("a"))
              event.currentTarget.hidePopover();
          }}
        >
          {groups.map((group, index) => (
            <nav
              className="nav-group"
              aria-label={t(group.label, group.zh) || t("Settings", "设置")}
              key={`${group.label}-${index}`}
            >
              {group.label === "COURSE" && activeCourse ? (
                <div className="nav-course" title={activeCourse.name}>
                  <strong className="indicator-label">
                    {activeCourse.name}
                  </strong>
                </div>
              ) : (
                group.label && (
                  <div className="nav-heading">{t(group.label, group.zh)}</div>
                )
              )}
              {group.entries.map(({ title, zh, href, icon: Icon }) => (
                <NavLink
                  key={title}
                  className={({ isActive }) =>
                    `nav-link ${isActive ? "active" : ""}`
                  }
                  to={href}
                >
                  <Icon size={17} />
                  <span>{t(title, zh)}</span>
                </NavLink>
              ))}
            </nav>
          ))}
        </div>
      </aside>
      <div className="workspace">
        <main
          className="content"
          data-page={location.pathname.slice(1) || "today"}
          key={location.pathname}
        >
          {courseError && (
            <div className="error-banner" role="alert">
              {t("Cannot load courses", "无法加载课程")} · {courseError}{" "}
              <button type="button" onClick={() => void refreshCourses()}>
                {t("Retry", "重试")}
              </button>
            </div>
          )}
          <Suspense fallback={<p role="status">{t("Loading…", "加载中…")}</p>}>
            <MapLanguage
              course={
                [
                  "/",
                  "/knowledge",
                  "/lens",
                  "/exam",
                  "/study",
                  "/practice",
                  "/live",
                ].includes(location.pathname)
                  ? activeCourse?.id
                  : undefined
              }
              graph={location.pathname === "/knowledge"}
            >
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
                    <MaterialsPage
                      key={activeCourse?.id}
                      course={activeCourse}
                    />
                  }
                />
                <Route
                  path="/knowledge"
                  element={
                    <KnowledgeGraphPage
                      key={activeCourse?.id}
                      course={activeCourse}
                    />
                  }
                />
                <Route
                  path="/lens"
                  element={<LensPage course={activeCourse} />}
                />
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
            </MapLanguage>
          </Suspense>
        </main>
      </div>
    </div>
  );
}
