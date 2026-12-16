# FRONTEND_ACCEPTANCE.md — CourseLens

## Global feedback and Materials references · 2026-12-15

- The ten current pages exclude Overview and the Assignments workspace. Keep their screenshots as historical references. Both old bookmarks must redirect to Materials. Preserve the Assignments purpose group, Submissions, reference ZIP and the Live Classroom entry. Do not restore a separate assignment editor.

- Verify Assignment ZIP before inference and Download ZIP for saved references. Neither download runs Codex. Check direct files, same-course linked assignment instructions, external links, missing items, list numbering and the complete assignment beyond the model input limit. When available, include embedded grading instructions and all Canvas rubric criteria, ratings and points including zero. Preserve grading text provenance. Never invent a rubric. Unzip and verify the offline index and local file links. Confirm that instructor AI restrictions are visible before a new search.

- Reject tinted callouts, colored side stripes and boxed feedback banners anywhere in the application. Put short status text by the affected row or control. Keep genuine errors, permission requirements and recovery actions accessible. Check shared styles, dialogs and feature-specific states.
- Selecting a material must never open a file, launch an application, download anything or start inference. Check the explicit Open PDF, Open PPT and download actions. A failed presentation launch must give the student a download option.
- For available Canvas assignments, Find references uses the existing detail pane. Instructions returns to the assignment. Reading, posting, editing and submission stay with the student's existing tools. Never generate answers or submit work here.
- Opening saved references, reloading and downloading the ZIP must issue no inference requests. Show disabled search honestly. Require separate consent before each new search. Check course restrictions and unavailable sources. A missing original belongs at the end of the list as a plain row with no open button. Never present it as a saved file.
- With only Codex reference search enabled, an eligible assignment without saved results must offer Find with Codex. Keep the existing results visible on cancellation. Hide reference discovery for Exams & quizzes even when Canvas labels the item as an assignment.
- Distinguish attachments, AI suggestions, local text matches and links from the instructions. Show suggested PDF pages below the reason in plain text. They must have no link, keyboard action or button styling. Each Open PDF button in References must open the whole original without a page fragment. Preserve explicit evidence citation behavior elsewhere.
- Verify scrolling, keyboard access, focus, compact layout and long names at 1440×900, 1024×768, 390×844 and the reported viewport. Compare the ZIP against actual local files and verify links are listed without fetching them.

Use CourseLens with the subtitle AI Study Assistant in the sidebar. Check the shared book and magnifier icon in the sidebar and browser tab. Older prototype screenshots retain their original branding.

**Version:** 1.1 · Design package v0.5 / UI baseline v0.4 / rendered UI reference pack  
**Scope:** All frontend implementation, UI changes, and phase acceptance.  
**Status:** Active acceptance contract; its presence is not evidence that a page has passed.

This document is a mandatory completion contract, not a list of optional design suggestions. Read it together with `AGENTS.md` before planning or changing the frontend. Include its requirements in `IMPLEMENTATION_PLAN.md`. The owner has now approved phased implementation. The owner also supplied `ui-reference/` as the formal visual baseline because the browser tool blocks local `file://` pages; this direct instruction supersedes the earlier requirement to open the prototype in a browser before any frontend work. Actual React pages still require browser operation and screenshot comparison.

### Materials categories and source types

In By purpose verify that the nonempty broad groups partition the filtered inventory, including sources without saved categories. A pending suggestion must stay in its current group. Check the Review suggestions counter and both pages of Review against current versions. Never add a pending or uncategorized folder.

Check that Syllabus leads the directory even at zero and that an empty entry is disabled. Verify the official page, direct attachments, a similarly named announcement, a duplicated link, explicit overrides and isolation between courses. Check the first active group when the syllabus is empty.

Every item must have a purpose group even before a model run. Check the effective label in the inspector for a source without a manual choice. Show a branch only when at least two distinct saved subcategories have matches after filtering. Otherwise the parent opens its entire list. Search by a saved category name to locate its items, even if the branch has only one category. In an expanded branch every source must occur under exactly one link. Classify items that only have a primary group by their activity or source. Check that discussions, announcements, notes and files are identifiable and that there is no catch-all link. Verify the sum, each link's result set, pagination and the removal of stale selections when filters narrow the group. Review status alone must never determine membership. The whole-group shortcut on narrow screens is outside this sum.

Open a parent using click, Enter and Space. Only its own subcategories may appear immediately below it, before the next parent. Check aria-expanded, a single open branch, aligned counts and equal heights within each level. The directory scrolls without resizing the page, list, reader or header. Keep every material row outside the branch. Select a subcategory, sort, page and change groups. Parent counts must stay stable. Selecting another parent clears the previous detail. On narrow screens check the whole-group link, scroll restoration and keyboard focus on return without refetching the directory.

Check a mixed category under two groups and in category name search results. Test a broad choice alone, an automatic category, a renamed category, manual locking, approval and undo after reload. Check date readability and long names across all required widths. A citation must return to the prior library view.

