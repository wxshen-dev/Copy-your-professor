# FRONTEND_ACCEPTANCE.md — Copy Your Professor

**Version:** 1.1 · Design package v0.5 / UI baseline v0.4 / rendered UI reference pack  
**Scope:** All frontend implementation, UI changes, and phase acceptance.  
**Status:** Active acceptance contract; its presence is not evidence that a page has passed.

This document is a mandatory completion contract, not a list of optional design suggestions. Read it together with `AGENTS.md` before planning or changing the frontend. Include its requirements in `IMPLEMENTATION_PLAN.md`. The owner has now approved phased implementation. The owner also supplied `ui-reference/` as the formal visual baseline because the browser tool blocks local `file://` pages; this direct instruction supersedes the earlier requirement to open the prototype in a browser before any frontend work. Actual React pages still require browser operation and screenshot comparison.

## 1. Design authority and product intent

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
| Layout | Approx. 225px sidebar, 59px topbar, 24–32px content padding; 4/8px spacing base |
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

The following PNGs are Chromium renders of the original HTML prototype, **not** screenshots of the React app or proof of working Canvas, ASR, models, APIs, or PostgreSQL. All 38 PNGs, including the [contact sheet](ui-reference/00_overview_contact_sheet.png), were reviewed individually alongside `ui-reference/README.md` and the prototype source. Compare equivalent content and interaction state, not illustrative course facts. Preserve the visible hierarchy, type scale, color, spacing, panel proportions, information density, scroll behavior, and control placement. Do not simplify the concept map into a list or collapse designed interactions. Full-page captures establish below-the-fold content; `11g_assignments_versions_full.png` contains capture stitching artifacts, which are not UI elements to reproduce.

