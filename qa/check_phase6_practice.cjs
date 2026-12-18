/* Browser verification against the isolated, explicitly unverified reference fixture. */
const { chromium } = require("../frontend/node_modules/playwright-core");
const { mkdir, readFile } = require("node:fs/promises");
const path = require("node:path");

const courseId = Number(process.env.CYP_QA_COURSE_ID);
if (!Number.isInteger(courseId) || courseId < 1) throw new Error("Set CYP_QA_COURSE_ID to an isolated fixture course");

async function main() {
  const { routes } = JSON.parse(await readFile(path.join(__dirname, "fixtures", "ist501a_map.json"), "utf8"));
  if (!routes[0]?.question) throw new Error("Regenerate the local reference fixture before testing practice");
  const output = path.join(__dirname, "frontend", "phase-6");
  await mkdir(output, { recursive: true });
  const browser = await chromium.launch({ executablePath: "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe", headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  await context.addInitScript((id) => localStorage.setItem("cyp_course_id", String(id)), courseId);
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("response", (response) => { if (response.url().includes("/questions/generate")) console.log(`Question publish HTTP ${response.status()}`); });
  await page.goto("http://127.0.0.1:5173/practice");
  await page.getByRole("heading", { name: "Practice", exact: true }).waitFor();
  await page.getByRole("combobox", { name: "Select a route or question" }).waitFor();
  const prepare = page.getByRole("button", { name: "Prepare question" });
  if (await prepare.isVisible()) {
    await prepare.click();
    const failed = page.getByRole("alert");
    if (await failed.count()) throw new Error(`Publish failed in browser: ${await failed.innerText()}`);
  }
  await page.getByText(routes[0].question, { exact: false }).waitFor();
  if (await page.getByRole("heading", { name: "Self-check · Course route" }).count()) throw new Error("Rubric leaked before submission");
  for (const [width, height] of [[1440, 900], [1024, 768], [390, 844]]) {
    await page.setViewportSize({ width, height });
    await page.screenshot({ path: path.join(output, `practice_before_${width}.png`) });
    const extent = await page.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
    if (extent[0] > extent[1]) throw new Error(`Practice overflows ${width}: ${extent}`);
  }
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.getByLabel("Your answer").fill("Random assignment supports a true experiment, but convenience recruitment limits who can be generalized to.");
  await page.getByRole("button", { name: "Submit and reveal rubric" }).click();
  await page.getByRole("heading", { name: "Self-check · Course route" }).waitFor();
  await page.getByRole("checkbox").first().check();
  await page.getByPlaceholder("What would you fix in your next answer?").fill("I need to state the external validity limitation more precisely.");
  await page.getByRole("button", { name: "Save self-check" }).click();
  await page.getByText("Self-check saved.", { exact: false }).waitFor();
  await page.screenshot({ path: path.join(output, "practice_after_1440.png"), fullPage: true });
  await page.reload();
  await page.getByRole("button", { name: "Open" }).first().click();
  await page.getByRole("heading", { name: "Self-check · Course route" }).waitFor();
  if (!await page.getByRole("checkbox").first().isChecked()) throw new Error("Self-check was not persisted");
  await page.goto("http://127.0.0.1:5173/");
  await page.getByRole("heading", { name: "Today", exact: true }).waitFor();
  await page.screenshot({ path: path.join(output, "today_after_review_1440.png") });
  if (errors.length) throw new Error(errors.join("; "));
  await browser.close();
  console.log(`Practice submission, rubric reveal, self-check reload and responsive screenshots passed: ${output}`);
}

main().catch((error) => { console.error(error); process.exitCode = 1; });
