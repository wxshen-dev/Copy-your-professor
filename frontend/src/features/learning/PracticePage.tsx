import { useEffect, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router";
import {
  api,
  type Course,
  type PracticeQuestion,
  type PracticeResult,
  type PracticeResultSummary,
  type PracticeRoute,
} from "../../shared/api";
import { CourseNeeded, Heading, Locator } from "./components";
import { QuestionAuthor } from "./QuestionAuthor";
import "./practice.css";

function summary(result: PracticeResult): PracticeResultSummary {
  return {
    id: result.id,
    question_id: result.question_id,
    course_id: result.course_id,
    self_rating: result.self_rating,
    checked_count: result.checked_steps?.length ?? 0,
    reviewed_at: result.reviewed_at,
    created_at: result.created_at,
  };
}

export function PracticePage({ course }: { course: Course | null }) {
  const [params, setParams] = useSearchParams();
  const [routes, setRoutes] = useState<PracticeRoute[]>([]);
  const [questions, setQuestions] = useState<PracticeQuestion[]>([]);
  const [history, setHistory] = useState<PracticeResultSummary[]>([]);
  const [answer, setAnswer] = useState("");
  const [confidence, setConfidence] =
    useState<PracticeResult["self_rating"]>("unsure");
  const [result, setResult] = useState<PracticeResult | null>(null);
  const [checked, setChecked] = useState<number[]>([]);
  const [mistake, setMistake] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const routeId = Number(params.get("route"));
  const manualQuestionId = Number(params.get("question"));
  const manualQuestions = questions.filter((item) => item.route_id === null);
  const activeRoute = routes.find((item) => item.id === routeId) ?? routes[0];
  const question =
    (manualQuestionId &&
      manualQuestions.find((item) => item.id === manualQuestionId)) ||
    questions.find((item) => item.route_id === activeRoute?.id);
  const selectorValue =
    manualQuestionId && question?.route_id === null
      ? `question:${manualQuestionId}`
      : `route:${activeRoute?.id ?? ""}`;

  useEffect(() => {
    setRoutes([]);
    setQuestions([]);
    setHistory([]);
    setResult(null);
    setAnswer("");
    setError("");
    if (!course) return;
    let live = true;
    Promise.all([
      api.practiceRoutes(course.id),
      api.questions(course.id),
      api.practiceResults(course.id),
    ])
      .then(([routeRows, questionPage, resultPage]) => {
        if (!live) return;
        setRoutes(routeRows);
        setQuestions(questionPage.items);
        setHistory(resultPage.items);
      })
      .catch((issue) => live && setError((issue as Error).message));
    return () => {
      live = false;
    };
  }, [course?.id]);

  function chooseRoute(id: number) {
    setParams({ route: String(id) });
    setAnswer("");
    setResult(null);
    setChecked([]);
    setMistake("");
    setNotice("");
  }

  function chooseQuestion(id: number) {
    setParams({ question: String(id) });
    setAnswer("");
    setResult(null);
    setChecked([]);
    setMistake("");
    setNotice("");
  }

  async function publish() {
    if (!course || !activeRoute) return;
    setBusy(true);
    setError("");
    try {
      const item = await api.publishQuestion(course.id, activeRoute.id);
      setQuestions((old) => [item, ...old.filter((row) => row.id !== item.id)]);
      setRoutes((old) =>
        old.map((row) =>
          row.id === activeRoute.id ? { ...row, question_id: item.id } : row,
        ),
      );
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!question || !answer.trim()) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const saved = await api.submitPractice(question.id, answer, confidence);
      setResult(saved);
      setHistory((old) => [summary(saved), ...old]);
      setChecked([]);
      setMistake("");
      setNotice(
        "Answer saved. Compare your response with each source-linked step below.",
      );
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function saveReview() {
    if (!result) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const saved = await api.reviewPractice(result.id, checked, mistake);
      setResult(saved);
      setHistory((old) =>
        old.map((row) => (row.id === saved.id ? summary(saved) : row)),
      );
      setNotice(
        "Self-check saved. Missing steps appear as review tasks in Today; assessed mastery is unchanged.",
      );
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function openResult(item: PracticeResultSummary) {
    setBusy(true);
    setError("");
    try {
      const saved = await api.practiceResult(item.id);
      const old = questions.find((row) => row.id === item.question_id);
      if (old?.route_id) chooseRoute(old.route_id);
      else if (old) chooseQuestion(old.id);
      setResult(saved);
      setAnswer(saved.answer_text);
      setChecked(saved.checked_steps ?? []);
      setMistake(saved.mistake_note ?? "");
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <Heading eyebrow={course?.code || course?.name} title="Practice" />
      {!course ? (
        <CourseNeeded />
      ) : (
        <>
          {error && (
            <div className="error-banner" role="alert">
              {error}
            </div>
          )}
          {notice && (
            <div className="learning-notice" role="status">
              {notice}
            </div>
          )}
          <div className="practice-layout">
            <section className="panel practice-workspace">
              <h2>
                {routes.length || manualQuestions.length
                  ? "Reasoning practice"
                  : "No questions yet"}
              </h2>
              {routes.length || manualQuestions.length ? (
                <>
                  <label className="practice-route-picker">
                    Select a route or question
                    <select
                      aria-label="Select a route or question"
                      value={selectorValue}
                      onChange={(event) => {
                        const [kind, id] = event.target.value.split(":");
                        if (kind === "question") chooseQuestion(Number(id));
                        else chooseRoute(Number(id));
                      }}
                    >
                      {routes.map((item) => (
                        <option key={item.id} value={`route:${item.id}`}>
                          {item.title}
                        </option>
                      ))}
                      {manualQuestions.map((item) => (
                        <option key={item.id} value={`question:${item.id}`}>
                          {item.title} · student-authored {item.question_type}
                        </option>
                      ))}
                    </select>
                  </label>
                  {!manualQuestionId &&
                    activeRoute?.provenance === "reference_fixture" && (
                      <p className="practice-source-note">
                        Reference route · unverified course analysis
                      </p>
                    )}
                  {!question ? (
                    <div className="practice-empty">
                      <p>
                        This route has a question and source-linked steps.
                        Prepare its practice snapshot to begin.
                      </p>
                      <button
                        className="primary"
                        type="button"
                        disabled={busy}
                        onClick={() => void publish()}
                      >
                        Prepare question
                      </button>
                    </div>
                  ) : (
                    <>
                      <div className="eyebrow practice-kind">
                        {question.question_type === "route"
                          ? "ROUTE / REASONING APPLICATION"
                          : `${question.question_type.toUpperCase()} / STUDENT-AUTHORED`}
                      </div>
                      <p className="practice-prompt" key={question.id}>
                        {question.prompt}
                      </p>
                      <form onSubmit={(event) => void submit(event)}>
                        <label
                          className="practice-answer-label"
                          htmlFor="practice-answer"
                        >
                          Your answer
                        </label>
                        <textarea
                          id="practice-answer"
                          rows={7}
                          maxLength={10000}
                          required
                          value={answer}
                          onChange={(event) => setAnswer(event.target.value)}
                          placeholder="Write your answer before revealing the rubric..."
                        />
                        <div className="practice-actions">
                          <label>
                            Confidence{" "}
                            <select
                              value={confidence}
                              onChange={(event) =>
                                setConfidence(
                                  event.target
                                    .value as PracticeResult["self_rating"],
                                )
                              }
                            >
                              <option value="unsure">Unsure</option>
                              <option value="partial">Partly confident</option>
                              <option value="confident">Confident</option>
                            </select>
                          </label>
                          <button
                            className="primary"
                            disabled={
                              busy ||
                              !answer.trim() ||
                              result?.question_id === question.id
                            }
                          >
                            Submit and reveal rubric
                          </button>
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() => {
                              setAnswer("");
                              setResult(null);
                              setChecked([]);
                              setMistake("");
                              setNotice("");
                            }}
                          >
                            Reset attempt
                          </button>
                        </div>
                      </form>
                      {result?.question_id === question.id && (
                        <div className="practice-rubric">
                          <div className="learning-notice">
                            {question.question_type === "route"
                              ? "Self-check rubric from the saved course route. "
                              : "Self-check criteria written by a student. "}
                            This is not AI grading. Mark only steps your own
                            answer actually covered.
                          </div>
                          <h3>Reasoning steps</h3>
                          {result.rubric.map((step, index) => (
                            <label
                              className="practice-step"
                              key={`${result.id}-${index}`}
                            >
                              <input
                                type="checkbox"
                                checked={checked.includes(index)}
                                onChange={(event) =>
                                  setChecked((old) =>
                                    event.target.checked
                                      ? [...old, index]
                                      : old.filter((value) => value !== index),
                                  )
                                }
                              />
                              <span>
                                <strong>{step.concept_title}</strong>
                                <small>{step.criterion}</small>
                                <Link
                                  to={`/knowledge?concept=${step.concept_id}`}
                                >
                                  Inspect concept and source ·{" "}
                                  <Locator
                                    kind={step.locator_kind}
                                    index={step.locator_index}
                                  />
                                </Link>
                              </span>
                            </label>
                          ))}
                          <label className="practice-mistake">
                            Missing reasoning or misconception
                            <textarea
                              rows={3}
                              maxLength={4000}
                              value={mistake}
                              onChange={(event) =>
                                setMistake(event.target.value)
                              }
                              placeholder="What would you fix in your next answer?"
                            />
                          </label>
                          <div className="practice-review-actions">
                            <strong>
                              {checked.length} / {result.rubric.length}{" "}
                              self-checked
                            </strong>
                            <button
                              className="primary"
                              type="button"
                              disabled={busy}
                              onClick={() => void saveReview()}
                            >
                              Save self-check
                            </button>
                          </div>
                        </div>
                      )}
                    </>
                  )}
                </>
              ) : (
                <div className="practice-empty">
                  <p>
                    Start with a course concept or create a question from an
                    existing one.
                  </p>
                  <Link className="link-button" to="/knowledge">
                    Open Knowledge map
                  </Link>
                </div>
              )}
            </section>
            <aside className="practice-aside">
              {history.length > 0 && (
                <section className="panel">
                  <h2>Practice history</h2>
                  {history.map((item) => (
                    <div className="practice-history-row" key={item.id}>
                      <span>
                        <strong>
                          {questions.find((row) => row.id === item.question_id)
                            ?.title || `Question ${item.question_id}`}
                        </strong>
                        <small>
                          {item.reviewed_at
                            ? `${item.checked_count} self-checked`
                            : "Awaiting self-check"}{" "}
                          · {new Date(item.created_at).toLocaleString()}
                        </small>
                      </span>
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => void openResult(item)}
                      >
                        Open
                      </button>
                    </div>
                  ))}
                </section>
              )}
              <QuestionAuthor
                courseId={course.id}
                onCreated={(item) => {
                  setQuestions((old) => [item, ...old]);
                  chooseQuestion(item.id);
                }}
              />
            </aside>
          </div>
        </>
      )}
    </>
  );
}