| Page | Required reference captures | State-specific visual and functional acceptance |
|---|---|---|
| **Today** | [`01_today.png`](ui-reference/01_today.png), [`13a_today_1024.png`](ui-reference/13a_today_1024.png), [`14a_today_390.png`](ui-reference/14a_today_390.png) | Objective/date block above ranked tasks; task reasons and minutes left, professor evidence/classroom right. Compact layout stacks cleanly; mobile nav wraps and exam date moves below headline. Start/actions use real phase data. |
| **Courses** | [`02_courses.png`](ui-reference/02_courses.png) | Three-column course selection and organization panel at desktop; real manual creation/Canvas entry, selected course context, empty/import states. No hardcoded sample statistics. |
| **Overview** | [`03_overview.png`](ui-reference/03_overview.png) | Status strip, course-model list left and next assessment/inputs right. Counts only for actual imported course data; unverified reference labeled. |
| **Materials** | [`04_materials.png`](ui-reference/04_materials.png) | Status summary, searchable/filterable table left, selected source inspector and sync steps right. Retain module metadata, original/parsed locators, access/processing failures. |
| **Professor Lens** | [`05_professor.png`](ui-reference/05_professor.png), [`05b_professor_e3.png`](ui-reference/05b_professor_e3.png), [`10g_professor_after_class_inbox.png`](ui-reference/10g_professor_after_class_inbox.png) | Three evidence categories above reasoning/expectations/register and selected-signal inspector. E3 filtered long-page state and after-class candidate inbox; labels distinguish quoted evidence, reference analysis and inference. |
| **Knowledge** | [`06_knowledge_route.png`](ui-reference/06_knowledge_route.png), [`06b_knowledge_full_map.png`](ui-reference/06b_knowledge_full_map.png), [`06c_knowledge_outline.png`](ui-reference/06c_knowledge_outline.png), [`06d_knowledge_original_reference.png`](ui-reference/06d_knowledge_original_reference.png), [`06e_knowledge_e3_filter.png`](ui-reference/06e_knowledge_e3_filter.png), [`13b_knowledge_1024.png`](ui-reference/13b_knowledge_1024.png), [`14b_knowledge_390.png`](ui-reference/14b_knowledge_390.png) | Route focus, six logical map columns with directed edges, outline, original reference and E3 dimming are separate required states. Inspector stays linked to the selected stable node; at 1024 it stacks, on mobile graph scroll stays inside its region. Inspect actual usable zoom. |
| **Live Classroom** | [`10_live_idle.png`](ui-reference/10_live_idle.png), [`10b_live_question_answer.png`](ui-reference/10b_live_question_answer.png), [`10c_live_reasoning.png`](ui-reference/10c_live_reasoning.png), [`10d_live_focus_mode.png`](ui-reference/10d_live_focus_mode.png), [`10e_live_captions_only.png`](ui-reference/10e_live_captions_only.png), [`10f_live_after_class.png`](ui-reference/10f_live_after_class.png), [`13c_live_1024.png`](ui-reference/13c_live_1024.png) | Idle, running question/short English answer, expanded reasoning, focus, captions-only and ended states. Pause/end stay visible; transcript survives provider failure; captions-only hides answer generation. At 1024 the stack keeps transcript and answer readable. |
| **Assignments** | [`11_assignments_empty.png`](ui-reference/11_assignments_empty.png), [`11b_assignments_draft.png`](ui-reference/11b_assignments_draft.png), [`11e_assignments_draft_full.png`](ui-reference/11e_assignments_draft_full.png), [`11f_assignments_editor_detail.png`](ui-reference/11f_assignments_editor_detail.png), [`11c_assignments_requirement_check.png`](ui-reference/11c_assignments_requirement_check.png), [`11d_assignments_versions.png`](ui-reference/11d_assignments_versions.png), [`11g_assignments_versions_full.png`](ui-reference/11g_assignments_versions_full.png), [`14c_assignments_390.png`](ui-reference/14c_assignments_390.png) | Assignment selector above prompt/requirements/editor left and source pack right. Check full draft, editor actions, requirement check and version restore below the fold. Mobile stacks without losing AI policy or sources. Drafting requires real permission/source gating. |
| **Exam Prep** | [`07_exam_prep.png`](ui-reference/07_exam_prep.png), [`07b_exam_prep_full.png`](ui-reference/07b_exam_prep_full.png) | Assessment/filter/table and reasoning routes left; bounded budget plan and exam settings right. Scope, evidence, importance and mastery remain independent; long view includes all routes. |
| **Study** | [`08_study.png`](ui-reference/08_study.png) | Concept-first bilingual reading and What/Why/Example/English collapsibles left; evidence/connected concepts/mastery right. Source text and inference visibly separated. |
| **Practice** | [`09_practice_question.png`](ui-reference/09_practice_question.png), [`09b_practice_rubric.png`](ui-reference/09b_practice_rubric.png) | Before answer: large question/input with no rubric. After submitted answer: step rubric and feedback below, history right; self-check never masquerades as assessed mastery. |
| **Settings** | [`12_settings.png`](ui-reference/12_settings.png) | Canvas and course sync choices left; provider/STT/preferences/data policy right. True test result and errors; no credential exposure; long page remains navigable. |

For each page, store the actual browser capture at the **matching viewport and equivalent state** alongside the reference filename in the QA record. Note concrete differences and corrections, then capture the corrected state. If browser security prevents inspection of the actual React page, set visual acceptance to `BLOCKED`, do not bypass the restriction or report `PASS`. A screenshot's existence without visual inspection is insufficient.

## 6. Screen-by-screen acceptance matrix

The following are the minimum page-specific completion criteria in addition to Sections 2–4. The implementation plan may deliver them in stages; assess the approved phase scope, list deferred criteria explicitly, and never call a partial page fully accepted.

