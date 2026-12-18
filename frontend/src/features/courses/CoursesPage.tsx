import { useLanguage } from "../../shared/ui/Language";
import {
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type FormEvent,
} from "react";
import { ArrowRight, Info, X } from "lucide-react";
import { Link } from "react-router";
import { api, type Course } from "../../shared/api";
import { dismiss } from "../../shared/ui/dismiss";
import { PageHeading } from "../../shared/ui/PageHeading";

export function Courses({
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
  const { t } = useLanguage();

  const grid = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const list = grid.current;
    if (!list) return;
    const measure = () => {
      list.querySelectorAll<HTMLElement>(".course-entry").forEach((entry) => {
        const clipped = Array.from(
          entry.querySelectorAll<HTMLElement>(".course-card-info > *"),
        ).some(
          (label) =>
            label.scrollWidth > label.clientWidth + 1 ||
            label.scrollHeight > label.clientHeight + 1,
        );
        entry.toggleAttribute("data-clipped", clipped);
      });
    };
    const observer = new ResizeObserver(measure);
    observer.observe(list);
    // Font metrics can change even when the folder grid itself keeps its width.
    document.fonts.addEventListener("loadingdone", measure);
    measure();
    return () => {
      observer.disconnect();
      document.fonts.removeEventListener("loadingdone", measure);
    };
  }, [courses, loading]);

  const backdrop = useRef<HTMLDivElement>(null);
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
      if (event.key === "Escape")
        dismiss(backdrop.current, () => setOpen(false));
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open]);
  const submit = async (event: FormEvent) => {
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
        title={t("Courses", "我的课程")}
        action={
          <button className="primary" onClick={() => setOpen(true)}>
            {t("Add manual course", "手动添加课程")}
          </button>
        }
      />
      {loading ? (
        <div className="panel loading">
          {t("Loading courses…", "正在加载课程…")}
        </div>
      ) : courses.length ? (
        <div ref={grid} className="course-grid">
          {courses.map((course) => (
            <div className="course-entry" key={course.id}>
              <button
                className={`course-card panel ${selected === course.id ? "selected" : ""}`}
                aria-current={selected === course.id ? "true" : undefined}
                title={[
                  course.code,
                  course.name,
                  course.term,
                  course.instructor,
                ]
                  .filter(Boolean)
                  .join(" · ")}
                onClick={() => onSelected(course.id)}
              >
                <span className="course-card-info">
                  {course.code && (
                    <span className="course-code">{course.code}</span>
                  )}
                  <strong className="indicator-label">{course.name}</strong>
                  {(course.term || course.instructor) && (
                    <small>
                      {[course.term, course.instructor]
                        .filter(Boolean)
                        .join(" · ")}
                    </small>
                  )}
                </span>
                <ArrowRight size={17} aria-hidden />
              </button>
              <button
                type="button"
                className="course-info"
                popoverTarget={"course-name-" + course.id}
                aria-label={
                  t("Show course details", "查看课程全名") + " · " + course.name
                }
              >
                <Info size={16} />
              </button>
              <div
                className="name-popover motion-fade"
                popover="auto"
                id={"course-name-" + course.id}
              >
                <button
                  type="button"
                  aria-label={t("Close", "关闭")}
                  popoverTarget={"course-name-" + course.id}
                  popoverTargetAction="hide"
                >
                  <X size={16} />
                </button>
                {[course.code, course.name, course.term, course.instructor]
                  .filter(Boolean)
                  .join(" · ")}
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="panel empty-courses">
          <h2>{t("No courses yet", "还没有课程")}</h2>
          <Link to="/settings">
            {t("Connect Canvas to import courses", "连接 Canvas 导入课程")}
          </Link>
        </div>
      )}
      {total > courses.length && (
        <button className="load-more" onClick={() => void onLoadMore()}>
          {t("Load more courses (", "加载更多课程（")}
          {courses.length} of {total})
        </button>
      )}
      {open && (
        <div
          ref={backdrop}
          className="dialog-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget)
              dismiss(backdrop.current, () => setOpen(false));
          }}
        >
          <div
            className="dialog panel"
            role="dialog"
            aria-modal="true"
            aria-labelledby="create-course-title"
          >
            <div className="dialog-header">
              <h2 id="create-course-title">
                {t("Add manual course", "手动添加课程")}
              </h2>
              <button
                className="quiet"
                onClick={() => dismiss(backdrop.current, () => setOpen(false))}
                aria-label={t("Close dialog", "关闭对话框")}
              >
                ×
              </button>
            </div>
            <form onSubmit={(event) => void submit(event)}>
              <label>
                {t("Course name", "课程名称")}{" "}
                <input
                  autoFocus
                  required
                  maxLength={200}
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                />
              </label>
              <label>
                {t("Course code", "课程编号")}{" "}
                <input
                  maxLength={40}
                  value={code}
                  onChange={(event) => setCode(event.target.value)}
                />
              </label>
              <label>
                {t("Term", "学期")}{" "}
                <input
                  maxLength={80}
                  value={term}
                  onChange={(event) => setTerm(event.target.value)}
                />
              </label>
              <label>
                {t("Instructor", "教师")}{" "}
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
                <button
                  type="button"
                  onClick={() =>
                    dismiss(backdrop.current, () => setOpen(false))
                  }
                >
                  {t("Cancel", "取消")}
                </button>
                <button className="primary" disabled={saving || !name.trim()}>
                  {saving
                    ? t("Creating…", "正在创建…")
                    : t("Create course", "创建课程")}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </>
  );
}
