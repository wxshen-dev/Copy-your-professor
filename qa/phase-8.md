# Phase 8 — mock exam and final-gate progress

**Status: IN PROGRESS.** A deterministic, source-linked mock exam works with real PostgreSQL state. Model scoring, assessed mastery, error retest, five fully complete end-to-end journeys and ten-page final acceptance remain **NOT COMPLETE**. This cleanup does not include live Canvas access, model calls or classroom capture. This Phase is not marked complete.

## 2026-12-15 · 第一批界面清理

- 范围为 10 个主页面。选课直达 Materials。移除 Overview、重复顶栏、空面板、无效偏好和重复操作，默认隐藏开发样例。保留独立学习入口。AI 生成整课地图仅记录方向，未生成或导入知识点。
- 依赖核对见 ARCHITECTURE.md。App 和 PageHeading 负责路由和课程标识，features 下各页面决定何时显示辅助面板。删除 Overview 对应页面、样式、shared/api 契约、后端专用路由和查询。课程选择仍由 api/courses.py 调用 services/courses.py，计数及列表共用过滤条件。未调整数据表、既有设置记录或模型调用权限。
- PostgreSQL 后端测试通过 108 项，含测试课程过滤和 10/100 行同页各 2 条 SQL。只读 EXPLAIN (ANALYZE, BUFFERS) 在本机 4 行中返回 3 门真实课。计数和列表各扫描一次、各命中 1 个共享块，耗时分别为 0.014 ms 和 0.020 ms。列表内存排序 25 kB。小表顺序扫描合理，不外推大规模延迟。三门课程仍有 350 条当前资料、127 条 Canvas 作业事件，库内保留 5 份资料包。
- 前端 npm run build 通过。Playwright 驱动本机 Chrome，以减少动态效果模式检查 10 个页面的 1440×900、1024×768、390×844、1920×911 布局，共 40 张截图。检查旧书签、键盘选课、建课弹窗取消、This week、Submissions、概念和练习编辑器开关、添加考核后取消及课堂专注模式。修正手机标题强制换行和资料区高度后复测，无页面横向溢出或脚本错误。
- 真实课程知识图为空。另用浏览器合成数据核对 Map / Outline、来源内容和隐藏参考样例入口，修复手机搜索框过窄和 Fit 独占一行后复查。模拟 Canvas 连接、预览、添加、同步失败、唯一重试按钮及成功后跳转入口。未连接真实 Canvas、调用模型或录音。本轮不替代完整课堂或复杂知识图验收。
- 本机证据在 `data/qa/cleanup1/`，含截图和 `courses-plan.txt`。如需回退，先逐文件比较该目录 `before.zip` 与当前工作区，仅还原这一批差异并重新构建，无数据库回退步骤。更新三个页面检查脚本并验证语法。

## Earlier builds

The former Assignments and Overview screenshots and checks below record earlier builds. Current coursework acceptance covers Materials and the assignment ZIP. The current page smoke scripts cover ten routes.

## Implemented

- Alembic `0024` adds `mock_exam_run` with question/rubric snapshot, saved answers, counts, rule-source note and submission time. Existing tables/data are preserved.
- `api/mock_exam.py → services/mock_exam.py → MockExamRun`: a run can start only for an exam with a recorded rules source and at least one explicitly included concept. Each candidate question must have every rubric concept in scope and every source passage current, ready and in the course. Selection is deterministic from at most 100 published course questions, capped at 10 per run. No rubric is returned before submission. Answers can be saved/cleared; submission requires all questions answered, locks editing and reveals the stored rubric. Changing scope later does not rewrite a past run. No model score, self-check score or mastery update is inferred.
- Exam Prep now has a mock-exam section below its existing assessment/route layout. The section shows the rule source, saved runs, elapsed time without inventing a time limit, answer editor, explicit save, submit and source-linked criteria. It labels student-authored questions and unverified route provenance. The source link opens Materials at the actual passage, including a passage beyond the first page when its locator is known.

## Verification actually run

