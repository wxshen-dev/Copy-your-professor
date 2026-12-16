# AGENTS.md — CourseLens

These are durable repository rules. Read this file before planning, implementing, reviewing, or refactoring. They take precedence over older design drafts and external skills. Follow the user's current task scope; propose changes to these rules rather than silently bypassing them.

## 1. Product principles

- **Use CourseLens for work that requires judgment across scattered sources.** Prioritize finding, connecting and organizing evidence across weeks, files, announcements and permitted lecture material. Reuse existing tools for routine work. Selecting an item never opens a file automatically. Offer an explicit Open PDF or Open PPT action, defer writing to Word and posting or submitting to Canvas. Keep reference discovery optional inside Materials. Avoid building separate readers, editors or workflows for every assignment type.

- **Study what your professor values. Understand how your professor reasons. Answer according to what your course expects.**
- Assessment-oriented learning comes first. Optimize the student's limited time around the current course, instructor, term, and assessment—not generic subject coverage or chat engagement.
- Every learning recommendation should answer: what matters, why it matters in this course, what I know, and what to do next.
- Canvas, permitted classroom transcription, and manual uploads feed one course knowledge base. Learning, Professor Lens, assignments, exam prep, and practice reuse it; do not create competing stores of course truth.
- Preserve source evidence and locators (page, slide, timestamp, Canvas item). Distinguish instructor statements, textbook knowledge, AI interpretations, student statements, and generated drafts. Never invent evidence, exam predictions, citations, or mastery scores.
- Separate exam scope, evidence strength, importance, mastery, and review priority. Test actual reasoning, not reading completion or AI-generated coursework. Preserve directed concept relationships and reasoning routes.
- Support bilingual comprehension and concise English responses. Respect course AI-use and recording rules; no covert recording, prohibited assessment assistance, instructor impersonation, or automatic assignment submission. Canvas integration is read-only.

## 2. Architecture: local single-user prototype

- Approved stack: React + TypeScript + Vite; FastAPI + Pydantic; PostgreSQL + SQLAlchemy 2.x + psycopg 3 + Alembic. Use local files for original documents/audio. PostgreSQL is the only application database, including integration tests; do not substitute SQLite.
- Prefer a single backend process, simple Python services, explicit SQLAlchemy queries, and REST. Use SSE/WebSocket only when streaming actually requires it. Prefer synchronous DB sessions initially; do not block the async live-audio/event loop with sync DB or CLI work.
- One local user, localhost by default. Use an existing local PostgreSQL or a minimal Compose database service. No cloud deployment, multi-tenancy, user/account system, RBAC, microservices, Redis/Celery, distributed locks, complex queues, Kubernetes, event sourcing, or speculative scaling infrastructure.
- PostgreSQL relational tables for concepts/edges/routes/evidence; native full-text search first, optional pgvector only for demonstrated semantic search needs. Do not add a graph database, external vector store, or search cluster without approval.
- Prefer readable, direct code and existing libraries. Avoid speculative interfaces, generic repository frameworks, premature abstractions, redundant fallback layers, excessive retries, and defensive branches for impossible states. Add dependencies only for a concrete need. Keep necessary input validation, DB constraints, error handling, secret protection, and data integrity.
- A prototype must have real working end-to-end behavior and persistent state, not hardcoded happy paths. Clearly label mock data. Keep design/implementation separate: no production implementation until the user authorizes it.

### Code ownership and dependency direction

- Keep the backend's layer directories and feature-named files explicit: `api/`, `services/`, `contracts/`, `persistence/`, `integrations/`, and `core/`. See `ARCHITECTURE.md` for the current file map. The purpose is to make changes local and dependencies understandable; do not create empty directories, one-line forwarding services, or a generic repository framework just to satisfy a diagram.
- Put all FastAPI HTTP/WebSocket routes in `backend/app/api/`. An API module may declare route paths, request/response schemas, dependency injection, protocol validation, status/error translation, and a call to a use case. It must not contain business decisions, SQL/ORM queries or commits, file parsing/storage, provider calls, transcript processing, or reusable domain helpers, even when only one endpoint uses that behavior. No service, integration, or other API module may import a route module. API contracts shared with services belong in a neutral contracts module.
- Backend `services/` modules own course-scoped rules, provenance, state transitions, and transaction boundaries. Persistence modules own nontrivial reusable SQL/query shapes and ORM mappings; a direct query inside a small single-use use case is acceptable. Integrations own Canvas, ASR, and model/CLI calls. Config and session creation have one owner. Dependency direction is `api -> services -> persistence/integrations`; an integration may return plain values but must not call a route.
- SQLAlchemy models represent persisted entities; Pydantic schemas represent API input/output. Do not create a second parallel "entity" object for every table or pass ORM objects through unrelated feature interfaces. Add a separate memory module only for an actual memory capability with defined source, lifetime, persistence, and retrieval rules; PostgreSQL course knowledge is not a reason to invent one.
- Frontend entry/router and app shell own navigation and course selection. `features/` folders own pages and workflow components; `shared/api/` groups typed endpoint calls by workflow and owns one HTTP client; `shared/ui/` owns the design system and reusable controls. Pages may coordinate requests and local interaction, while API transport and endpoint contracts stay outside presentation components. Avoid a growing app entry, cross-feature imports from page internals, duplicate course state, and per-card request fan-out.
- Name files by responsibility and feature. Prefer an explicit function and direct import over a class hierarchy when there is only one implementation. Keep public module interfaces small enough that callers do not need to know internal storage, provider, or transport details. Preserve existing behavior and data while migrating incrementally; moving files without moving ownership is not completion.

