# Copy Your Professor — DESIGN.md (v0.5; UI baseline v0.4)

**Status:** design proposal, pending owner approval.  
**Product:** local, single-user academic workspace for professor-aligned assessment preparation.  
**Visual direction:** *The Academic Workbench* — a calm, practical, evidence-led desktop tool.  
**Repository rules:** `AGENTS.md` is the durable product and engineering contract. PostgreSQL is the approved database. Keep queries bounded and batched; no N+1 or per-card fetch fan-out. See AGENTS.md for performance and implementation acceptance. UI remains the v0.4 baseline.

**Reference implementation:** `Copy_Your_Professor_Prototype_v0.4.html` (interactive HTML, no live integrations).  
**Knowledge reference:** `IST501A_Final_Concept_Map_v4.html` (user-provided; imported analysis, original sources not independently checked).

## 1. Product principle

**Study what your professor values.** Don't just study the subject; study how it is taught, understood, and assessed in this course. Optimize learning effort toward authorized assessment objectives and actual course expectations, not maximum generic knowledge coverage or consumption of AI output. The product serves the student's preparation, comprehension and independent performance; it is not an impersonator, an exam-answer predictor, a surveillance tool, or a tool for bypassing course rules.

Design the system around a **course-specific Professor Lens**, not a universal personality model. The lens represents observable academic framing, examples, questions, grading expectations and evidence. It must not infer a professor's private beliefs or claim to speak for them. An academic framing used in class may differ from a textbook; present the distinction, attribution and uncertainty rather than silently replacing one with the other. Assessment rules and academic integrity take precedence. Classroom recording/AI assistance require permission; in assessments where assistance is prohibited, disable those features and respect the relevant restrictions.

### Who and when

- Primary user: graduate student in an English-language course who wants bilingual comprehension, concise oral responses for permitted discussions, and efficient assessment preparation.
- During a normal week: Canvas sync → pre-class reading guide → permitted classroom comprehension → after-class evidence review → assignment preparation.
- Near an exam: verify scope and rubric → prioritize concepts and routes → study → practice without help → targeted feedback → reallocate remaining time.
- Three views of truth: original course source; evidence-backed interpretation of the course; learner-generated/AI-generated study or draft artifacts. Never merge these categories.

## 2. Product structure and navigation

Use a desktop-first app frame (not a landing page). A compact left rail remains stable; the course selector is explicit and all course-level queries are scoped to its ID. Display the active assessment when relevant. Use a separate full-width focus mode for live classroom.

| Group | Destination | Main job | Primary action |
|---|---|---|---|
| Workspace | Today | Decide next action across courses | Start recommended task |
| Workspace | Courses | Choose course and understand import state | Open course / import |
| Course | Overview | Understand objectives, scope, course model health | Open current assessment |
| Course | Materials | Canvas sync, upload, parse, read original sources | Sync / process / open source |
| Course | Professor Lens | Understand the course's teaching and grading patterns | Inspect evidence |
| Course | Knowledge | Explore connected concepts, examples, exam routes | Study selected concept / route |
| Work | Live Classroom | Follow class in permitted settings; save transcript | Start/pause/end session |
| Work | Assignments | Work from assignment requirements and source pack | Generate allowed first draft |
| Prepare | Exam Prep | Decide what to study for a specific assessment | Start or adjust plan |
| Prepare | Study | Understand course material and produce own explanation | Recall / practice |
| Prepare | Practice | Demonstrate independent mastery, detect mistakes | Answer then review |
| Workspace | Settings | Configure Canvas/provider/STT/language | Verify configuration |

Do not add separate pages for summaries, flashcards, quizzes, notes, discussions, sources, graphs, reports, or calendars unless they serve a real distinct job. Prefer tabs or panels inside these destinations.

## 3. Visual system

The design uses the restraint of professional research/document tools and task managers, not the aesthetics of an AI marketing site. Reference GitBook/Notion for reading, Linear for density and navigation, and research tools for evidence inspectors. Do not copy trademarks, proprietary artwork, or entire design systems.

