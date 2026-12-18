# CourseLens architecture

CourseLens runs on one computer for one student. A React app talks to a FastAPI process over HTTP and a classroom audio WebSocket. PostgreSQL stores course records, passages, review history, and the knowledge graph. The backend keeps original files under `data/`.

## Where changes belong

| Area | Responsibility |
| --- | --- |
| [App shell](../frontend/src/app/App.tsx) | Routes, active course, and language context. |
| [Features](../frontend/src/features/) | Page state and interactions. Reuse [UI components](../frontend/src/shared/ui/) and [typed API clients](../frontend/src/shared/api/) across features. |
| [API](../backend/app/api/) and [contracts](../backend/app/contracts/) | HTTP and WebSocket handling, validation, dependency injection, and error mapping. |
| [Services](../backend/app/services/) | Course boundaries, business decisions, state changes, and transaction ownership. |
| [Persistence](../backend/app/persistence/) | SQLAlchemy models, sessions, and reusable batch queries. |
| [Integrations](../backend/app/integrations/) | Read-only Canvas requests, model CLIs, and local speaker processing. |

Dependencies flow from API handlers to services, then to persistence and integrations. Services can run simple queries directly. Keep FastAPI imports and protocol details out of the service layer.

## How a lesson becomes a map

1. **Collect sources.** Canvas sync and manual uploads create materials with individually addressable passages. A passage keeps its source location. Resyncs must preserve student decisions, attempts, and evidence links.
2. **Capture classroom context.** The [class schedule](../backend/app/services/class_schedule.py) combines course data, saved plans, and notices. Classroom discussion can use a prepared brief, recent turns, and an optional screenshot. The [recap service](../backend/app/services/class_recap.py) checks timestamps and slide references against the session. Students choose highlights and whether to include the full transcript in a saved source.
3. **Preview a map.** [Map generation](../backend/app/services/map_generation.py) loads the selected course’s transcript passages, document excerpts, and available grading criteria. It releases the database transaction before calling the selected CLI. The service checks returned IDs and quotations against the input. A preview stays separate from the active graph until accepted.
4. **Keep evidence distinct from study advice.** AI suggestions start unverified. A professor’s exam mention, a concept’s teaching priority, its learning difficulty, and the student’s chosen exam scope are separate decisions. Applying a guide must preserve explicit scope and previous evidence.
5. **Review across weeks.** The [graph service](../backend/app/services/graph.py) returns groups, concepts, relations, and ordered routes. Saved lesson reviews take precedence over inferred weeks for the same date. Review links connect lesson and overview concepts separately from subject relationships. [Knowledge](../frontend/src/features/knowledge/) renders these records and loads detail on demand. Study, Practice, and Exam Prep reuse the same concept IDs.

## Database checks

- Scope every read and write to a course or a verified parent. Test cross-course access and missing sources.
- Bound lists and use deterministic ordering. Project only the required columns. Batch related rows and avoid per-item SQL, including during serialization.
- Count SQL statements through the full response with 10 and 100 records in the same page or batch. Inspect rows, loops, and buffers with `EXPLAIN (ANALYZE, BUFFERS)` on representative data. Use an isolated database for write plans.
- Keep transactions short. Release them before network calls, CLI execution, file parsing, or transcription. Recheck that inputs are still current before committing results.
- Use [Alembic migrations](../backend/alembic/versions/) for schema and index changes. Verify both upgrades and fresh installs. Keep tests on a separate PostgreSQL database.

## Boundaries and verification

Keep credentials in backend [settings](../backend/app/core/config.py). The browser receives availability information. Confirm model requests explicitly and treat uploaded text, images, and model output as untrusted. Transcription runs locally. Selected text or images can leave the device through a model provider.

See [setup and tests](../README.md#development), the [backend suite](../backend/tests/), and [browser checks](../qa/). The study workflow checks use a synthetic lesson in an isolated database. They require no student files, Canvas account, or model calls.
