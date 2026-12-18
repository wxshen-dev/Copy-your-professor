import {useMapText} from "../../shared/ui/MapLanguage";
import { CalendarDays } from "lucide-react";
import { useLanguage } from "../../shared/ui/Language";
import { Fragment, useEffect, useState } from "react";
import { Link } from "react-router";
import { api, type Course, type TodayTasks } from "../../shared/api";
import { PageHeading } from "../../shared/ui/PageHeading";
import "./today.css";

export function Today({
  activeCourse,
  loading,
  onCreate,
  onOpenTask,
  onOpenExam,
}: {
  activeCourse: Course | null;
  loading: boolean;
  onCreate: () => void;
  onOpenTask: (courseId: number, conceptId: number) => void;
  onOpenExam: (
    courseId: number,
    assessmentId: number,
    conceptId: number,
  ) => void;
}) {
  const { t } = useLanguage();
  const {label}=useMapText();

  const [tasks, setTasks] = useState<TodayTasks | null>(null);
  const [taskError, setTaskError] = useState("");
  const [updating, setUpdating] = useState<number | null>(null);
  const classroom =
    tasks?.classroom?.origin === "fixture" ? null : tasks?.classroom;
  const orderedPlans = (tasks?.planned_items ?? [])
    .slice()
    .sort(
      (first, second) =>
        Number(first.course_id !== activeCourse?.id) -
        Number(second.course_id !== activeCourse?.id),
    );
  const plannedConcepts = new Set(orderedPlans.map((item) => item.concept_id));
  const recallItems = (tasks?.items ?? []).filter(
    (item) => !plannedConcepts.has(item.concept_id),
  );
  useEffect(() => {
    if (loading) return;
    let live = true;
    api
      .today(activeCourse?.id)
      .then((value) => live && setTasks(value))
      .catch((issue) => live && setTaskError((issue as Error).message));
    return () => {
      live = false;
    };
  }, [activeCourse?.id, loading]);
  async function setPlannedStatus(id: number, status: "completed" | "skipped") {
    setUpdating(id);
    setTaskError("");
    try {
      await api.updatePlanItem(id, status);
      setTasks(await api.today(activeCourse?.id));
    } catch (issue) {
      setTaskError((issue as Error).message);
    } finally {
      setUpdating(null);
    }
  }
  return (
    <>
      <PageHeading
        course={activeCourse}
        title={t("Today", "今天")}
      />
      {loading ? (
        <div className="panel loading">
          {t("Loading your workspace…", "加载工作区中…")}
        </div>
      ) : !activeCourse ? (
        <div className="panel welcome">
          <h2>{t("No courses yet", "暂无课程")}</h2>
          <button className="primary" onClick={onCreate}>
            {t("Add a course", "添加课程")}
          </button>
        </div>
      ) : (
        <>
          {tasks?.focus_exam && (
            <section className="panel today-exam">
              <div>
                <div className="eyebrow">{t("Next exam", "下次考试")}</div>
                <h2>{tasks.focus_exam.title}</h2>
                <span>
                  {tasks.focus_exam.due_at
                    ? new Date(tasks.focus_exam.due_at).toLocaleString()
                    : t("Date unconfirmed", "日期待确认")}
                </span>
                {tasks.focus_exam.rules_source && (
                  <p>{tasks.focus_exam.rules_source}</p>
                )}
              </div>
              <Link
                className="link-button"
                to={`/exam?assessment=${tasks.focus_exam.id}`}
              >
                {t("Exam prep", "考试准备")}
              </Link>
            </section>
          )}
          <div className="two-column today-columns">
            <section className="panel">
              {(!tasks ||
                tasks.planned_items.length > 0 ||
                recallItems.length > 0) && (
                <div className="panel-header">
                  <h3>{t("Study plan", "复习计划")}</h3>
                  {!!tasks?.planned_items.length && (
                    <span>
                      {tasks?.planned_items.reduce(
                        (sum, item) => sum + item.estimated_minutes,
                        0,
                      ) ?? 0}{" "}
                      {t("min planned", "分钟已安排")}
                    </span>
                  )}
                </div>
              )}
              {taskError ? (
                <div className="form-error" role="alert">
                  {taskError}
                </div>
              ) : null}
              {!!tasks?.planned_items.length && (
                <div className="today-planned">
                  {orderedPlans.map((item, index) => (
                    <Fragment key={item.id}>
                      {item.course_id !== activeCourse.id &&
                        (index === 0 ||
                          orderedPlans[index - 1].course_id ===
                            activeCourse.id) && (
                          <h4>{t("Other courses", "其他课程")}</h4>
                        )}
                      <div className="today-plan-item">
                        <div>
                          <strong>{item.title}</strong>
                          <span>
                            {item.course_code || item.course_name} ·{" "}
                            {item.exam_title} · {item.estimated_minutes} min
                          </span>
                          <p>{item.reason}</p>
                        </div>
                        <div className="today-plan-actions">
                          <button
                            onClick={() =>
                              item.task_kind === "confirm_scope"
                                ? onOpenExam(
                                    item.course_id,
                                    item.assessment_id,
                                    item.concept_id,
                                  )
                                : onOpenTask(item.course_id, item.concept_id)
                            }
                          >
                            {item.task_kind === "confirm_scope"
                              ? t("Check scope", "检查范围")
                              : t("Start", "开始")}{" "}
                            →
                          </button>
                          <button
                            disabled={updating !== null}
                            onClick={() =>
                              void setPlannedStatus(item.id, "completed")
                            }
                          >
                            {t("Complete", "完成")}
                          </button>
                          <button
                            disabled={updating !== null}
                            onClick={() =>
                              void setPlannedStatus(item.id, "skipped")
                            }
                          >
                            {t("Skip", "跳过")}
                          </button>
                        </div>
                      </div>
                    </Fragment>
                  ))}
                  {tasks.planned_total > tasks.planned_items.length && (
                    <p className="source-note">
                      {t("Showing", "显示")} {tasks.planned_items.length} of{" "}
                      {tasks.planned_total}{" "}
                      {t("planned tasks.", "项计划任务。")}
                    </p>
                  )}
                </div>
              )}
              {!!recallItems.length && (
                <div className="today-tasks">
                  <h4>{t("Recall", "回忆练习")}</h4>
                  {recallItems.map((task) => (
                    <button
                      onClick={() =>
                        onOpenTask(task.course_id, task.concept_id)
                      }
                      key={task.id}
                      className="today-task"
                    >
                      <strong>{task.course_id===activeCourse?.id?label(task.concept_title):task.concept_title}</strong>
                      <span>
                        {task.course_code || task.course_name}{" "}
                        {t("· Open recall →", "· 开始回忆 →")}
                      </span>
                    </button>
                  ))}
                </div>
              )}
              {!taskError && !tasks && (
                <p className="empty-state">
                  {t("Loading study plan…", "正在加载复习计划…")}
                </p>
              )}
              {tasks && !tasks.planned_items.length && !recallItems.length && (
                <div className="empty-state today-free">
                  <CalendarDays size={21} aria-hidden="true" />
                  <strong>
                    {t("No study sessions planned", "暂无复习计划")}
                  </strong>
                  {!tasks.focus_exam && (
                    <Link className="link-button" to="/exam">
                      {t("Plan study time", "安排复习")}
                    </Link>
                  )}
                  <Link
                    className="link-button primary"
                    to="/materials?view=week"
                  >
                    {t("This week’s materials", "本周资料")}
                  </Link>
                </div>
              )}
              {!!tasks?.completed_recently.length && (
                <div className="today-completed">
                  <strong>{t("Recently completed", "最近完成")}</strong>
                  {tasks.completed_recently.map((task) => (
                    <button
                      onClick={() =>
                        onOpenTask(task.course_id, task.concept_id)
                      }
                      key={task.id}
                    >
                      {task.course_id===activeCourse?.id?label(task.concept_title):task.concept_title}{" "}
                      {t("· Review your answer →", "· 回顾你的回答 →")}
                    </button>
                  ))}
                </div>
              )}
            </section>
            {tasks && (tasks.signals.length > 0 || classroom) && (
              <div className="today-side">
                {tasks.signals.length > 0 && (
                  <section className="panel">
                    <div className="panel-header">
                      <h3>{t("Professor signals", "教授重点")}</h3>
                      <Link to="/lens">{t("All evidence", "全部证据")}</Link>
                    </div>
                    {
                      <div className="today-signals">
                        {tasks.signals.map((signal) => (
                          <div className="today-signal" key={signal.id}>
                            <small>
                              {signal.evidence_level} ·{" "}
                              {signal.verification === "verified"
                                ? t("Verified source", "已核实来源")
                                : t(
                                    "Unverified reference / analysis",
                                    "未核实参考或分析",
                                  )}
                            </small>
                            <strong>{signal.title}</strong>
                            <p>{signal.rationale}</p>
                          </div>
                        ))}
                      </div>
                    }
                  </section>
                )}
                {classroom && (
                  <section className="panel">
                    <div className="panel-header">
                      <h3>{t("Classroom", "课堂")}</h3>
                      <Link to="/live">{t("Open classroom", "进入课堂")}</Link>
                    </div>
                    <div className="today-classroom">
                      <strong>
                        {t("Latest session ·", "最近一节课 ·")}{" "}
                        {classroom.status}
                      </strong>
                      <p>
                        {new Intl.DateTimeFormat(undefined, {
                          dateStyle: "medium",
                          timeStyle: "short",
                        }).format(new Date(classroom.started_at))}{" "}
                        · {classroom.mode.replaceAll("_", " ")}
                      </p>
                    </div>
                  </section>
                )}
              </div>
            )}
          </div>
        </>
      )}
    </>
  );
}