| Token | Value | Use |
|---|---|---|
| Canvas | `#F6F5F1` | Warm neutral main background |
| Surface | `#FFFEFA` | Reading/writing panels |
| Sidebar | `#EFEFEA` | Quiet app navigation |
| Text | `#242A28` | Main text |
| Secondary text | `#69736D` | Supporting details, never essential content alone |
| Border | `#E1E3DC` | Fine dividers and panel boundaries |
| Primary | `#285C49` | Selected nav, main action, focus |
| Primary soft | `#EAF1EB` | Selection and restrained emphasis |
| Exam-related evidence | `#986021` | E3 accent with text label |
| Inferred / source reference | `#476A78` | Evidence category with text label |
| Error | `#9A4B41` | Actual error / failed processing |

Typography: Inter if available, then system sans; include a clear CJK sans fallback. Use Georgia or equivalent serif sparingly for editorial intro, reading/writing area, never for small labels. Body 14–15px, long reading 15–16px, headings 28–32px, section titles 15–17px, metadata 12–13px (smallest auxiliary label 10–11px; increase for readability when necessary). In classroom, 20–26px for question and short English answer; normal transcript 15–16px. Do not use letterspacing or all caps for long text.

Layout: desktop sidebar ~225px, topbar ~59px, content padding 24–32px; 4/8px spacing base; 8px surface radius, 6px controls. Dense, scannable lists and consistent margins; whitespace follows tasks. Tables with clear row separators and keyboard-operable actions. Use a 1fr + inspector split for source-heavy work. At narrower widths, stack the inspector below main content; allow horizontal scroll only inside graph/tables, not the entire document. Focus mode hides global nav while retaining exit/pause/stop controls. Make keyboard focus visible. Respect reduced-motion settings. Do not rely on color alone.

Prohibited defaults: gradients/glow/glassmorphism, huge dashboard statistic tiles without actionable meaning, excessive pills, generic purple AI accent, stock photography in workspace, decorative charts, vague AI marketing copy, repeated hero headings, empty visual cards, unnecessary animations, tiny type or content hidden by fixed panels. One main action per task area. Use plain-language microcopy.

## 4. Information hierarchy: professor-aligned model

Always separate the following dimensions, both in the data model and UI:

| Dimension | Representation |
|---|---|
| Assessment scope | In / out / unknown, source + effective date |
| Evidence category | E3 exam-related statement; E2 lecture emphasis/question/correction; E1 reading-based relevance |
| Verification | Verified source / imported analysis needing review / inference / conflict / unknown |
| Assessment importance | High / medium / low / unknown, explain rationale and allow override |
| Mastery | L0 not assessed, L1 recognition, L2 understanding, L3 application, L4 demonstrated transfer; self-review separate |
| Route readiness | Per-step demonstrated performance, separate from node mastery |
| Time | Remaining user budget, estimated task minutes, assessment date |

E3 does NOT mean a guaranteed exam question; distinguish explicit inclusion/exclusion, exam-related remark, good practice question, and AI inference. Deduplicate citations from the same source excerpt. Never manufacture a percentage probability of appearing on an exam or a grade forecast. A useful priority heuristic is qualitative assessment importance × demonstrated gap × urgency, with an estimated time cost. Unknown mastery gets a diagnostic, not a score of zero. Unknown scope is a confirmation task, not exclusion. Explicit exclusion overrides frequency. Allocate remaining time within budget, and explain why tasks move up/down. Self-check can affect a clearly labeled demo recommendation, but not model-verified mastery.

## 5. Screen-level design contracts

### Today
Show one active objective and deadline, then a short list of next actions and course evidence. No vanity KPIs. Task shows why relevant, evidence category, type, minutes and Start. Cross-course work appears below. Marking a task done means complete, not mastered. After practice, prioritize missing reasoning steps or next-due review.

