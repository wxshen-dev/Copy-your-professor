/* Browser workflow on the isolated reference fixture. Mutates only cyp_test. */
const { chromium } = require("../frontend/node_modules/playwright-core");
const { mkdir } = require("node:fs/promises");
const path = require("node:path");

const courseId = Number(process.env.CYP_QA_COURSE_ID);
if (!Number.isInteger(courseId) || courseId < 1) throw new Error("Set CYP_QA_COURSE_ID");

async function main() {
  const output = path.join(__dirname, "frontend", "phase-5");
  await mkdir(output, { recursive: true });
  const browser = await chromium.launch({
    executablePath: "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
    headless: true,
  });
  try {
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    await context.addInitScript((id) => localStorage.setItem("cyp_course_id", String(id)), courseId);
    const page = await context.newPage();
    await page.goto("http://127.0.0.1:5173/exam");
    await page.getByRole("button", { name: "Regenerate", exact: true }).waitFor();
    await page.getByRole("textbox", { name: "Search exam topics" }).focus();
    await page.keyboard.press("Tab");
    const focused = await page.evaluate(() => document.activeElement?.textContent?.trim());
    if (focused !== "Exam signals") throw new Error(`Unexpected keyboard focus: ${focused}`);
    await page.getByRole("button", { name: "All", exact: true }).click();
    await page.getByRole("button", { name: "Case study (Tsang 2014)", exact: true }).click();
    const editor = page.getByRole("region", { name: "Exam decision for Case study (Tsang 2014)" });
    await editor.getByLabel("Exam scope").selectOption("out");
    await editor.getByLabel("Importance").selectOption("low");
    await editor.getByLabel("Reason for this decision").fill("Fixture decision: scope excluded after checking course rules");
    await editor.getByRole("button", { name: "Save scope and importance" }).click();
    await editor.getByText(/Decision history \(\d+\)/).waitFor();
    await page.getByRole("button", { name: "Regenerate", exact: true }).click();
    const plan = page.locator(".exam-plan-items");
    if (await plan.getByText("Case study (Tsang 2014)").count()) throw new Error("Excluded topic remains in plan");
    await page.getByRole("spinbutton", { name: "Available minutes" }).fill("120");
    await page.getByRole("button", { name: "Regenerate", exact: true }).click();
    await page.getByText("Scheduled 30 of 120 minutes", { exact: false }).waitFor();
    await plan.locator("li").first().getByRole("button", { name: "Complete" }).click();
    await page.reload();
    await plan.getByRole("button", { name: "Undo complete" }).waitFor();
    await plan.locator("li").nth(1).getByRole("button", { name: "Skip" }).click();
    await page.reload();
    await plan.getByRole("button", { name: "Undo skip" }).waitFor();
    await page.screenshot({ path: path.join(output, "exam_workflow_actual_1440.png") });
    console.log("Keyboard, scope exclusion, history, budget, completion, skip and reload persistence passed");
  } finally {
    await browser.close();
  }
}

main().catch((error) => { console.error(error); process.exitCode = 1; });