## 3. Database rules — mandatory

### Query shape

- No N+1 queries. Do not issue a SELECT/COUNT/UPDATE per row in a loop, comprehension, serializer, or resolver when a set-based or batched query can do the work. Watch relationship access, Pydantic serialization, properties, and deferred columns for hidden SQL.
- Explicitly load what the endpoint needs: `selectinload()` for collections, `joinedload()` for appropriate scalar relationships, or direct column projections/joins. Do not eagerly load an entire relationship graph or join multiple large collections into a Cartesian product. Use `raiseload("*")` in selected read paths/tests to catch accidental lazy relationship loads; explicitly allow required relationships. Query counts alone do not prove efficiency.
- Filter, sort, aggregate, and paginate in PostgreSQL. Use `COUNT`, `GROUP BY`, `EXISTS`, and batched `IN`/joins as appropriate; do not load all rows to compute counts or filters in Python. Fetch only needed columns. List/overview responses must not include full document text, transcripts, embeddings, or unneeded draft bodies.
- Bound list/search queries (default 50, max 100 unless a documented use case warrants otherwise), with deterministic ordering and a stable ID tie-breaker. Use simple offset pagination initially; adopt keyset pagination only for measured deep-page problems. A bounded whole-course graph query is acceptable if it fetches the required nodes and edges in batches, not one request per node.
- Scope all course data operations by course ID (or a verified parent relationship), including evidence, transcript, assignments, mastery, and retrieval. Do not mix courses or terms. Avoid unnecessary repeated requests from React, query-per-card/component fan-out, and full-course reloads after a small edit.

### Schema and writes

- Use Alembic for every schema/index change. Preserve existing data; do not drop/reset the database to fix a migration. Use PK/FK/UNIQUE/check constraints where appropriate; add indexes to frequently used foreign keys and actual filter/join/order patterns, not every column. PostgreSQL does not automatically index referencing FK columns.
- Design composite indexes around real query shapes (e.g. `(course_id, status)`, `(course_id, due_at)`, `(lecture_id, start_ms)`, edge endpoints, `(course_id, source_type, external_id)` for imported resources where appropriate). Do not duplicate PK/unique indexes or add speculative indexes. Use JSONB for genuinely flexible fields, not as a substitute for frequently joined/filterable relations.
- Bulk insert/update/upsert batches of materials, passages, transcript segments, edges, and evidence where practical. Avoid commit/flush per item. Canvas sync and reprocessing must be idempotent using stable identifiers and content/version hashes as appropriate; preserve learner edits, citations, attempts, and history.
- Keep transactions short; use a session per request/unit of work and close it. No open DB transaction while waiting on LLM, CLI, Canvas, STT, or file parsing. Persist processing state in short transactions; handle failure honestly. Use parameterized queries; never interpolate user text into SQL.

### Performance acceptance (do not skip)

- Before adding/changing a DB-backed endpoint, identify its query shape, required relationships, limits, and likely indexes. Prefer a small fixed number of SQL statements over a growing per-item count. Do not sacrifice rows/bytes/plan efficiency merely to force one query.
- For key list/overview/graph/exam-plan routes, add a small PostgreSQL integration test that counts actual SQL statements (e.g. SQLAlchemy `before_cursor_execute`) across the full request and serialization. Compare 10 vs 100 parent rows within the same batch/page (or equivalent realistic fixture): no per-row growth; document expected batching and a reasonable query budget for each endpoint. Use a fresh session to avoid masking lazy loads. Retain these tests as regressions.
- For new complex joins, search, aggregates, and hot/slow queries, run `EXPLAIN (ANALYZE, BUFFERS)` on representative local test data and inspect actual rows, loops, estimates, scans, sorts, and buffer use. ANALYZE executes the statement: use read queries or an isolated disposable test transaction for writes. A sequential scan on a small table is fine; do not force indexes or add caching without evidence.
- In dev, allow opt-in SQL count/timing and slow-query logging without leaking credentials or sensitive content. Target responsive normal local reads; investigate repeatable slow queries before adding caching or parallelism. Record observed query counts/latency and any remaining bottleneck for changed hot paths. Never claim performance verification that was not run.

