import { useEffect, useMemo, useState } from "react";
import { Link, useLocation } from "react-router";
import {
  api,
  type Course,
  type Exam,
  type ExamInput,
  type ExamTopic,
  type ExamTopicInput,
  type ExamTopicRevision,
  type GraphRoute,
  type PlanItem,
  type StudyPlan,
} from "../../shared/api";
import { Heading, CourseNeeded } from "../learning/components";
import { ExamSettingsPanel } from "./ExamSettingsPanel";
import { ExamTopicEditor } from "./ExamTopicEditor";
import { StudyPlanPanel } from "./StudyPlanPanel";
import { MockExamPanel } from "./MockExamPanel";
import "./exam.css";

type Filter = "Exam signals" | "Lecture emphasis" | "Unassessed" | "All";

export function ExamPrepPage({ course }: { course: Course | null }) {
  const location = useLocation();
  const deepLink = new URLSearchParams(location.search);
  const requestedExamId = Number(deepLink.get("assessment")) || null;
  const requestedConceptId = Number(deepLink.get("concept")) || null;
  const [exams, setExams] = useState<Exam[]>([]);
  const [examTotal, setExamTotal] = useState(0);
  const [examId, setExamId] = useState<number | null>(null);
  const [creating, setCreating] = useState(false);
  const [topics, setTopics] = useState<ExamTopic[]>([]);
  const [topicTotal, setTopicTotal] = useState(0);
  const [topicId, setTopicId] = useState<number | null>(null);
  const [revisions, setRevisions] = useState<ExamTopicRevision[]>([]);
  const [plan, setPlan] = useState<StudyPlan | null>(null);
  const [planStale, setPlanStale] = useState(false);
  const [budget, setBudget] = useState(180);
  const [routes, setRoutes] = useState<GraphRoute[]>([]);
  const [filter, setFilter] = useState<Filter>("Exam signals");
  const [search, setSearch] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const exam = exams.find((item) => item.id === examId) ?? null;
  const topic = topics.find((item) => item.concept_id === topicId) ?? null;

  useEffect(() => {
    setExams([]);
    setExamId(null);
    setTopics([]);
    setTopicId(null);
    setPlan(null);
    setRoutes([]);
    if (!course) return;
    let live = true;
    setError("");
    void api
      .exams(course.id)
      .then((page) => {
        if (!live) return;
        setExams(page.items);
        setExamTotal(page.total);
        setExamId(
          page.items.find((item) => item.id === requestedExamId)?.id ??
            page.items[0]?.id ??
            null,
        );
      })
      .catch((issue) => live && setError((issue as Error).message));
    void api
      .graph(course.id)
      .then((graph) => live && setRoutes(graph.routes))
      .catch((issue) => live && setError((issue as Error).message));
    return () => {
      live = false;
    };
  }, [course?.id, requestedExamId]);

  useEffect(() => {
    setTopics([]);
    setTopicId(null);
    setPlan(null);
    setPlanStale(false);
    if (!examId) return;
    let live = true;
    void api
      .examTopics(examId)
      .then((page) => {
        if (!live) return;
        setTopics(page.items);
        setTopicTotal(page.total);
        if (
          requestedConceptId &&
          page.items.some((item) => item.concept_id === requestedConceptId)
        ) {
          setTopicId(requestedConceptId);
          setFilter("All");
        }
      })
      .catch((issue) => live && setError((issue as Error).message));
    void api
      .activePlan(examId)
      .then((value) => {
        if (!live) return;
        setPlan(value);
        if (value) setBudget(value.budget_minutes);
      })
      .catch((issue) => live && setError((issue as Error).message));
    return () => {
      live = false;
    };
  }, [examId, requestedConceptId]);

  useEffect(() => {
    setRevisions([]);
    if (!examId || !topicId) return;
    let live = true;
    void api
      .examTopicRevisions(examId, topicId)
      .then((items) => live && setRevisions(items))
      .catch((issue) => live && setError((issue as Error).message));
    return () => {
      live = false;
    };
  }, [examId, topicId]);

  useEffect(() => {
    if (topicId) {
      document.querySelector(".exam-topic-editor")?.scrollIntoView({
        block: "start",
      });
    }
  }, [topicId]);

  const shown = useMemo(
    () =>
      topics.filter((item) => {
        if (search && !item.title.toLowerCase().includes(search.toLowerCase()))
          return false;
        if (filter === "Exam signals") return item.evidence_level === "E3";
        if (filter === "Lecture emphasis") return item.evidence_level === "E2";
        return true;
      }),
    [topics, filter, search],
  );

  async function saveExam(input: ExamInput) {
    if (!course) return;
    setBusy(true);
    setError("");
    try {
      const saved =
        exam && !creating
          ? await api.updateExam(
              course.id,
              exam.id,
              exam.origin === "canvas_quiz"
                ? {
                    format_note: input.format_note,
                    allowed_aids: input.allowed_aids,
                    scope_note: input.scope_note,
                    rules_source: input.rules_source,
                  }
                : input,
            )
          : await api.createExam(course.id, input);
      setExams((current) =>
        exam && !creating
          ? current.map((item) => (item.id === saved.id ? saved : item))
          : [...current, saved],
      );
      if (!exam || creating) setExamTotal((total) => total + 1);
      setExamId(saved.id);
      setCreating(false);
      setNotice(
        "Assessment settings saved. Unknown rules remain unknown until verified.",
      );
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function saveTopic(value: ExamTopicInput) {
    if (!exam || !topic) return;
    setBusy(true);
    setError("");
    try {
      const saved = await api.updateExamTopic(exam.id, topic.concept_id, value);
      setTopics((current) =>
        current.map((item) =>
          item.concept_id === saved.concept_id ? saved : item,
        ),
      );
      setRevisions(await api.examTopicRevisions(exam.id, topic.concept_id));
      setPlanStale(!!plan);
      setNotice(
        "Decision saved with its reason. Regenerate the plan to use the new decision.",
      );
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function generatePlan() {
    if (!exam) return;
    setBusy(true);
    setError("");
    try {
      setPlan(await api.generatePlan(exam.id, budget));
      setPlanStale(false);
      setNotice(
        "Plan generated from current topic decisions within your time budget.",
      );
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function setPlanItem(item: PlanItem, status: PlanItem["status"]) {
    if (!exam) return;
    setBusy(true);
    setError("");
    try {
      await api.updatePlanItem(item.id, status);
      setPlan(await api.activePlan(exam.id));
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function moreTopics() {
    if (!exam) return;
    setBusy(true);
    try {
      const page = await api.examTopics(exam.id, topics.length);
      setTopics((current) => [...current, ...page.items]);
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function moreExams() {
    if (!course) return;
    try {
      const page = await api.exams(course.id, exams.length);
      setExams((current) => [...current, ...page.items]);
    } catch (issue) {
      setError((issue as Error).message);
    }
  }

  return (
    <>
      <Heading
        eyebrow={course?.code || course?.name}
        title="Exam Prep"
        action={
          course &&
          !creating && (
            <button className="primary" onClick={() => setCreating(true)}>
              Add assessment
            </button>
          )
        }
      />
      {!course ? (
        <CourseNeeded />
      ) : (
        <>
          {error && (
            <div className="error-banner" role="alert">
              {error}
              <button onClick={() => setError("")}>Dismiss</button>
            </div>
          )}
          {notice && (
            <div className="learning-notice" role="status">
              {notice}
            </div>
          )}
          {topics.some((item) => item.provenance === "reference_fixture") && (
            <div className="exam-fixture-note" role="status">
              Reference fixture: imported map claims and route names are not
              verified classroom or exam rules. Confirm scope from actual course
              instructions.
            </div>
          )}
          {creating && (
            <ExamSettingsPanel
              exam={null}
              busy={busy}
              onSave={saveExam}
              onCancel={() => setCreating(false)}
            />
          )}
          {!exam && !creating ? (
            <section className="panel exam-welcome">
              <h2>No exams listed here yet</h2>
              <p>
                Check <Link to="/materials?view=week">This week</Link> for exams
                posted as assignments.
              </p>
            </section>
          ) : (
            exam && (
              <div className="exam-layout">
                <div className="exam-main">
                  <section className="panel exam-priorities">
                    <div className="exam-panel-title">
                      <h3>Assessment priorities</h3>
                      <span>{topicTotal} concepts</span>
                    </div>
                    <div className="exam-controls">
                      <select
                        aria-label="Assessment"
                        value={exam.id}
                        onChange={(event) =>
                          setExamId(Number(event.target.value))
                        }
                      >
                        {exams.map((item) => (
                          <option key={item.id} value={item.id}>
                            {item.origin === "canvas_quiz" ? "Canvas · " : ""}
                            {item.title}
                          </option>
                        ))}
                      </select>
                      <input
                        aria-label="Search exam topics"
                        placeholder="Find a concept…"
                        value={search}
                        onChange={(event) => setSearch(event.target.value)}
                      />
                    </div>
                    {examTotal > exams.length && (
                      <button onClick={() => void moreExams()}>
                        Load more assessments
                      </button>
                    )}
                    <div
                      className="exam-tabs"
                      role="group"
                      aria-label="Filter concepts"
                    >
                      {(
                        [
                          "Exam signals",
                          "Lecture emphasis",
                          "Unassessed",
                          "All",
                        ] as Filter[]
                      ).map((value) => (
                        <button
                          key={value}
                          className={filter === value ? "active" : ""}
                          onClick={() => setFilter(value)}
                        >
                          {value}
                        </button>
                      ))}
                    </div>
                    <div className="exam-table-wrap" key={exam.id + filter}>
                      <table>
                        <thead>
                          <tr>
                            <th>Concept / source</th>
                            <th>Evidence</th>
                            <th>Importance</th>
                            <th>Mastery</th>
                            <th>Next</th>
                          </tr>
                        </thead>
                        <tbody>
                          {shown.map((item) => (
                            <tr
                              key={item.concept_id}
                              className={
                                topicId === item.concept_id ? "selected" : ""
                              }
                            >
                              <td>
                                <button
                                  className="exam-concept"
                                  onClick={() => setTopicId(item.concept_id)}
                                >
                                  {item.title}
                                </button>
                                <small>{item.source_title}</small>
                                <small>Scope: {item.scope}</small>
                              </td>
                              <td className="exam-evidence">
                                {item.evidence_level}
                              </td>
                              <td>{item.importance}</td>
                              <td>Not assessed</td>
                              <td>
                                <Link to={`/study?concept=${item.concept_id}`}>
                                  Study
                                </Link>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                      {!shown.length && (
                        <div className="empty-state">
                          No concepts match this view. Change the filter or add
                          source-grounded concepts in Knowledge.
                        </div>
                      )}
                    </div>
                    {topicTotal > topics.length && (
                      <button onClick={() => void moreTopics()} disabled={busy}>
                        Load more concepts ({topics.length} of {topicTotal})
                      </button>
                    )}
                    <p className="source-note">
                      Scope, evidence, importance and mastery are independent.
                      Evidence labels do not predict exam questions. Search and
                      filters apply to {topics.length} loaded concepts.
                    </p>
                    {topic && (
                      <ExamTopicEditor
                        topic={topic}
                        courseId={course.id}
                        revisions={revisions}
                        busy={busy}
                        onSave={saveTopic}
                      />
                    )}
                  </section>
                  {routes.length > 0 && (
                    <section className="panel exam-routes">
                      <h3>Reasoning routes</h3>
                      {routes.map((route) => (
                        <div className="exam-route" key={route.id}>
                          <span className="exam-route-number">
                            {route.position}
                          </span>
                          <div>
                            <strong>{route.title}</strong>
                            <small>
                              {route.steps.length} reasoning steps · Mastery not
                              assessed
                              {route.provenance === "reference_fixture" &&
                                " · Unverified reference"}
                            </small>
                          </div>
                          <Link to={`/knowledge?route=${route.id}`}>
                            Open route
                          </Link>
                        </div>
                      ))}
                    </section>
                  )}
                  <MockExamPanel key={exam.id} exam={exam} />
                </div>
                <div className="exam-side">
                  <StudyPlanPanel
                    plan={plan}
                    budget={budget}
                    onBudget={setBudget}
                    onGenerate={generatePlan}
                    onStatus={setPlanItem}
                    busy={busy}
                  />
                  {planStale && (
                    <div className="learning-notice" role="status">
                      The plan predates your latest topic decision. Regenerate
                      it to apply the change.
                    </div>
                  )}
                  <ExamSettingsPanel
                    exam={exam}
                    busy={busy}
                    onSave={saveExam}
                  />
                </div>
              </div>
            )
          )}
        </>
      )}
    </>
  );
}