Use Courses as the only course selector. Show the course identifier once above the page title on course pages. Selecting or creating a course opens its Materials with no stale source, search or citation. Test keyboard and touch across three courses.

Distinguish an inaccessible Canvas index from a failed individual read. Show an unavailable link marker next to the affected text or image in the preview. Verify repeated labels, non-ASCII text, pagination, preserved citations and normal links. Avoid global alerts or retry prompts for restricted optional lists and stale links. Test a real sync error mixed with stale links, then verify recovery clears the alert. Check direct page links with changed slugs, discussion prompts without replies and embedded images without new library rows. Confirm unavailable images are identified in context and loading a preview never contacts Canvas. Preserve existing citation block numbers.

Keep one quiet summary line for the result count and latest sync date only. No sync dropdown, raw HTTP diagnostics or processing totals. In Submissions show only the count and receipt check time. Test partial sync, an unlinked course, failed refresh and no previous check. A failed refresh must not advance the timestamp or offer Reset view.

Keep preview actions on one line when they fit. Verify the category tag, optional related discussion or quiz and Canvas link. Remove Saved page and the manual fullscreen control. Keep local file actions and keyboard return from citations. By purpose → Manage offers Edit subcategories, Get AI suggestions and History & undo. Show Review suggestions with a nonzero count only. Verify keyboard dismissal and focus return. Keep internal origin codes out of the editor.

Put This week first. Check local Monday at midnight, Sunday night and the next Monday. Show the date range and sort dated activities by due date. Keep undated module resources distinct from deadlines, suppress repeated attachment rows, and test the empty week link to All materials. Confirm equal tab widths and keyboard access at desktop and mobile widths.

Check previous week, next week and Today with the keyboard, including empty weeks and New Year. The date range must leave arrow positions stable. Show an action beside the deadline, separate from submission status. Verify a reading, in-class discussion, Canvas post, private text submission, appointment and a completed or excused activity. A text entry box alone does not establish a discussion post.

Offer By purpose, By module, Submissions and All materials when applicable. Remove By type and Paste text at every width. Old source and type links or saved selections open All materials. Preserve existing text previews, uploads and citation links. In the three material views offer Canvas type, File format, Submission status and Deadline. Show Include page graphics only for courses with confirmed decorative files. Check that resetting filters hides them again and that ordinary instructional images remain visible. Put Canvas type and File format first. In Submissions use the status directory and offer only Deadline and Submission method. Hide empty selectors and the button when no filters apply. Verify that opening Filters makes no catalog request. Keep search and deadline across all views. Clear incompatible filters when entering or leaving Submissions. Clearing filters alone preserves the search term.

Show the matching count once in the heading with the relevant total. Omit duplicate All materials headings, empty filter selectors, Reset filters with no selection and Review without pending items. Check submissions refreshes receipts in Submissions. Keep Sync Canvas in the other views. Check Unsubmitted with Next 7 days separately from Missing in Canvas. A past deadline alone must never set either status. Verify narrow tabs remain equal, readable and independently clickable.

Confirm a peer review announcement can have an assignment purpose while remaining an announcement, with no invented submission. Show all checked activities in Submissions, including No online submission. A grade without a receipt must stay separate from Submitted. Put the online roll-up under Across statuses and omit it when it duplicates the only status. Verify combination filters, clear, a course with no online work, and a course with no saved categories.

Verify that a readable weekly list with two local attachments has one list row and two working original links in its details. In By purpose keep files with a different primary purpose discoverable. In By module preserve direct Canvas positions. Test All materials, filename search, file format, citation navigation and counts before and after filtering. Do not guess from titles. Verify a locked parent, the same file in two modules, and matching external IDs in different courses. The Review suggestions counter and the paged review must agree. Verify approval, dismissal, undo, a manually locked purpose, and a readable assignment linked to a restricted discussion without opening restricted content.

Use `ui-reference/04_materials.png` for the original shell and the approved Materials updates for the directory, reader and actions. Check 1440×900, 1024×768 and 390×844. Use an empty catalog, short and long names, multiple courses and a restricted item. Verify source browsing without AI, separate category and type totals, module navigation, flat list, submissions, combined filters, zero matches, reset and Escape. Long labels must preserve row dimensions and access to the complete name.

Create a category from an item, move and lock it, rename the category and reload. Test the model-disabled view. With clearly identified synthetic responses, verify explicit consent, a before/after preview, batch selection, dismissal, undo, stale results and a failed run. Recheck the original, attachment actions and submission record after organizing. No suggestion can move a source without acceptance. Log real provider validation separately.

## 1. Design authority and product intent