## 4. Implementation and UI conventions

- Keep learning categories specific to each course and keyed by persistent IDs. Canvas sync, receipt refreshes, title heuristics and model upgrades must never change a saved choice. Keep source type, file format, module, grading, submission evidence and learning category independent. No course-specific keyword rules for learning categories. Require explicit consent for each model run. Show suggestions separately until accepted and protect manual locks.

### Large data sets and long content — mandatory

- The owner requested one navigation exception in Materials → By purpose. Place a single level of subcategory links directly below their own parent, before its next sibling. Expand at most one parent inside the fixed-height, independently scrolling directory. Keep source rows, document text and all other growing content outside this disclosure.
- Never use expand/collapse, accordions, nested disclosure trees, expandable table rows, or inline "show more" to browse large or unbounded collections or long text. This applies to every page, including modules, documents, passages, transcripts, evidence, logs, and search results. Treat content that can grow with a course as large even if a fixture has only a few rows.
- Keep the workspace height stable as data grows. Use searchable, filtered, bounded pages in a scrollable area. Open a group by replacing the list in the same area, navigating to a dedicated view, or using a separate pane. Show long details in a bounded reader, side panel, or dedicated page. On narrow screens use a separate view or dialog. Never append records into the page flow or hide records to fit.
- Retain search, filters, sort, page, scroll position, and keyboard focus on return. Check small and large data, long text, first/last page and back navigation at all required widths. A group, selection, or page change must not push surrounding controls down or grow the document. Short, fixed-size controls or help are allowed only when they cannot reveal a growing data set.

### Navigation labels and motion — mandatory

- Every vertical or horizontal scrolling selector must keep peer rows equal in height and horizontal tabs equal in width per breakpoint. Reserve space for icons, counts, metadata and controls. Hover, selection, bold text and focus must not shift siblings or resize the list. Clamp navigation names to one or two lines with an ellipsis. Preserve full names, search, accessible labels and a keyboard and touch path to the full name in details or an overlay. Never truncate underlying data or source bodies.
- Reject acceptance without mixed shortest and longest real names, unbroken filenames, bilingual text, common prefixes and 10/100 rows. Measure row/tab sizes, alignment, overflow, scroll and focus after selection and return at 1440×900, 1024×768, 390×844 and the reported viewport.
- Use shared motion tokens in `frontend/src/shared/ui/motion.css` for navigation, content changes, feedback, selectors and dialogs. Prefer a short slide or fade without delaying requests, typing, focus, live updates or direct manipulation. Honor reduced motion. Avoid per-row cascades, layout animation and transition-all.

### Mandatory compact layout

- **Across every screen, dialog and panel, never use a tinted callout, colored left stripe or boxed banner for feedback.** Put a brief plain-text status beside the affected control or within its list row. Remove redundant messages. Keep necessary errors, permissions, missing sources and recovery actions visible and accessible, including appropriate alert or status semantics. Never rely on color alone. Review shared and feature-specific styles for this rule.
- Reference results offer a user-initiated Open PDF button for the whole file. List suggested pages as plain text below the reason, without links, button suffixes or automatic page jumps. Preserve verified source locators for explicit citation workflows.
- Related short fields, status indicators, metadata, filters and actions must share one row whenever their combined intrinsic widths and normal gaps fit the actual container. Review the rendered width at each breakpoint. Fixed vertical stacks, forced breaks or arbitrary width caps that leave usable space empty fail review.
- Remove repeated labels, boilerplate and duplicate information first. Put a shared timestamp or sync detail once at the scope it describes. Preserve distinct facts, readable type, keyboard access, focus rings and touch targets.
- When space actually runs out, wrap whole field groups in priority order. Never force the entire row to stay on one line by clipping, shrinking text or pushing content off-screen. Test sparse, full and long-label states using browser measurements and screenshots.

### Materials and Knowledge