- Full backend suite **51 passed** on PostgreSQL; `alembic check` found no model/schema drift after `0025`; frontend `npm run build` passed. Mock-exam tests cover no-rule and no-scope gates, sourced selection, rubric withholding before submission and after reload, persisted answer, complete-answer submission, locked submitted run, scope revision with historical snapshot retained, and history **3 SQL at 10/100 runs** (list capped at 50).
- `qa/phase8_query_plan.py`: rolled-back `EXPLAIN (ANALYZE, BUFFERS)` on 100 mock runs showed a backward scan on `ix_mock_exam_assessment_created`, **50 rows, 15 shared buffer hits, 0.052 ms execution** in the tiny local test DB. This is not a production latency claim.
- Playwright `qa/check_phase8_mock_exam.cjs` against actual React + isolated PostgreSQL fixture server passed. It built a labeled QA course/exam, included source-linked concepts, started a run, confirmed rubric hidden, saved an answer, reloaded/resumed, submitted, viewed criteria and opened the linked original passage. Browser page errors: none. No document horizontal overflow at **1440×900, 1024×768, 390×844**. Screenshots are ignored by Git under `qa/frontend/phase-8/`.
- `qa/check_phase8_pages.cjs` additionally navigated all **12 routes × 3 viewports** on a new empty QA course, captured route screenshots and found no page errors or document horizontal overflow. This is a cross-page smoke test of empty states, not visual acceptance of populated prototype-equivalent states or keyboard interactions.
- `qa/check_phase8_populated.cjs` loads the explicitly unverified 53-concept reference fixture into isolated `cyp_test`, seeds a labeled exam/plan, route question, assignment/rubric/requirements and fixture-only classroom segment, then captures **12 routes × 3 viewports** plus Knowledge full map/Outline/E3, assignment source expansion and Live focus states. No page errors or document overflow were found. Keyboard checks exercise navigation, Knowledge Outline tab, assignment source checkbox/expansion and Live focus mode. Captures are under ignored `qa/frontend/phase-8/populated/`. This covers representative populated states but not every prototype interaction or exact sample content.
- Screenshot comparison found Overview wrongly displaying an empty course model and Courses showing “Add sources” despite actual materials. Overview now requests a bounded PostgreSQL projection (53 concepts, 79 relations, 7 routes, six groups, next assessment and inputs in the reference fixture) instead of loading the whole graph; its **5 SQL at 10/100 concepts** were checked in the backend test. Each group Explore control now opens and scrolls to its own Knowledge map lane, verified by keyboard navigation. Courses text was corrected. Assignment source options now show eight rows by default with an explicit expand control so a 50-result set does not stretch the right rail to the height of the whole course. The Overview mobile action was moved below the subtitle. These changes were rechecked at desktop and mobile sizes.
- Knowledge full-map comparison with `06b_knowledge_full_map.png` found the fourth lane cut off at 1440 px. Node width and lane spacing were adjusted to show the same four-lane density while retaining horizontal pan for the remaining lanes; the full-map and E3 screenshots were recaptured. Outline and focus mode states were also inspected.

| Page | Actual fixture state compared with `ui-reference/` | Remaining acceptance limit |
| --- | --- | --- |
| Today | `01_today`, `13a_today_1024`, `14a_today_390`: plan tasks, evidence and classroom summary | Real exam date/scope and mastery unverified |
| Courses | `02_courses`: selectable cards and create action | Large course list and real Canvas import not visually accepted |
| Overview | `03_overview`: counts, six groups, assessment and inputs restored | Fixture assessment is explicitly unverified |
| Materials | `04_materials`: two-column inventory and original passage inspector | Original lecture/PDF source mix not represented by fixture |
| Professor Lens | `05_professor`, `05b_professor_e3`: route hypotheses and evidence register | Real professor claims still need verification |
| Knowledge | `06_knowledge_route`, `06b_knowledge_full_map`, `06c_knowledge_outline`, `06e_knowledge_e3_filter`, `13b_knowledge_1024`, `14b_knowledge_390`: route, full map, outline, filter and inspector | Exact source verification and remaining graph edit states need separate final pass |
| Exam Prep | `07_exam_prep`: priorities, routes and study plan | Model-graded mock exam and verified rules unavailable |
| Study | `08_study`: concept, source, explanation and recall form | Assessed mastery unavailable |
| Practice | `09_practice_question`: sourced route question before rubric | Model step scoring unavailable; self-check was covered in Phase 6 browser test |
| Live | `10e_live_captions_only`, `10f_live_after_class`: fixture transcript and after-class state | Real classroom permission and live model response unavailable |
| Assignments | `11_assignments_empty`, `14c_assignments_390`: rubric note, requirements, source pack and manual editor | AI draft/citation review unavailable; version state covered in Phase 7 browser test |
| Settings | `12_settings`: provider availability and local preferences | Real Canvas account and provider inference unverified |
- Visual inspection of `mock_exam_before_{1440,1024,390}.png` and `mock_exam_submitted_1440.png` against `ui-reference/07_exam_prep.png` and `07b_exam_prep_full.png`: the assessment table, route list, right study-plan/settings rail and typography remain; the new mock-exam section sits beneath existing left-column content. There is no prototype mock-exam state to claim pixel equivalence for the new section. On mobile it stacks and keeps the answer/submit controls accessible. A passage link initially had no Materials deep-link handling; this was fixed and rechecked in the browser.

## Architecture review and remaining gates

- `codebase-design` review: mock-exam rules and snapshot visibility are concentrated behind the service interface; the API remains transport-only; the frontend coordinates typed calls through `shared/api/mock_exam.ts`. The persisted JSONB snapshot is a real historical contract, not a parallel course-truth store: it preserves what the student saw at submission. `simplify-codebase` focused audit found no safe deletion in the new run path. The Materials deep-link now reuses existing material/passage endpoints and only adds a detail request when the requested material is outside the first list page.
- Phase 8 still needs assessed step feedback and re-test recommendations from Phase 6, full keyboard/visual state coverage for every designed interaction, five fully complete journeys, real/provider failure cases and the outstanding Phase 4/7 gates. Representative fixture captures do not establish pixel-level equivalence to the original prototype. A recorded rules source and policy note are user assertions, not verified professor statements. The first 100 published questions are considered for composition; revisit pagination/selection on larger course banks. No paid model, real Canvas account or private audio was used in this phase.