**Materials activity checks.** Verify non-scored readings, graded in-class participation, a meeting with an unused upload control, a required zero-point submission, a confirmed submission, a grade without a receipt, a Canvas Missing flag and conditional instructions. No `Ungraded` or pending work badge on a `not_graded` reading. Check evidence against source wording via keyboard and Escape. Verify independent dates, access restrictions and local attachment actions at 1440, 1024 and 390 px. Check for clipped filter values, redundant group labels, orphaned controls and unnecessary line breaks. Compare totals through Canvas type and File format filters, module, list, direct reference after reload and Submissions. Count each unique source once while preserving module positions. Separate the all-online aggregate from mutually exclusive states.

Read the following files in the repository or extracted design package:

- `AGENTS.md` — product and engineering rules, including PostgreSQL performance and local single-user architecture.
- `Copy_Your_Professor_DESIGN_v0.5.md` (or its approved successor `DESIGN.md`) — visual system, screen contracts, and product behavior.
- `Copy_Your_Professor_Codex_Design_Prompt_v0.5.md` — feature requirements and scope.
- `Copy_Your_Professor_Prototype_v0.4.html` — interactive visual and interaction baseline.
- `ui-reference/README.md` and its PNG files — approved Chromium renders of the original HTML prototype and the formal visual acceptance baseline.
- `IST501A_Final_Concept_Map_v4.html` — original concept-map and learning-route reference.
- `IMPLEMENTATION_PLAN.md` — approved implementation sequence, when available.

The owner's current instructions and `AGENTS.md` govern scope and engineering; the approved design defines the visual and functional baseline. External skills are advisory. If references conflict or a design change is necessary, document the discrepancy and obtain approval for material changes. Do not silently remove or simplify features.

**Study what your professor values. Understand how your professor reasons. Answer according to what your course expects.** Every screen should help the student understand what matters in this particular course, why it matters, and what to do next. Preserve the difference between source facts, the instructor's documented course framing, AI interpretation, and the student's own work. This is an assessment-oriented academic workspace, not a generic chatbot or LMS.

## 2. Non-negotiable frontend quality rules

**Single-row acceptance gate.** At 1440×900, 1024×768 and 390×844 measure the actual panel, child widths, gaps and row centers. If related controls or facts fit at normal size but occupy multiple rows, reject the layout. Remove redundant hints and scope-wide repeats. Retest sparse, full, long-label and narrow states. When wrapping is necessary, keep individual dates, controls and badges intact. Reject clipping, smaller type, overlapping targets and horizontal page overflow. This applies to every page.

For Materials test unsubmitted, submitted and graded with a timestamp, graded without a timestamp, and no online submission. The detail line must omit repeated sync time, generic reading advice and duplicate submission labels. Full dates and time zones must remain available. Verify the course-level check time separately from file synchronization.

### 滚动导航与选择列表硬性门槛（所有页面）

- 凡用纵向列表、横向滚动标签、目录、文件行、概念大纲或候选项指示当前位置，必须先检查最长与最短名称。相同视口、同组同层级选项须等高，横向选项还须等宽。图标、文本起点、数量、状态和操作须对齐。禁止用标题自然换行决定尺寸或靠缩小字号补救。
- 名称最多一至两行，多余部分显示省略号。保留原始全名、检索和无障碍名称。鼠标、触屏和键盘均须有查看全名的路径，例如选中后的独立详情或可关闭的浮层。不得将悬停作为唯一途径。正文、证据和引用不受导航截断规则影响。
- 验收混排真实极值和合成边界数据，包含一字、超长中英文、无空格文件名、相同前缀、零与多位计数、禁用项、10/100 项。检查首尾、选中、加粗、焦点、翻页、返回与滚动。1440×900、1024×768、390×844 及问题截图尺寸下量测高度、宽度及图标位置。同组尺寸差超过 1 CSS px、相邻项跳动、控件被挤出、页面横向溢出或全名不可查均不通过。保存前后截图。
- 页面切换、选择、结果替换及弹层使用共享 motion tokens。检查正向、返回、快速连点、键盘与减少动态效果。禁止按行延迟出现、改变列表几何尺寸或在减少动态效果下强制播放。

### 大量数据与长内容的浏览规则（所有页面）

- 禁止用收起/展开、手风琴、树形展开、行内详情或“显示更多”向页面追加大量内容。凡是会随课程增长的内容，均按大量数据设计，不能以当前样例很短为由例外。仅允许 Materials 的 By purpose 在固定高度目录内展开一层分类导航，资料记录和正文仍须分区展示。
- 采用搜索、过滤、分页和高度受限的独立滚动区。分类与明细在原区域切换，正文进入独立阅读区或详情页。窄屏可用独立视图或对话框。禁止通过截断、隐藏剩余项目或禁用功能来保持高度。
- 用 10 项、100 项、长标题和长正文检查桌面、平板和手机。记录进入分组、选择长内容、翻到末页以及返回前后的页面高度与工具栏位置。数据切换不得撑高页面、挤走操作区或导致意外跳动。返回后检查原筛选、排序、页码、滚动位置和键盘焦点。仅承载固定少量操作的控件不属于数据浏览。