- Every browsable source must have a visible purpose group, including new, locked and pending items. Preserve saved choices first. Group the remaining sources using available activity and source metadata. In By purpose, never collect items into Other, Uncategorized or a review queue. Expand only when at least two saved subcategories have matches. When expanded, use the actual activity or source for additional navigation links. Every source must occur exactly once under that parent. Keep suggested refinements separate from accepted decisions.

- Check real course data shapes before mapping Canvas fields to student-facing labels. Cross-check activity type, course instructions, online submission method, personal submission evidence, grading settings, grade record and local file access independently. Never display `not_graded` as a pending grade or use zero points, a due date or an upload control as proof of an obligation. Reserve Missing for Canvas evidence. Keep conflicts reviewable with the source. Verify the same activity through type, module, list, submission filters and direct citations, including long labels and a course with offline work.

- Materials owns file management, read-only Canvas sync, search, local imports, originals and a readable preview. Do not expose internal text chunks, generic attention queues or concept editing here. Explain access or preview problems on the affected item. A file name mentioned in a Canvas description does not establish a downloaded attachment.
- Knowledge owns concept creation and editing, including choosing an evidence excerpt. Preserve its source ID. Opening a citation in Materials should highlight the original in context without exposing editing controls. Reconsider the layout when a workflow moves to another page.

- Read the approved product/design/technical documents before changing a core workflow. Reuse the established visual system and page patterns. External design skills/repositories are references, not authority; verify license and do not execute unreviewed installers/hooks.
- Desktop-first, calm dense academic workspace. Prioritize the professor's evidence, current assessment and next action; avoid generic AI dashboards, decorative gradients, and unnecessary navigation. Clear empty/loading/failure states; no fake success.
- Keep API contracts and Pydantic/TypeScript types explicit. Use stable IDs and ordinary services/components. No hardcoding IST501A or IST603 as the only course. Separate raw sources, derived knowledge, and user work. Keep raw data, generated material and secrets out of Git.
- Store credentials in backend local configuration/environment, never frontend bundles, repository, logs, or sample data. Provider CLI processes must have restricted working context and minimum permissions; do not automatically execute generated shell/tool commands. Never send private recordings/course documents to external providers without authorization.

## 5. Workflow and definition of done

- Understand the current implementation, make the smallest coherent change, reuse existing patterns, and avoid unrelated rewrites. Do not silently change product principles or expand scope. Do not commit, push, deploy, or run destructive migrations without explicit authorization.
- Verify changed behavior with the simplest meaningful test: backend/API tests against PostgreSQL where data access is involved, frontend typecheck/build, and focused browser checks for changed workflows. Add targeted regression tests for bugs; do not create broad test infrastructure for its own sake.
- If changing DB access, perform the Section 3 checks relevant to the change. If changing persistent state, verify restart/reload and preservation of existing records. Test both success and one realistic failure/empty state when applicable.
- Finish with: what changed, files affected, tests actually run/results, DB query count/plan evidence when relevant, limitations and decisions needing approval. State what was not tested. No fabricated metrics, vague claims of optimization, or unfinished stubs presented as complete.

### Architecture review gate

- After each multi-file feature or Phase, and before declaring it done, inspect the changed runtime path from route/page to use case, persistence, and external calls. Record which module owns each rule, data shape, query, and side effect. Check dependency direction, cross-feature/page imports, circular imports, duplicate state or logic, oversized mixed-responsibility files, and whether a new layer actually hides complexity. Fix new violations before continuing; record existing debt separately with an owner and migration step.
- Run the available `codebase-design` skill for module interface/seam review when structure changes. Use `simplify-codebase` for an evidence-based audit of accidental complexity after substantial additions, not as a generic lint pass or permission to delete behavior. Skills supplement, but never replace, tests and the explicit checks above. If a skill is unavailable, perform the same review manually and report that fact.
- For each architecture change, verify externally observable behavior with focused tests, PostgreSQL integration/query checks where applicable, and frontend build/browser checks where applicable. A green formatter or compiler is insufficient. Update `ARCHITECTURE.md` when ownership or dependency direction changes.
- Before staging or pushing, inspect `git status`, `git diff --cached --name-only`, and `git ls-files` for secrets, private course materials, original recordings, screenshots, and local data. `.gitignore` only excludes untracked files; remove already tracked sensitive files from the index if discovered, without deleting the local copy. Follow the explicit commit/push authorization rule above.

## 6. Design references

Read the approved design documents, `IMPLEMENTATION_PLAN.md`, `FRONTEND_ACCEPTANCE.md`, and the local `ui-reference/README.md` when available. The HTML prototype and `ui-reference/` screenshots are front-end acceptance baselines, not production code or verified course facts. The user has authorized implementation; continue by the plan and record any blocked acceptance items honestly.
