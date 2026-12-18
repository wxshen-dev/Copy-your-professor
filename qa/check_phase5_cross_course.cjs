/* Verify secondary course task placement and Start navigation in local QA. */
const { chromium } = require("../frontend/node_modules/playwright-core");
const { mkdir } = require("node:fs/promises");
const path = require("node:path");

const primary = Number(process.env.SAIDTWICE_QA_COURSE_ID);
const secondary = Number(process.env.SAIDTWICE_QA_SECOND_COURSE_ID);
const concept = Number(process.env.SAIDTWICE_QA_SECOND_CONCEPT_ID);
if (![primary, secondary, concept].every((id) => Number.isInteger(id) && id > 0)) throw new Error("Set QA course and concept IDs");

async function main() {
  const output = path.join(__dirname, "frontend", "phase-5");
  await mkdir(output, { recursive: true });
  const browser = await chromium.launch({ executablePath: "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe", headless: true });
  try {
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    await context.addInitScript((id) => localStorage.setItem("saidtwice_course_id", String(id)), primary);
    const page = await context.newPage();
    await page.goto("http://127.0.0.1:5173/");
    await page.getByRole("heading", { name: "Other courses" }).waitFor();
    const item = page.locator(".today-plan-item").filter({ hasText: "Second course concept" });
    await item.waitFor();
    await page.screenshot({ path: path.join(output, "today_secondary_actual_1440.png"), fullPage: true });
    await item.getByRole("button", { name: "Start" }).click();
    await page.waitForURL(new RegExp(`/study\\?concept=${concept}$`));
    await page.waitForFunction(id => localStorage.getItem("saidtwice_course_id") === String(id), secondary);
    const selected = await page.evaluate(() => localStorage.getItem("saidtwice_course_id"));
    if (selected !== String(secondary)) throw new Error(`Wrong course after Start: ${selected}`);
    console.log("Other-course task appears below current plan and Start switches course/context");
  } finally {
    await browser.close();
  }
}

main().catch((error) => { console.error(error); process.exitCode = 1; });
