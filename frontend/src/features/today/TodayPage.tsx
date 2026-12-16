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
        eyebrow={activeCourse?.code || activeCourse?.name}
        title="Today"
      />
      {loading ? (
        <div className="panel loading">Loading your workspace…</div>
      ) : !activeCourse ? (
        <div className="panel welcome">
          <h2>Choose a course to get started</h2>
          <button className="primary" onClick={onCreate}>
            Add a course
          </button>
        </div>
      ) : (
        <>
          {tasks?.focus_exam && (
            <section className="panel today-exam">
              <div>
                <div className="eyebrow">Next exam</div>
                <h2>{tasks.focus_exam.title}</h2>
                <span>
                  {tasks.focus_exam.due_at
                    ? new Date(tasks.focus_exam.due_at).toLocaleString()
                    : "Date unconfirmed"}
                </span>
                {tasks.focus_exam.rules_source && (
                  <p>{tasks.focus_exam.rules_source}</p>
                )}
              </div>
              <Link
                className="link-button"
                to={`/exam?assessment=${tasks.focus_exam.id}`}
              >
                Exam prep
              </Link>
            </section>
          )}
          <div className="two-column today-columns">
            <section className="panel">
              <div className="panel-header">
                <h3>Study plan</h3>
                {!!tasks?.planned_items.length && (
                  <span>
                    {tasks?.planned_items.reduce(
                      (sum, item) => sum + item.estimated_minutes,
                      0,
                    ) ?? 0}{" "}
                    min planned
                  </span>
                )}
              </div>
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
                            activeCourse.id) && <h4>Other courses</h4>}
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
                              ? "Check scope"
                              : "Start"}{" "}
                            →
                          </button>
                          <button
                            disabled={updating !== null}
                            onClick={() =>
                              void setPlannedStatus(item.id, "completed")
                            }
                          >
                            Complete
                          </button>
                          <button
                            disabled={updating !== null}
                            onClick={() =>
                              void setPlannedStatus(item.id, "skipped")
                            }
                          >
                            Skip
                          </button>
                        </div>
                      </div>
                    </Fragment>
                  ))}
                  {tasks.planned_total > tasks.planned_items.length && (
                    <p className="source-note">
                      Showing {tasks.planned_items.length} of{" "}
                      {tasks.planned_total} planned tasks.
                    </p>
                  )}
                </div>
              )}
              {!!recallItems.length && (
                <div className="today-tasks">
                  <h4>Source grounded recall</h4>
                  {recallItems.map((task) => (
                    <button
                      onClick={() =>
                        onOpenTask(task.course_id, task.concept_id)
                      }
                      key={task.id}
                      className="today-task"
                    >
                      <strong>{task.concept_title}</strong>
                      <span>
                        {task.course_code || task.course_name} · Open recall →
                      </span>
                    </button>
                  ))}
                </div>
              )}
              {!taskError && !tasks && (
                <p className="empty-state">Loading study plan…</p>
              )}
              {tasks && !tasks.planned_items.length && !recallItems.length && (
                <div className="empty-state">
                  <p>No study sessions planned.</p>
                  <Link className="link-button" to="/materials?view=week">
                    View this week’s materials
                  </Link>
                </div>
              )}
              {!!tasks?.completed_recently.length && (
                <div className="today-completed">
                  <strong>Recently completed</strong>
                  {tasks.completed_recently.map((task) => (
                    <button
                      onClick={() =>
                        onOpenTask(task.course_id, task.concept_id)
                      }
                      key={task.id}
                    >
                      {task.concept_title} · Review your answer →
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
                      <h3>Professor signals</h3>
                      <Link to="/lens">All evidence</Link>
                    </div>
                    {
                      <div className="today-signals">
                        {tasks.signals.map((signal) => (
                          <div className="today-signal" key={signal.id}>
                            <small>
                              {signal.evidence_level} ·{" "}
                              {signal.verification === "verified"
                                ? "Verified source"
                                : "Unverified reference / analysis"}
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
                      <h3>Classroom</h3> <h3>Classroom</h3>
                      <Link to="/live">Open classroom</Link>
                    </div>
                    <div className="today-classroom">
                      <strong>Latest session · {classroom.status}</strong>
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