- Treat frontend quality as equal to backend correctness. Compiling, displaying a page, or successfully calling an API does not establish completion.
- Before implementing a screen, view every corresponding `ui-reference/` PNG and inspect the supplied HTML prototype's controls/state transitions. If an allowed browser can open the prototype, operate it as well. The current browser security policy blocks local `file://` and forbids alternate-route workarounds; do not claim direct prototype interaction happened.
- Preserve its information hierarchy, density, meaningful layout, controls, and interaction patterns. Match the approved visual system rather than substituting a generic admin dashboard. The HTML is a design baseline, not production code to paste into React.
- No silent feature removal, flattened workflows, replaced knowledge maps, generic chat interfaces, dead buttons, fake success toasts, or decorative cards that displace essential information.
- Every visible enabled action in the implemented scope must work. Clearly label deferred features and genuine demo/test data; do not present them as completed. Preserve the designed workflow as future scope rather than silently deleting it.
- Use real FastAPI contracts and PostgreSQL-backed state where the approved phase requires persistence. Test fixtures and mocked providers are acceptable for isolated tests, not as a substitute for the claimed end-to-end functionality. Do not hardcode IST501A/IST603 or illustrative mastery scores into production behavior.
- Maintain a coherent experience across all pages. Do not redesign unrelated pages or introduce multiple UI systems. Reuse the app shell, layout, design tokens, and sensible shared components.
- Keep the project local, single-user, desktop-first, and straightforward. Do not introduce enterprise architecture, a large design-system platform, or defensive code unrelated to actual requirements.

## 3. Visual and interaction baseline

Implement shared CSS tokens before building feature pages. Follow the approved design and prototype; minor implementation differences are acceptable when usability improves and the design intent is preserved.

| Token / pattern | Baseline |
|---|---|
| App background | `#F6F5F1` |
| Reading / writing surface | `#FFFEFA` |
| Sidebar | `#EFEFEA` |
| Primary text / secondary text | `#242A28` / `#69736D` |
| Borders | `#E1E3DC` |
| Primary / selected background | `#285C49` / `#EAF1EB` |
| Exam-related evidence / inferred reference | `#986021` / `#476A78` |
| Error | `#9A4B41` |
| Typography | Inter or system sans; legible CJK fallback; restrained serif for editorial/reading use only |
| Text hierarchy | Body 14–15px; reading 15–16px; main headings 28–32px; section headings 15–17px; metadata 12–13px |
| Classroom typography | Question and short English answer 20–26px; transcript 15–16px |
| Layout | Approx. 225px sidebar, no duplicate top bar, 24–32px content padding; 4/8px spacing base |
| Controls / surfaces | Approx. 6px / 8px corner radius; restrained borders; visible focus |

The workspace should feel calm, dense, legible, and evidence-led. Avoid gradients, glow, glass effects, generic purple AI styling, inflated KPI cards, excess pills, tiny text, meaningless charts, and marketing-style sections. Use color together with text to communicate states. Do not rely on hover-only controls for essential actions.

Verify the following for every changed page:

- **Hierarchy:** the current course, objective, primary action, and necessary evidence are easy to identify. Headings, labels, and supporting text have consistent weights and spacing.
- **Layout:** panels align, text does not collide or clip, content wraps naturally, and scroll regions remain usable. Long English terms, Chinese text, long source titles, and large datasets do not break the layout.
- **States:** implement realistic populated, empty, loading/processing, unavailable, error, and selected/disabled states when relevant. Use clear next steps and honest status labels; retain user work on recoverable failures.
- **Interaction:** visible controls perform the advertised action. Keyboard Tab order is sensible, focus is visible, dialogs can be dismissed appropriately, buttons and fields have meaningful labels, and important status is not conveyed only by color. Respect reduced motion.
- **Responsive behavior:** inspect 1440×900 (primary desktop), 1024×768 (compact desktop), and 390×844 (legible mobile fallback). No page-level horizontal overflow. Large graphs/tables may have their own scroll/zoom region. Inspect the live classroom at 1024px to keep the question and short answer readable; mobile need not reproduce every desktop split view.
- **Continuity:** switching tabs, refreshing, changing courses, or returning from a source inspector preserves the correct course context and expected persistent state. No accidental cross-course data or stale responses.

Do not add gratuitous pixel-perfect snapshot infrastructure. The visual baseline is judged by meaningful fidelity, usability, and actual browser evidence, not an arbitrary image-similarity score.

## 4. Required implementation and verification loop

For each page or materially changed workflow, follow this order. A shared-shell change must also be checked on representative affected screens.

### Step A — Inspect and plan

1. Read `ui-reference/README.md`, view all relevant approved PNGs individually, and inspect the original HTML source for controls and state transitions. If the browser environment permits opening the prototype, operate it; do not use an alternate route after a browser policy denial.
2. Use the supplied reference state(s) at matching viewport sizes, especially 1440×900. Capture additional reference states only if permitted and needed; reuse existing captures if the baseline is unchanged.
3. Identify the screen's main user job, layout, components, key states, source/assessment information, and interactions. Translate them into explicit implementation tasks and acceptance checks. Record any design ambiguity or deferred scope.
4. Before writing business UI, establish or reuse the shared app shell, tokens, and basic components. Avoid premature component abstractions.

