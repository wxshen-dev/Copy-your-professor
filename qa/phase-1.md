# Phase 1 — local source to saved recall

Status: **PASS for the Phase 1 slice**. Full Materials Canvas sync, Knowledge graph, Study teaching panels and graded Practice remain assigned to their later phases and are not accepted as complete pages.

## Delivered

- PostgreSQL migration `0002_learning_slice` creates `material`, `processing_run`, `source_passage`, `knowledge_point`, `practice_attempt`, and `study_task`. Migration `0003_recent_task_index` indexes recent completed tasks. Both migrations ran on the application and isolated test databases.
- Local PDF/TXT upload and pasted UTF-8 text store immutable originals under ignored `data/materials/`, a SHA-256, processing status and 1-based PDF viewer page or text paragraph locator. Blank PDFs surface `needs_ocr`; malformed PDFs surface `failed` with error. No printed page number is invented.
- Course-scoped APIs list/search/filter materials and passages, open the original, create/correct a human authored concept linked to a ready passage, save a student's recall with separate self rating, and show pending and recently completed tasks in Today.
- React Materials inventory/inspector, source passages and concept form; Knowledge list/inspector/edit; Study and limited single-concept Practice; Today open/completed tasks. All shown Phase 1 actions use actual APIs and PostgreSQL state. Canvas sync, instructor evidence, generated explanations and assessed mastery are labeled unavailable until their phases.
- `frontend/src/entry.tsx` owns the React root so editing `main.tsx` during Vite HMR no longer creates duplicate roots.

## Verification

- `pytest backend/tests -q`: **7 passed** against actual PostgreSQL `cyp_test`. Tested text source → exact paragraph anchors → concept → task → recall → recent completion, course isolation, concept correction, invalid/blank PDF status, unsupported upload, FK and unique anchor constraints.
- `GET /courses/{id}/materials?limit=100`: **4 SQL statements at 12 and 102 total rows**, returning 100 bounded rows at the latter size. `GET /today?limit=100`: **3 statements at 10 and 100 pending tasks**. Counts include full request serialization and do not grow per row.
- `qa/phase1_query_plan.py` ran `EXPLAIN (ANALYZE, BUFFERS)` in a rolled-back transaction with 100 fixture materials and tasks. Material list: 100 actual rows, 9 shared buffer hits, 32 kB sort, **0.073 ms** execution. Material count: 100 actual rows, 3 buffer hits, **0.025 ms**. Today join: 100 actual rows, 102 buffer hits, 32 kB sort, **0.140 ms**. Tiny test tables use sequential scans; no production-scale performance claim. The Today plan loops over one course row 100 times, acceptable here but recheck at larger course counts.
- `npm run build`: TypeScript and Vite passed after final UI edits.
- In the local in-app browser, created a clearly labeled `TEST FIXTURE — Reliability reading` in `TEST0 · TEST FIXTURE — Phase 0`, saw two exact paragraph locators, created `Reliability`, saw one real Today task, submitted a recall, saw the persisted answer, corrected the concept, and returned to Today to see it under Recently completed. Restarted the FastAPI server and reloaded; source, corrected concept and answer were still present. A fresh browser tab on Practice had no console error/warning.
- Captured and visually inspected actual Materials at 1440×900, 1024×768 and 390×844 against `ui-reference/04_materials.png` and the supplied common shell states; Knowledge and Study against `06_knowledge_route.png` and `08_study.png` at desktop; mobile Study and desktop limited Practice. At 1024, `scrollWidth=1009` for `innerWidth=1024`; at 390, `scrollWidth=375` for `innerWidth=390` (scrollbar width excluded). No horizontal overflow. These screenshots were inspected in the browser session but not saved as project artifacts.

## Boundaries and follow-up

- Phase 1 Knowledge is a source-linked list/inspector, explicitly not the required map. Phase 3 owns the full 53-node reference graph, relations, routes and its visual acceptance. Phase 1 Study/Practice is manual recall with self rating, not graded mastery; Phase 6 owns the full reference panels, question types, delayed rubric and assessment. In this limited Practice view the source is visible, so it is a study aid rather than an exam-like closed-book assessment.
- Canvas remains disconnected and read-only integration unverified (Phase 2). No real course material, private recording, paid model or real Canvas account was used. The `TEST FIXTURE` data stays clearly marked in the local application database.
- The browser cannot directly render the local HTML prototype under current security policy. Formal visual references are the user-provided `ui-reference/` PNGs, read alongside source HTML and the design documents. Phase 1 visual checks cover the implemented slice, not the deferred full-page states.
