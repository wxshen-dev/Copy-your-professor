/* Browser check for the explicit local Canvas quiz fixture, never a live account. */
const { chromium } = require("../frontend/node_modules/playwright-core");
const { mkdir } = require("node:fs/promises");
const path = require("node:path");

const courseId = Number(process.env.SAIDTWICE_QA_COURSE_ID);
if (!Number.isInteger(courseId) || courseId < 1) throw new Error("Set SAIDTWICE_QA_COURSE_ID");

async function main() {
  const output = path.join(__dirname, "frontend", "phase-5");
  await mkdir(output, { recursive: true });
  const browser = await chromium.launch({
    executablePath: "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
    headless: true,
  });
  try {
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    await context.addInitScript((id) => localStorage.setItem("saidtwice_course_id", String(id)), courseId);
    const page = await context.newPage();
    await page.goto("http://127.0.0.1:5173/exam");
    await page.getByRole("option", { name: "Canvas · TEST FIXTURE — Canvas final quiz" }).waitFor({ state: "attached" });
    const settings = page.locator(".exam-settings");
    if (await settings.getByRole("textbox", { name: "Title" }).isEnabled()) throw new Error("Canvas title must be read only");
    if (await settings.getByLabel("Date and time").isEnabled()) throw new Error("Canvas date must be read only");
    await page.screenshot({ path: path.join(output, "exam_canvas_import_actual_1440.png") });
    await settings.getByRole("textbox", { name: "Scope note" }).fill("Fixture student rule note; actual scope not verified");
    await settings.getByRole("button", { name: "Save settings" }).click();
    await page.getByText("Assessment settings saved.", { exact: false }).waitFor();
    await page.reload();
    await page.getByRole("option", { name: "Canvas · TEST FIXTURE — Canvas final quiz" }).waitFor({ state: "attached" });
    const saved = await page.locator(".exam-settings").getByRole("textbox", { name: "Scope note" }).inputValue();
    if (saved !== "Fixture student rule note; actual scope not verified") throw new Error("Local rule note did not persist");
    await page.screenshot({ path: path.join(output, "exam_canvas_notes_saved_actual_1440.png") });
    console.log("Canvas fixture quiz title/date read only; local scope note saved and survived reload");
  } finally {
    await browser.close();
  }
}

main().catch((error) => { console.error(error); process.exitCode = 1; });
