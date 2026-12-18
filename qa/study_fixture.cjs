// Point the QA API at the isolated saidtwice_test database. Start Vite with VITE_SHOW_FIXTURES=true.
// Run backend/tests/study_fixture.py and set SAIDTWICE_QA_COURSE_ID to the ID it prints.
// Use the same Vite proxy as the browser and check the course before any writes.
const port = Number(process.env.SAIDTWICE_QA_PORT || 5173);
const base = 'http://127.0.0.1:' + port;
const api = base + '/api';

async function openFixture(page) {
  page.setDefaultTimeout(8000);
  const id = Number(process.env.SAIDTWICE_QA_COURSE_ID);
  if (!Number.isInteger(id) || id < 1) throw new Error("Set SAIDTWICE_QA_COURSE_ID from backend/tests/study_fixture.py");
  const course = await json(await page.request.get(`${api}/courses/${id}`), "fixture");
  if (course.code !== "TEST-REVIEW" || course.name !== "TEST FIXTURE — Library survey") {
    throw new Error("Use an isolated saidtwice_test server with the synthetic library survey");
  }
  await page.addInitScript((id) => localStorage.setItem("saidtwice_course_id", String(id)), course.id);
  return course;
}

async function json(response, label) {
  if (!response.ok()) throw new Error(`${label}: ${response.status()} ${await response.text()}`);
  return response.json();
}

async function seedPlan(request, course) {
  const exams = await json(await request.get(`${api}/courses/${course.id}/assessments`), "exams");
  let exam = exams.items.find((item) => item.title === "TEST FIXTURE — Survey review");
  if (!exam) exam = await json(await request.post(`${api}/courses/${course.id}/assessments`, {
    data: { title: "TEST FIXTURE — Survey review", format_note: "Fixture only; verify real rules", rules_source: "QA fixture, unverified" },
  }), "create exam");
  const graph = await json(await request.get(`${api}/courses/${course.id}/graph`), "graph");
  const topics = await json(await request.get(`${api}/assessments/${exam.id}/topics?limit=100`), "exam topics");
  for (const concept of graph.nodes.slice(0, 3)) {
    const existing = topics.items.find((item) => item.concept_id === concept.id);
    if (existing?.scope === "in" && existing?.importance === "high") continue;
    await json(await request.patch(`${api}/assessments/${exam.id}/topics/${concept.id}`, {
      data: { scope: "in", importance: "high", reason: "QA fixture selection; real scope unverified", source_passage_id: concept.source_passage_id },
    }), "scope fixture");
  }
  await json(await request.post(`${api}/assessments/${exam.id}/plan`, { data: { budget_minutes: 60 } }), "create plan");
}

module.exports = { base, api, openFixture, json, seedPlan };