### Step B — Implement

1. Build the complete approved page structure in React + TypeScript, using existing components where appropriate.
2. Integrate the approved FastAPI endpoints, typed payloads, and PostgreSQL-backed data. Implement loading, missing data, and realistic failure behavior; do not cover missing functionality with placeholders.
3. Implement the actual user flow, not just an attractive static first screen. Preserve unsaved learner work where the workflow requires it, and make saves and generated artifacts explicit.

### Step C — Render, compare, and polish (mandatory)

1. Start the real frontend and required local backend. Run the actual page in a browser using realistic fixtures or authorized local course data. Do not substitute an HTML approximation for the implemented React page.
2. Capture the implemented screen in the same viewport and equivalent data/state as the reference. Inspect both images visually. Compare layout, hierarchy, typography, density, spacing, colors, control states, and information completeness.
3. Inspect intermediate/interactive states, not just the default page. Check narrow layouts, scrolling, long content, keyboard controls, and the main user task.
4. Record discrepancies. Fix all material issues in the current scope, then capture the corrected state and retest. A screenshot existing on disk is not proof of a review; inspect it and report the actual findings.
5. Where useful, apply a focused design review using approved reference skills: UI/UX Pro Max for tokens/UX, Impeccable for audit/layout/typesetting/polish, Taste Skill or Anthropic frontend-design for generic-AI styling, and Vercel web-design-guidelines for interaction/accessibility. Read the relevant instructions and license first. Do not execute unreviewed installers or hooks. If skills are unavailable, perform and document the equivalent manual review; never invent a skill score or claim a skill was run when it was not.

### Step D — Verify behavior and performance

- Run frontend typecheck and production build, plus focused tests for changed behavior. Actually interact with buttons, inputs, filters, navigation, and the primary end-to-end flow in the browser. Check relevant console errors and failed/unexpected network requests.
- Test a realistic empty/failure state and, where persistent data changes, reload or restart to verify the data is retained. Test cancellation or provider interruption when applicable to the screen.
- Use real PostgreSQL integration tests for DB-backed changes per `AGENTS.md`. Check actual SQL counts and plans where required, not just whether the page looks fast.
- Do not mark a screen accepted while its required checks are unrun, blocked, or failing. Record the blocker and exact missing verification rather than claiming success.

## 5. Formal screenshot-to-page acceptance map

**Materials / Knowledge layout update.** Keep the prototype's course context, typography, actions, filters and traceability. On wide screens use the available width for a shared toolbar, directory, file list and reading pane. Skip the redundant list for a directory with a single selected resource. On smaller screens navigate in place and open the reader separately on phones. Verify a long syllabus, a two-item module, a name that merely mentions a PDF, citation return, keyboard navigation and an inaccessible item. No inline expansion, processing dashboard, isolated passage cards or concept form in Materials. Create concepts in Knowledge, select evidence there, and follow a citation to the highlighted text in Materials after reload.

**Canvas reading links.** Test one plain citation beside two PDF links labeled only with authors and years. After explicit sync, keep the citation as text and show each saved file once at its link with a keyboard-accessible **Open local PDF** action. Verify that it serves the local original after reload with no Canvas requests. Show attachments outside indexed text on the first page only. Preserve evidence positions. Check narrow screens, a missing local file, a locked link and a non-PDF. Never present an unavailable original as saved.

The following PNGs are Chromium renders of the original HTML prototype, **not** screenshots of the React app or proof of working Canvas, ASR, models, APIs, or PostgreSQL. All 38 PNGs, including the [contact sheet](ui-reference/00_overview_contact_sheet.png), were reviewed individually alongside `ui-reference/README.md` and the prototype source. Compare equivalent content and interaction state, not illustrative course facts. Preserve the visible hierarchy, type scale, color, spacing, panel proportions, information density, scroll behavior, and control placement. Do not simplify the concept map into a list or collapse designed interactions. Full-page captures establish below-the-fold content; `11g_assignments_versions_full.png` contains capture stitching artifacts, which are not UI elements to reproduce.

