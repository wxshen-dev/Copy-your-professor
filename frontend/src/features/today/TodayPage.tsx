import { useEffect, useState } from "react";
import { api, type Course, type TodayTasks } from "../../shared/api";
import { PageHeading } from "../../shared/ui/PageHeading";

export function Today({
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
    api
      .today()
      .then((value) => live && setTasks(value))
      .catch((issue) => live && setTaskError((issue as Error).message));
    return () => {
      live = false;
    };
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
                {activeCourse.name} is ready. Study tasks appear when you create
                a concept from a source passage.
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
              {taskError ? (
                <div className="form-error" role="alert">
                  {taskError}
                </div>
              ) : tasks?.items.length ? (
                <div className="today-tasks">
                  {tasks.items.map((task) => (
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
              ) : (
                <div className="empty-state">
                  No open recall tasks. Add a source in Materials, then create a
                  concept from its passage.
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
