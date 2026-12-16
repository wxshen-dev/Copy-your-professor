import { useEffect, useState } from "react";
import { Link } from "react-router";
import {
  api,
  type Exam,
  type MockExam,
  type MockExamSummary,
} from "../../shared/api";

function elapsed(start: string, end: string): string {
  const seconds = Math.floor(
    Math.max(0, Date.parse(end) - Date.parse(start)) / 1000,
  );
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

export function MockExamPanel({ exam }: { exam: Exam }) {
  const [runs, setRuns] = useState<MockExamSummary[]>([]);
  const [run, setRun] = useState<MockExam | null>(null);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [count, setCount] = useState(5);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [now, setNow] = useState(Date.now());

  useEffect(() => {
    if (!run || run.status !== "in_progress") return;
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, [run?.id, run?.status]);

  useEffect(() => {
    setRuns([]);
    setRun(null);
    setDrafts({});
    setError("");
    setNotice("");
    let live = true;
    api
      .mockExams(exam.id)
      .then((page) => {
        if (live) setRuns(page.items);
      })
      .catch((issue) => {
        if (live) setError((issue as Error).message);
      });
    return () => {
      live = false;
    };
  }, [exam.id]);

  async function start() {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const created = await api.startMockExam(exam.id, count);
      setRun(created);
      setDrafts(created.answers);
      setRuns((await api.mockExams(exam.id)).items);
      setNotice(
        "Mock exam started from explicitly included, sourced questions.",
      );
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function open(id: number) {
    setBusy(true);
    setError("");
    try {
      const opened = await api.mockExam(id);
      setRun(opened);
      setDrafts(opened.answers);
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function save(questionId: number) {
    if (!run) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const saved = await api.saveMockAnswer(
        run.id,
        questionId,
        drafts[String(questionId)] || "",
      );
      setRun(saved);
      setRuns((await api.mockExams(exam.id)).items);
      setNotice("Answer saved in PostgreSQL. You can resume after reloading.");
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function submit() {
    if (!run) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const submitted = await api.submitMockExam(run.id);
      setRun(submitted);
      setRuns((await api.mockExams(exam.id)).items);
      setNotice(
        "Submitted. Source-linked criteria are revealed for your own review; no model score or mastery level was assigned.",
      );
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel mock-exam-panel" aria-label="Mock exam">
      <div className="exam-panel-title">
        <h3>Mock exam</h3>
        <span>Source-linked practice · no model score</span>
      </div>
      <p>
        Use questions whose concepts are explicitly included in this assessment.
        The recorded rule source is shown below; verify it against your course
        before treating it as exam guidance.
      </p>
      <p className="source-note">
        Rules:{" "}
        {exam.rules_source ||
          "Unknown — record actual or user-set rules in Assessment settings."}
      </p>
      <div className="mock-exam-actions">
        <label>
          Questions{" "}
          <input
            type="number"
            min={1}
            max={10}
            value={count}
            onChange={(event) => setCount(Number(event.target.value))}
          />
        </label>
        <button
          className="primary"
          disabled={busy || !exam.rules_source}
          onClick={() => void start()}
        >
          Start mock exam
        </button>
      </div>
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
      {runs.length > 0 && (
        <div className="mock-exam-runs">
          <strong>Saved runs</strong>
          {runs.map((item) => (
            <button
              type="button"
              key={item.id}
              disabled={busy}
              onClick={() => void open(item.id)}
            >
              Run {item.id} ·{" "}
              {item.status === "submitted"
                ? "Submitted"
                : `${item.answered_count}/${item.question_count} saved`}
            </button>
          ))}
        </div>
      )}
      {run && (
        <div className="mock-exam-workspace">
          <p>
            <strong>Run {run.id}</strong> ·{" "}
            {run.status === "submitted"
              ? "Submitted"
              : `${Object.keys(run.answers).length}/${run.questions.length} answers saved`}
          </p>
          <p className="source-note">
            Elapsed:{" "}
            {elapsed(
              run.created_at,
              run.submitted_at || new Date(now).toISOString(),
            )}{" "}
            · No time limit recorded
          </p>
          <p className="source-note">
            Rule source saved with this run: {run.rules_note}
          </p>
          {run.questions.map((question, index) => (
            <article className="mock-exam-question" key={question.id}>
              <small>
                Question {index + 1} · {question.question_type} ·{" "}
                {question.provenance === "student"
                  ? "Student-authored"
                  : "Unverified source route"}
              </small>
              <h4>{question.title}</h4>
              <p>{question.prompt}</p>
              <label>
                Answer
                <textarea
                  rows={6}
                  value={drafts[String(question.id)] ?? ""}
                  disabled={run.status === "submitted"}
                  onChange={(event) =>
                    setDrafts((old) => ({
                      ...old,
                      [String(question.id)]: event.target.value,
                    }))
                  }
                />
              </label>
              {run.status === "in_progress" && (
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void save(question.id)}
                >
                  Save answer
                </button>
              )}
              {question.rubric && (
                <div className="mock-exam-rubric">
                  <strong>Source-linked criteria for self-review</strong>
                  {question.rubric.map((step, stepIndex) => (
                    <div key={stepIndex}>
                      <span>
                        {stepIndex + 1}. {step.criterion}
                      </span>
                      <Link
                        to={`/materials?material=${step.material_id}&passage=${step.source_passage_id}&locator=${step.locator_index}`}
                      >
                        {step.concept_title} · {step.locator_kind}{" "}
                        {step.locator_index}
                      </Link>
                    </div>
                  ))}
                </div>
              )}
            </article>
          ))}
          {run.status === "in_progress" && (
            <button
              className="primary"
              type="button"
              disabled={
                busy || Object.keys(run.answers).length !== run.questions.length
              }
              onClick={() => void submit()}
            >
              Submit and reveal criteria
            </button>
          )}
        </div>
      )}
    </section>
  );
}