| Page | Required reference captures | State-specific visual and functional acceptance |
|---|---|---|
| **Today** | [`01_today.png`](ui-reference/01_today.png), [`13a_today_1024.png`](ui-reference/13a_today_1024.png), [`14a_today_390.png`](ui-reference/14a_today_390.png) | Show real plans, tasks and supporting evidence when present. With no plan, link to this week’s materials without implying that coursework is complete. |
| **Courses** | [`02_courses.png`](ui-reference/02_courses.png) | Use the three-column desktop grid, short labels, selected state and one manual creation action. No test courses or placeholder panels. |
| **Materials** | [`04_materials.png`](ui-reference/04_materials.png) | Compact status summary and sync details, searchable directory or paged list on the left, selected source inspector on the right. Type and module directories replace their contents in place. Keep unfiled items, repeated module links, original/parsed locators and access/processing failures visible. |
| **Professor Lens** | [`05_professor.png`](ui-reference/05_professor.png), [`05b_professor_e3.png`](ui-reference/05b_professor_e3.png), [`10g_professor_after_class_inbox.png`](ui-reference/10g_professor_after_class_inbox.png) | Three evidence categories above reasoning/expectations/register and selected-signal inspector. E3 filtered long-page state and after-class candidate inbox; labels distinguish quoted evidence, reference analysis and inference. |
| **Knowledge** | [`06_knowledge_route.png`](ui-reference/06_knowledge_route.png), [`06b_knowledge_full_map.png`](ui-reference/06b_knowledge_full_map.png), [`06c_knowledge_outline.png`](ui-reference/06c_knowledge_outline.png), [`06d_knowledge_original_reference.png`](ui-reference/06d_knowledge_original_reference.png), [`06e_knowledge_e3_filter.png`](ui-reference/06e_knowledge_e3_filter.png), [`13b_knowledge_1024.png`](ui-reference/13b_knowledge_1024.png), [`14b_knowledge_390.png`](ui-reference/14b_knowledge_390.png) | Route focus, six logical map columns with directed edges, outline, original reference and E3 dimming are separate required states. Inspector stays linked to the selected stable node; at 1024 it stacks, on mobile graph scroll stays inside its region. Inspect actual usable zoom. |
| **Live Classroom** | [`10_live_idle.png`](ui-reference/10_live_idle.png), [`10b_live_question_answer.png`](ui-reference/10b_live_question_answer.png), [`10c_live_reasoning.png`](ui-reference/10c_live_reasoning.png), [`10d_live_focus_mode.png`](ui-reference/10d_live_focus_mode.png), [`10e_live_captions_only.png`](ui-reference/10e_live_captions_only.png), [`10f_live_after_class.png`](ui-reference/10f_live_after_class.png), [`13c_live_1024.png`](ui-reference/13c_live_1024.png) | Idle, running question/short English answer, expanded reasoning, focus, captions-only and ended states. Pause/end stay visible; transcript survives provider failure; captions-only hides answer generation. At 1024 the stack keeps transcript and answer readable. |
| **Exam Prep** | [`07_exam_prep.png`](ui-reference/07_exam_prep.png), [`07b_exam_prep_full.png`](ui-reference/07b_exam_prep_full.png) | Assessment/filter/table and reasoning routes left; bounded budget plan and exam settings right. Scope, evidence, importance and mastery remain independent; long view includes all routes. |
| **Study** | [`08_study.png`](ui-reference/08_study.png) | Concept-first bilingual reading and What/Why/Example/English collapsibles left; evidence/connected concepts/mastery right. Source text and inference visibly separated. |
| **Practice** | [`09_practice_question.png`](ui-reference/09_practice_question.png), [`09b_practice_rubric.png`](ui-reference/09b_practice_rubric.png) | Before answer: large question/input with no rubric. After submitted answer: step rubric and feedback below, history right; self-check never masquerades as assessed mastery. |
| **Settings** | [`12_settings.png`](ui-reference/12_settings.png) | Canvas connection and import, local CLI availability and data policy. Omit unused preference controls. |

For each page, store the actual browser capture at the **matching viewport and equivalent state** alongside the reference filename in the QA record. Note concrete differences and corrections, then capture the corrected state. If browser security prevents inspection of the actual React page, set visual acceptance to `BLOCKED`, do not bypass the restriction or report `PASS`. A screenshot's existence without visual inspection is insufficient.

## 6. Screen-by-screen acceptance matrix

The following are the minimum page-specific completion criteria in addition to Sections 2–4. The implementation plan may deliver them in stages; assess the approved phase scope, list deferred criteria explicitly, and never call a partial page fully accepted.

