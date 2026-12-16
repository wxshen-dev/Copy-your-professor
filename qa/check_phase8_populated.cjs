/* Visual and keyboard check with the explicitly unverified reference fixture. */
const { chromium } = require("../frontend/node_modules/playwright-core");
const { mkdir } = require("node:fs/promises");
const path = require("node:path");

const base = "http://127.0.0.1:5173";
const api = "http://127.0.0.1:8000";
const routes = [
  ["today", "/", "Today"], ["courses", "/courses", "Courses"],
  ["materials", "/materials", "Materials"],
  ["professor", "/lens", "Professor"], ["knowledge", "/knowledge", "Knowledge"],
  ["live", "/live", "Live"],
  ["exam", "/exam", "Exam"], ["study", "/study", "Study"],
  ["practice", "/practice", "Practice"], ["settings", "/settings", "Settings"],
];

async function fixtureCourse(request) {
  let offset = 0;
  for (;;) {
    const response = await request.get(`${api}/courses?limit=100&offset=${offset}`);
    if (!response.ok()) throw new Error(`Course listing: ${response.status()}`);
    const data = await response.json();
    const found = data.items.find((item) => item.code === "FIX501A");
    if (found) return found;
    offset += data.items.length;
    if (offset >= data.total || !data.items.length) break;
  }
  throw new Error("Run qa/load_reference_fixture.py against cyp_test first");
}

async function json(response, label) {
  if (!response.ok()) throw new Error(`${label}: ${response.status()} ${await response.text()}`);
  return response.json();
}

async function seedWorkflow(request, course) {
  const exams = await json(await request.get(`${api}/courses/${course.id}/assessments`), "exams");
  let exam = exams.items.find((item) => item.title === "QA REFERENCE — exam rules to verify");
  if (!exam) exam = await json(await request.post(`${api}/courses/${course.id}/assessments`, {
    data: { title: "QA REFERENCE — exam rules to verify", format_note: "Fixture only; verify real rules", rules_source: "QA fixture, unverified" },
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
  const currentPlan = await json(await request.get(`${api}/assessments/${exam.id}/plan`), "plan");
  if (!currentPlan) await json(await request.post(`${api}/assessments/${exam.id}/plan`, { data: { budget_minutes: 60 } }), "create plan");

  const routes = await json(await request.get(`${api}/courses/${course.id}/practice-routes`), "practice routes");
  const first = routes.find((item) => item.question_id) ?? routes[0];
  if (first && !first.question_id) await json(await request.post(`${api}/courses/${course.id}/questions/generate`, {
    data: { route_id: first.id },
  }), "publish route question");

  const lectures = await json(await request.get(`${api}/courses/${course.id}/lectures`), "lectures");
  if (!lectures.items.some((item) => item.origin === "fixture")) {
    const lecture = await json(await request.post(`${api}/courses/${course.id}/lectures`, {
      data: { mode: "captions_only", origin: "fixture", permission_confirmed: true },
    }), "create fixture lecture");
    await json(await request.post(`${api}/lectures/${lecture.id}/segments`, {
      data: { sequence: 1, start_ms: 0, end_ms: 7000, text: "QA fixture: compare a study design with its validity threat.", speaker: "Speaker 1" },
    }), "fixture segment");
    await json(await request.post(`${api}/lectures/${lecture.id}/end`), "end fixture lecture");
  }
}

async function main() {
  const output = path.join(__dirname, "frontend", "phase-8", "populated");
  await mkdir(output, { recursive: true });
  const browser = await chromium.launch({ executablePath: "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe", headless: true });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    const course = await fixtureCourse(page.request);
    await seedWorkflow(page.request, course);
    await page.addInitScript((id) => localStorage.setItem("cyp_course_id", String(id)), course.id);
    for (const [width, height] of [[1440, 900], [1024, 768], [390, 844]]) {
      await page.setViewportSize({ width, height });
      for (const [name, route] of routes) {
        const response = await page.goto(`${base}${route}`, { waitUntil: "networkidle" });
        if (!response.ok()) throw new Error(`${name}: HTTP ${response.status()}`);
        await page.locator("main").waitFor();
        await page.waitForTimeout(250);
        const content = await page.locator("main").innerText();
        if (!content.trim()) throw new Error(`${name}: empty main`);
        if (name === "knowledge" && !content.includes("Knowledge")) throw new Error("Knowledge page failed to render");
        if (name === "materials" && !content.includes("REFERENCE FIXTURE")) throw new Error("Reference material missing");
        await page.screenshot({ path: path.join(output, `${name}_${width}.png`), fullPage: true });
        const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
        if (overflow > 1) throw new Error(`${name}: horizontal overflow ${overflow}px at ${width}`);
      }
    }
    // Real keyboard behavior: a native navigation link responds to Enter.
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto(`${base}/courses`, { waitUntil: "networkidle" });
    const materialsLink = page.getByRole("link", { name: /Materials/i }).first();
    await materialsLink.focus();
    await page.keyboard.press("Enter");
    await page.waitForURL(/\/materials$/);
    await page.goto(`${base}/courses`, { waitUntil: "networkidle" });
    const selected = page.locator('.course-card[aria-current="true"]');
    await selected.focus();
    await page.keyboard.press("Enter");
    await page.waitForURL(/\/materials$/);
    await page.goto(`${base}/knowledge`, { waitUntil: "networkidle" });
    await page.getByRole("button", { name: "Show all" }).click();
    await page.screenshot({ path: path.join(output, "knowledge_full_map_1440.png"), fullPage: true });
    await page.getByRole("combobox", { name: "Filter by evidence level" }).selectOption("E3");
    await page.screenshot({ path: path.join(output, "knowledge_e3_1440.png"), fullPage: true });
    await page.getByRole("combobox", { name: "Filter by evidence level" }).selectOption("All");
    const outline = page.getByRole("tab", { name: "Outline" });
    await outline.focus();
    await page.keyboard.press("Enter");
    if (await outline.getAttribute("aria-selected") !== "true") throw new Error("Knowledge Outline tab did not respond to Enter");
    await page.screenshot({ path: path.join(output, "knowledge_outline_1440.png"), fullPage: true });
    await page.goto(`${base}/live`, { waitUntil: "networkidle" });
    const focus = page.getByRole("button", { name: "Focus mode" });
    await focus.focus();
    await page.keyboard.press("Enter");
    await page.getByRole("button", { name: "Exit focus mode" }).waitFor();
    await page.screenshot({ path: path.join(output, "live_focus_1440.png"), fullPage: true });
    if (errors.length) throw new Error(errors.join("; "));
    console.log(`Populated fixture ${course.id}: 10 routes × 3 sizes, no page errors/overflow; keyboard navigation, tabs and focus mode passed. ${output}`);
  } finally { await browser.close(); }
}

main().catch((error) => { console.error(error); process.exitCode = 1; });
