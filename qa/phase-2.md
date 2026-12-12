# Phase 2 — Canvas read-only source sync

Status: **PASS with a synthetic Canvas fixture; real school integration unverified**.

## Delivered

- Local Settings connection test, course/module preview, local course import and explicit sync/retry. Canvas credentials remain only in backend local configuration. The client issues GET requests to the configured HTTPS Canvas origin, follows same-origin `Link` pagination, and downloads authorized files without forwarding the token to file hosts.
- PostgreSQL migrations `0004`–`0007`: Canvas link, modules/items, resources, sync runs, assessment metadata, HTML source kind, material version flag and resource-to-module lookup index. Applied to the application and isolated test databases.
- Idempotent sync imports readable syllabus, pages, assignments and PDF/TXT files into local immutable originals and anchored passages. Repeated modules retain distinct positions while sharing one resource. A changed file creates a new current material and preserves old passages, concepts and attempts. Restricted media remains a discoverable `needs_access` row, with its original Canvas link.
- Materials now combines local and Canvas sources in one inventory and inspector, including access-limited rows, status filtering, a live Sync Canvas action and module names. Settings reports partial runs and a real retry action. `qa/run_canvas_fixture.py` runs a clearly labeled synthetic Canvas server against isolated `cyp_test` only.

## Verification

- `pytest backend/tests -q`: **13 passed** on PostgreSQL. Canvas tests cover opaque pagination, cross-origin `Link` rejection, 403, preview/import, repeat sync and retry, one file in two modules, inaccessible media, HTML anchors, saved concept/attempt preservation and changed file version.
- `GET /canvas/courses/{id}/resources?limit=100`: **4 SQL statements at 10 and 100 resources**, including full HTTP serialization. The extra statement batches module titles for the page; query count does not grow per row.
- `qa/phase2_query_plan.py` used 100 rolled-back resources and 100 module references in PostgreSQL. Bounded resource page: 100 rows, 2 shared buffer hits, 32 kB sort, **0.046 ms** execution. Batched module lookup: 100 rows, 2 buffer hits, hash join, **0.054 ms**. The tiny fixture uses sequential scans; the `canvas_resource_id` index supports larger module tables. This is a query shape regression check, not a production latency claim.
- `npm run build`: TypeScript/Vite passed after Materials edits.
- In the permitted in-app browser, used Settings on a synthetic `FIX501` course to test connection, preview two modules, import, sync and retry. Each sync found 5 resources, 4 ready and 1 access-limited. Materials displayed all five in a single inventory, selected the restricted video, showed the access message and Canvas original link, filtered to `Needs access`, and resynced without adding duplicate rows. Opened the local original; the tab showed the exact fixture text. No browser console errors were reported.
- Visually compared the actual Materials page with `ui-reference/04_materials.png` at 1440×900, 1024×768 and 390×844. Corrected inherited button styling, merged the access-limited resource into the main table, aligned the summary cards, and added the reference sync action. At 1024 the document scroll width was 1009 for inner width 1024; at 390 it was 375 for inner width 390. Screenshots were inspected in the browser session but were not saved as project files.

## Boundaries and follow-up

- No real Canvas account was connected, and no school endpoint or token was tested. The fixture does not establish real institutional permissions, file-host behavior, LTI/Studio access or production latency. These remain external integration checks requiring user-provided credentials and separate authorization.
- Assessment metadata is persisted for later Overview/Exam Prep work; those pages are not yet complete. Large or unsupported media is represented by metadata and original links, not downloaded. The screenshot baseline is the user-provided `ui-reference/` set; the browser security policy still prevents direct prototype interaction.
- The fixture browser QA used isolated `cyp_test`; after verification the fixture server was stopped and the ordinary FastAPI server was restored to the application database. Do not treat synthetic `FIX501` as a real course.