### Professor Lens (core differentiator)
The view is a course model, not a biography. Three sections: (1) how this course reasons (patterns linked to concrete examples and routes), (2) answer expectations (direct rubric vs provisional inferred structure), (3) evidence register with source anchors, original excerpt/verification status and interpretation. A small evidence count is allowed because it explains available support. After-class candidate inbox feeds this register, never claims automatic verification. Allow edit/accept/reject and mark contradictions at the item level, not a mandatory workflow gate. Show textbook vs class framing on a concept if sources disagree. Keep source links from professor lens through study and practice. A model version is a snapshot of evidence, not a fine-tuned professor model.

### Live Classroom
Make it useful in a few seconds, not another chat window. Top: course, recording/permission state, elapsed time, provider, mode, pause/end. Left: live transcript and timestamped context. Right: "What is being asked?" in preferred language, short English suggested response first when permitted, then optional reasoning and source citations. Use big readable text, pin question, expand reasoning, no autoplay or automatic speech. Focus mode. Keep last question stable until new complete question is detected; do not replace it on every interim ASR token. Preserve transcript on pause/provider failures. If question is ambiguous, show uncertainty and allow a manual "explain last question" trigger. Never present AI output as an instructor quote. After class: transcript, candidate teaching points, examples, questions, corrections, exam/assignment signals, source links and review. No automatic attribution without speaker evidence. Simulated mode is distinctly labeled. Captions-only disables answer generation; where course rules prohibit any recording/AI use, do not use the feature.

### Knowledge
One node/edge dataset shared with Exam Prep, Study and Practice. Start with a reasoning-route focus view; switch to full map, outline, search. Full graph uses logical grouping, readable labels, zoom/pan or scroll; selecting a node shows its actual neighbors and relation labels. A route is an ordered educational sequence, not necessarily a direct edge chain. Inspector: bilingual title, exam evidence and rationale, core sentence, What/Why/Example/English sections, overall example, common traps, source anchors, connected concepts, mastery status. Keep user-provided 53-node/79-edge/7-route dataset intact as a fixture; source claims not independently verified. A different course generates its own schema/grouping and never inherits IST501A assumptions.

### Exam Prep
Select assessment, show date/scope/format/allowed aids, source and unknowns. Table of concepts with independent scope/evidence/importance/mastery; use filters and search. Evidence links to Lens and original source. Show practice routes, assignment/exam format, priority reasons and plan that fits budget. Allow override with source note and preserve prior analysis. Add answer bank / authorized review sheet as study artifact, not unsupported predictions. Never assume an exam is open-book or AI-allowed.

### Study / Practice
Study: concept detail first, course-specific framing, original source (when imported), translation and English phrasing; teach reasoning and examples, not generic long summaries. Practice: answer before rubric; choose recall, concept comparison, case or multi-node route. Scoring must provide step-level evidence, missing reasoning and next action. Do not advance mastery from document views, AI-written assignments or one lucky multiple-choice answer. Keep attempt history and misconception records. Show instructor rubric separately from generated practice rubric. Prototype self-check is not AI grading. Full mock exam uses only confirmed or user-configured format; report coverage/gaps rather than guarantee a grade.

### Materials / Canvas
Course sync preview then authorized import. Keep Canvas module/week ordering; same file may appear in multiple modules, deduplicate bytes not metadata relationships. Show statuses: discovered, downloaded, processing, ready, needs access, failed. Link unavailable resources for manual import. Originals and extracted passages remain traceable; no fake pages/timestamps, no bypass of restricted access. Read-only Canvas integration. Preserve current course during sync, display changed items, no noisy progress spam.

### Assignments
Prompt/rubric and AI-use policy first; matched source pack with original excerpts and missing items; one-click allowed draft (outline is an internal visible-on-demand step), editable writing workspace, rubric checks with linked sections, citation check, gap markers, version history/export. User can add case facts and personal reflections; do not invent their experiences. Course expectations derived from readings/lecture feedback are supplemental, not a replacement for assignment instructions. If AI use is forbidden, only permitted learning support. If uncertain, ask for confirmation before draft generation. Never submit on Canvas. Drafting is separate from mastery.