| Page | Required visual/interaction and functional checks |
|---|---|
| **Today** | Current objective/deadline, ranked actionable tasks with relevance, evidence, time estimate and Start action; secondary course tasks below. Start opens the appropriate workflow. Completing a task does not itself change mastery. A completed practice attempt updates next actions based on its actual result. No vanity metrics. |
| **Courses** | Select and open a course, display import/processing state and current course context. Canvas import or manual course creation works in scope. Switch between two distinct courses; no leaked knowledge, assignments, deadlines, or mastery. Empty course offers a meaningful next step. |
| **Overview** | Show course goals, instructor/course model status, current assessment, material/evidence status, and useful entry points. Data is scoped to the selected course. Unknown dates and scope are explicit; no invented statistics. |
| **Materials** | Preserve Canvas module/week structure, search/filter, manual upload and processing states. Preview and authorize read-only sync; display downloaded/ready/failed/needs-access outcomes accurately, including unavailable videos and external links. Original source and parsed passage can be opened and located. Repeat sync does not duplicate materials; repeated module references are retained. |
| **Professor Lens** | Show teaching priorities, reasoning patterns, answer expectations, and evidence register; distinguish direct rubric, instructor statement, source excerpt, interpretation, and conflict. Source anchors open the correct evidence. Candidates from class can be reviewed/edited/accepted/rejected individually. Do not build a professor biography, infer private beliefs, or present AI-generated statements as instructor quotes. |
| **Knowledge** | Preserve a logical multi-column concept map, readable labeled/directed edges, a route focus view, full map, outline, and search/filters. Test pan/zoom, node selection, neighbor navigation, route step transitions, and shared concept state. Keep the supplied reference fixture's 53 nodes, 79 relations, six logical groups and seven routes intact; independently generated courses use their own graph structure. Node details include core, What/Why/Example/English, traps, evidence and mastery. Inspect the graph at actual usable zoom, not just fit-to-screen. |
| **Live Classroom** | Dedicated split transcript/question assistant, readable bilingual question and short English response, current mode/provider, recording/permission status, elapsed time, pause/end, pin or explain-last-question action, and Focus Mode with clear exit. Test start/pause/resume/end, partial vs finalized transcript, stable question, provider/STT failure without transcript loss, and after-class evidence candidates. With permitted or synthetic multi-voice audio, verify distinct anonymous Speaker 1/2/3 labels survive reload; in a 1→2→3→1 sequence, the returning first voice keeps Speaker 1 when evidence is strong. A borderline return must show uncertainty rather than invent Speaker 4. Mark numbers as automatic estimates, never infer professor/student roles, and show uncertainty for short or mixed speech instead of inventing a label. Captions-only prevents answer generation; respect actual recording and AI-use restrictions. Clearly distinguish simulation from live input. Default local ASR transcribes original speech; Codex/Claude official CLI handles text reasoning only after explicit authorization, and may use cloud quota. Add a local translation model only when real-time translation is enabled. Do not present desktop dictation as an embeddable API. |
| **Assignments** | Assignment instructions, rubric and permitted AI-use policy before drafting; selected source pack and missing inputs; permitted one-click first draft, editable writing workspace, source-backed requirements/citation checks, version history and export. Test edit/save/reload/restore and correct source anchors. Do not invent personal reflections, citations, or missing material. No automatic Canvas submission. AI drafts do not increase mastery. |
| **Exam Prep** | Assessment selector, scope/format/date/allowed aids and uncertainty, independent exam evidence/importance/mastery columns, filters, reasoning routes and adjustable study-time budget. Test scope exclusion, unknown mastery, overrides and plan recalculation within budget. Source evidence remains inspectable; no unsupported probability of an exam question or grade forecast. |
| **Study** | Concept-first reading workspace with course framing, original source, bilingual explanation, examples and concise English phrasing. Navigate related concepts and sources; open a practice task without losing course context. Distinguish textbook framing from instructor evidence. Do not replace with a generic chat box. |
| **Practice** | Recall, comparison, case and multi-node route exercises in approved scope. Student submits an answer before seeing the rubric/reference answer. Show step-level feedback, missing reasoning, misconception and next review; distinguish instructor vs generated rubric, self-check vs assessed mastery. Test attempt persistence and feedback changing recommendations. Mock exam follows confirmed or user-configured rules. |
| **Settings** | Backend-managed Canvas/provider/STT configuration, language, default budget and recording/AI-use preferences. Verify connection and show actual success/failure. Support distinct fast classroom and deeper analysis providers as planned; distinguish local CLI from local inference. Credentials never appear in browser logs, screenshots, client bundles or Git. No accounts, teams, or billing UI. |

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
4. **Coursework:** Select IST603 fixture → assignment prompt/rubric → source pack → confirm allowed drafting → draft/edit → requirement check → version restore → export. Reload and verify saved work; switch courses and confirm isolation. Verify that an AI-prohibited or unknown-policy task does not silently enable disallowed drafting.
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