| Page | Required visual/interaction and functional checks |
|---|---|
| **Today** | Check that plan items open their actual course and concept. Completing a task does not itself change mastery. Hide absent evidence, empty sessions and developer fixtures. |
| **Courses** | Select or create a course and land on its Materials. Check the no-course state, pagination, course isolation and keyboard activation. Import from Canvas through Settings. |
| **Materials** | Preserve Canvas module/week structure, search/filter, manual upload and processing states. Preview and authorize read-only sync and show access failures accurately. Locate cited text in context for text sources. For saved PDFs show file metadata and one primary Open local PDF action in a new tab. No inline text, text pagination, focus mode or file prefetch on selection. Verify a PDF citation targets its matching original with the physical page number. Repeat sync preserves repeated module references without duplicating materials. |
| **Professor Lens** | Show teaching priorities, reasoning patterns, answer expectations, and evidence register; distinguish direct rubric, instructor statement, source excerpt, interpretation, and conflict. Source anchors open the correct evidence. Candidates from class can be reviewed/edited/accepted/rejected individually. Do not build a professor biography, infer private beliefs, or present AI-generated statements as instructor quotes. |
| **Knowledge** | Preserve a logical multi-column concept map, readable labeled/directed edges, a route focus view, full map, outline, and search/filters. Test pan/zoom, node selection, neighbor navigation, route step transitions, and shared concept state. Keep the supplied reference fixture's 53 nodes, 79 relations, six logical groups and seven routes intact; independently generated courses use their own graph structure. Node details include core, What/Why/Example/English, traps, evidence and mastery. Inspect the graph at actual usable zoom, not just fit-to-screen. |
| **Live Classroom** | Dedicated split transcript/question assistant, readable bilingual question and short English response, current mode/provider, recording/permission status, elapsed time, pause/end, pin or explain-last-question action, and Focus Mode with clear exit. Test start/pause/resume/end, partial vs finalized transcript, stable question, provider/STT failure without transcript loss, and after-class evidence candidates. With permitted or synthetic multi-voice audio, verify distinct anonymous Speaker 1/2/3 labels survive reload; in a 1→2→3→1 sequence, the returning first voice keeps Speaker 1 when evidence is strong. A borderline return must show uncertainty rather than invent Speaker 4. Mark numbers as automatic estimates, never infer professor/student roles, and show uncertainty for short or mixed speech instead of inventing a label. Captions-only prevents answer generation; respect actual recording and AI-use restrictions. Clearly distinguish simulation from live input. Default local ASR transcribes original speech; Codex/Claude official CLI handles text reasoning only after explicit authorization, and may use cloud quota. Add a local translation model only when real-time translation is enabled. Do not present desktop dictation as an embeddable API. |
| **Exam Prep** | Assessment selector, scope/format/date/allowed aids and uncertainty, independent exam evidence/importance/mastery columns, filters, reasoning routes and adjustable study-time budget. Test scope exclusion, unknown mastery, overrides and plan recalculation within budget. Source evidence remains inspectable; no unsupported probability of an exam question or grade forecast. Mock exam entry must show the recorded rule source, only include explicitly in-scope source-linked questions, preserve answer progress across reload, hide criteria before submission, lock submitted answers, reveal the historical source-linked rubric afterward, and open the exact cited passage. Without model authorization, label feedback as student self-review and leave assessed mastery unknown. |
| **Study** | Concept-first reading workspace with course framing, original source, bilingual explanation, examples and concise English phrasing. Navigate related concepts and sources; open a practice task without losing course context. Distinguish textbook framing from instructor evidence. Do not replace with a generic chat box. |
| **Practice** | Recall, comparison, case and multi-node route exercises in approved scope. Student submits an answer before seeing the rubric/reference answer. Show step-level feedback, missing reasoning, misconception and next review; distinguish instructor vs generated rubric, self-check vs assessed mastery. Test attempt persistence and feedback changing recommendations. Mock exam follows confirmed or user-configured rules. |
| **Settings** | Verify read-only connection, preview, add locally, sync, failure with one retry and success with a Materials link. Never display tokens. CLI detection must not run inference or transmit data. |

### Shared learning semantics (must be consistent across screens)

- Exam scope: in / out / unknown; evidence source and effective date.
- Evidence: E3 exam-related remark, E2 lecture emphasis/question/correction, E1 reading-based relevance. E3 is not a guarantee of an actual exam question. Preserve verification/uncertainty separately.
- Importance: high / medium / low / unknown with a rationale; independent of mastery.
- Mastery: L0 not assessed, L1 recognition, L2 understanding, L3 application, L4 demonstrated transfer. Self-assessment and route-step readiness are separate. Never equate a completed reading or AI-generated assignment with mastery.
- Source locations: actual page/slide/timestamp/Canvas item where available. Imported map claims are not independently verified original sources. Never create fake source locators or present illustrative data as real evidence.

## 7. End-to-end acceptance journeys

At the end of the relevant implementation phases, run the following five journeys in a real browser. Do not require live credentials or recording when unavailable; use clearly labeled fixtures/provider stubs to test the interface, and separately report live integration as unverified. Use permitted or synthetic audio in tests.

1. **Professor-aligned revision:** Select IST501A fixture → professor signal → source evidence → concept → study → route practice → submitted answer → feedback/next task in Today. Verify the same concept ID and source survive navigation, and mastery changes only through the appropriate assessment mechanism.
2. **Live class:** Start a permitted session → transcript → detected question → permitted suggested response → captions-only (no new answers) → pause/resume → end → review and accept a candidate into Lens. Verify timestamp/source attribution and no generated answer is mistaken for professor speech. Simulate provider interruption and recover without losing transcript.
3. **Canvas:** Configure/test connection → select course → sync → inspect source → unavailable video/link fallback → process material → update knowledge. Verify repeat sync is idempotent and the original source remains available; do not bypass access controls.
4. **Coursework** — Open a Canvas assignment in Materials, check instructions and submission status, inspect saved references, download the ZIP and verify instructions, available rubric and local originals. Reopen the assignment after switching courses. Verify that no model runs without consent and that no work is submitted.
5. **Exam prioritization:** Select assessment → review scope/evidence → change study budget → adjust plan → complete practice → review revised recommendation. Verify explicit exclusion wins over emphasis, unknown mastery gets diagnosis, task times fit budget, and evidence links remain correct.