### Settings
Local user only. Canvas base URL and backend-managed credentials; provider verification; choose distinct fast classroom provider and deeper analysis provider; transcription selection, language, default study budget, course/recording policies. API/CLI credentials never exposed in UI logs. Local CLI launcher is not necessarily local model. Use an explicit test and show failure reason. No account/team/billing/multi-user architecture in MVP.

## 6. Functional and visual QA

Primary flows:
1. Select IST501A → open professor signal → concept → study → route practice → review gaps → Today changes.
2. Start a permitted classroom session → transcript updates → question/short response → captions-only suppresses answer → end → review candidate evidence → Lens.
3. Canvas connection → course preview → sync/read source → missing video/link fallback → course knowledge update.
4. Select IST603 → assignment requirements → source pack → AI-use rule → draft/edit/check/version/export → return to course without mixing course records.
5. Exam scope and priority changes → regenerate plan within user time → practice route → evidence link and correction.

Design review checklist (not a certified external score):
- User can tell what matters, why, and what to do next within one screen.
- Source, interpretation, generated content, and measured vs self-rated mastery are clearly distinguished.
- Classroom question + short permitted response are readable without scrolling past transcript or UI chrome.
- All primary controls perform an advertised action or are explicitly marked design-only; no fake success states.
- Empty, loading, unavailable-source, low-confidence and provider failure states have useful next steps.
- Real browser review at 1440, 1024, 390 px; inspect overflow, keyboard navigation, visible focus, contrast, scrolling and zoom. Desktop is main target; mobile is legible fallback, not separate full product.
- No business or production code before user approves design. Do not introduce enterprise infrastructure for a local single-user tool.

## 7. Design skill workflow for Codex

Recommended reference repos (public GitHub; popularity is repo-level, not an independent quality score):
- https://github.com/nextlevelbuilder/ui-ux-pro-max-skill — unified design tokens, accessibility and interaction design. Read relevant SKILL.md/data, not all visual styles.
- https://github.com/pbakaus/impeccable — primary critique, shape, distill, layout, typeset, polish and audit workflow. Repo documents `npx impeccable install`, `$impeccable init` in Codex; inspect installer and optional hook before approving. Use `PRODUCT.md` and `DESIGN.md` as context. Do not claim a critique score unless actually run.
- https://github.com/Leonxlnx/taste-skill — reduce generic AI design; borrow browser review and art direction, not landing-page hero effects. Repo documents `design-taste-frontend`.
- https://github.com/anthropics/skills — frontend-design guidance; strong visual direction without formulaic AI output.
- https://github.com/VoltAgent/awesome-design-md — design-system reference, particularly Linear/Notion/GitBook, not a skill itself.
- https://github.com/vercel-labs/agent-skills — web-design-guidelines and React best practices; selective only, not excuse for excess engineering.
- https://github.com/phuryn/pm-skills — product discovery, JTBD, prioritization and PRD; use the framework, not a large process.

Use these in stages: define job → shape flow → tokens/components → prototype → focused critique → iterate → browser QA. Read relevant current docs/license; don't execute unreviewed scripts or trust hooks automatically. Skills are advisory; this project's DESIGN.md and actual user requirements take precedence. Do not install multiple conflicting design systems. No automatic external sharing of course material.

## 8. What v0.4 actually contains

The self-contained HTML reuses the prior design shell and secondary sample flows, redesigns Today, Professor Lens, Knowledge, Exam Prep, Study, Practice, and Live Classroom, and imports the 53 concepts, 79 directional relations, six groups, seven tours as structured reference data. The original map remains available as a reference view. Route self-checks can change illustrative task weights. All states are in the browser session, not persisted. Canvas, real audio, STT, actual model calls, original reading excerpts and verified mastery are not connected. IST603 demonstrates the assignment workflow, not an independent course model. Chromium was used for local-content browser testing; direct file URL was blocked by the test environment, so the HTML was loaded into a page. This is not a formal WCAG audit, external skill execution, or production implementation.