## 8. Frontend data-loading and responsiveness rules

The frontend must not introduce N+1 behavior through the network even when SQL itself is efficient. Apply the PostgreSQL rules in `AGENTS.md`.

- Prefer a small number of page-level, bounded queries. Do not fetch one endpoint per card, node, edge, evidence count, or assignment row. Fetch graph nodes/edges/needed summaries in batches and fetch selected details on demand when appropriate.
- Do not load full PDF text, all transcripts, embeddings, or assignment drafts for list/overview screens. Request only the fields needed and use bounded pagination for growing lists. A whole-course graph request is acceptable for a documented bounded graph use case.
- Avoid refetch storms on every render/keystroke, duplicated requests from components, and full-course reloads after small edits. Debounce search when useful; keep refresh/sync explicit and prevent stale responses after course changes. Use existing simple state/fetch patterns rather than adding an elaborate caching system.
- Keep the live transcript and controls responsive while STT, CLI, or LLM work is running. Do not reset the current question on every interim word. Stream updates or show honest processing state; do not fabricate progress percentages.
- For changed data-heavy routes, inspect browser Network and actual SQL statement counts with representative data, including the 10 vs 100 row N+1 regression required by `AGENTS.md` where applicable. Check response payload size and query shape; report measured timings only when actually collected. Investigate repeatable slow reads instead of hiding them behind spinners or speculative caching.

## 9. Evidence to retain and report

Use a simple local QA directory such as `qa/frontend/` (gitignore generated screenshots and private test data unless the owner explicitly asks to retain them in Git). Organize by phase/page; reuse the same baseline screenshots across iterations. Use filenames such as `knowledge_reference_1440.png`, `knowledge_actual_1440.png`, `knowledge_route_actual_1024.png`. Save screenshots for changed pages, material interactive states and relevant responsive views. Use sanitized fixtures; no private transcripts, tokens, or restricted course material in shared artifacts.

For each phase, update a short `qa/frontend/phase-N.md` or equivalent existing implementation-plan section. Keep the report practical, not a bureaucratic approval system. Use this template:

```markdown
## Page / workflow: [name]
- Scope and reference: [approved prototype state + design section]
- Status: PASS / FAIL / BLOCKED / DEFERRED
- Implemented behavior: [what actually works]
- Browser + viewport: [actual browser, sizes checked]
- Reference / final screenshots: [local relative paths]
- Visual discrepancies found and fixed: [specific observations; remaining differences]
- Interactions tested: [steps and observed outcomes]
- Empty / error / persistence checks: [actual outcomes or not applicable with reason]
- Console / network: [observed errors, request counts or problems]
- DB performance (when applicable): [actual query counts, test/plan results, remaining bottlenecks]
- Design skill review: [used or not used; specific findings]
- Automated checks: [commands actually run and results]
- Limitations / untested integrations / approved deviations: [explicit]
```

A PASS must have actual evidence. FAIL/BLOCKED means not accepted. DEFERRED means explicitly outside the approved current phase, not finished. Do not create screenshots of mocked interfaces to claim actual integration is working. Do not claim formal accessibility compliance, external design scores, or test coverage that was not established.

## 10. Definition of done — frontend gate

Before marking a page or phase complete, verify that every applicable item below is satisfied and that the actual results are recorded:

- [ ] Approved reference PNGs were viewed individually, and the HTML source's intended interactions understood; direct prototype browser interaction is reported only if it actually occurred.
- [ ] Visual hierarchy, layout, tokens, density, and key interactions match the approved design; material deviations are approved.
- [ ] Required features are implemented end-to-end within phase scope; no hidden stubs or fake success.
- [ ] Real browser screenshots were captured, inspected against the reference, and material discrepancies corrected and rechecked.
- [ ] Actual user interactions, responsive layouts, keyboard/focus, and relevant state transitions were tested.
- [ ] Typecheck and build passed; relevant runtime/console/network issues resolved.
- [ ] Course isolation, source attribution, and persistence checked where applicable.
- [ ] Page data loading and PostgreSQL query performance meet `AGENTS.md` requirements; actual test evidence is available where required.
- [ ] Known blockers, deferred work, and unverified external integrations explicitly documented.

**A frontend is not complete because it renders. It is complete when the approved user experience works, looks right in a real browser, and has verifiable acceptance evidence.**

Keep this verification loop proportional to a local single-user prototype. No enterprise QA platform, unnecessary exhaustive screenshot matrix, custom image-diff framework, or unrelated refactoring is required.
