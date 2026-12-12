# Phase 0 implementation record

**Status: PASS for the Phase 0 foundation and authorized synthetic technical feasibility gate.** The local base works. A local provider and synthetic ASR-to-provider chain were measured, including capture of synthetic playback through the USB microphone after explicit user permission. An unguided bilingual response made a terminology error; clearly labeled, source-grounded fixture responses were correct. Real classroom performance remains unverified and belongs to Phase 4.

## Implemented

- Local PostgreSQL 16 Compose service, private `.env`, FastAPI / SQLAlchemy / Alembic initial migration, `course` and non-sensitive `local_setting` tables.
- Real `GET /health`, `GET/POST /courses`, `GET /courses/{id}`, `GET/PUT /settings`. Provider check only locates the executable and returns `inference_verified: false`; it does not call a model.
- React + TypeScript + Vite shell, design tokens, responsive navigation, Courses creation/selection, Overview empty course, Today empty task/evidence states, Settings persistence and honest unavailable Canvas/STT states. Deferred functions are visibly disabled rather than pretending to work.
- Screenshot mapping of all supplied reference states in `IMPLEMENTATION_PLAN.md` and `FRONTEND_ACCEPTANCE.md`. `ui-reference/README.md` and all 38 PNGs were reviewed. The supplied HTML prototype remains the interaction source; direct browser operation of the local prototype was denied by browser policy and was not claimed.

## Tests and observed results

- `backend`: `pytest -q` → 3 passed against isolated PostgreSQL `cyp_test`; covers health, empty/error cases, course create/read, settings persistence, provider honesty, and course list SQL count. `GET /courses?limit=100` executed **2 SQL statements for 10 rows and 2 for 100 rows** across full request serialization.
- `frontend`: `npm run build` → TypeScript and Vite build passed.
- Browser at 1440×900: operated Today, Courses empty state, course form, Overview, Settings. Created **`TEST FIXTURE — Phase 0`** (`TEST0`) in the local application database; reloaded and confirmed course selection/card persisted. Changed daily study budget to 75 minutes, reloaded Settings, confirmed persisted. Provider availability correctly reported executable presence without claiming inference. Dialog Escape key was tested, found missing, implemented, and retested successfully. Browser console errors/warnings: none observed.
- Browser at 1024×768 and 390×844: viewed Today, Courses, Overview, and Settings and compared the relevant Phase 0 states to `13a_today_1024.png` and `14a_today_390.png`. The first mobile pass hid deferred navigation and left too much group spacing; revised nav to retain all designed entries and compact their wrapping, then rechecked. The first 1024 Today pass kept both lower cards side by side; revised to stack them, matching the reference. `document.documentElement.scrollWidth` was 1009 at 1024, 375 or 390 at 390 (no page-level horizontal overflow). Visual check also used `01_today.png`, `02_courses.png`, `12_settings.png`. Browser screenshots were emitted and inspected during this session; they were not saved as project files. Reference states are populated samples, so equivalent populated screen comparisons remain deferred to their feature phases.
- Restarted the PostgreSQL container and re-read the running API: course count remained 1, the named fixture remained, and the daily budget remained 75 minutes.
- Representative isolated read-only `EXPLAIN (ANALYZE, BUFFERS)` with 100 transactional test rows: course list 100 actual rows, 1 scan, 32 kB sort, 7 shared buffer hits, 0.093 ms execution; count 100 actual rows, 1 scan, 1 buffer hit, 0.017 ms. Transaction rolled back. The small-table sequential scan is appropriate; no tuning claim for larger datasets.

## Synthetic ASR feasibility, not a classroom validation

- Device inventory: USB CAMERA microphone present, NVIDIA RTX 4060 8 GB. Neither real microphone capture nor real classroom audio was used.
- Sample: locally synthesized 4.69 second WAV, “What is the difference between reliability and validity in a research study?” Stored only under ignored `data/qa/`. No private course content or audio was sent to a model.
- `faster-whisper 1.2.1`, `tiny.en`, CPU int8: cold model load 0.60 s after download/cache; complete transcription 0.19 s. With a loaded model, 2.00 s chunk 0.157 s, 3.50 s chunk 0.155 s, and full 4.69 s chunk 0.157 s. Partial text was unstable at chunk boundaries; final text matched the synthesized sentence. These are processing times after audio is available, not microphone-to-answer latency.
- First installation selected PyAV 19.0.2 and decoding failed on `metadata_errors`. Pinning `av>=18,<19` installed 18.1.1 and resolved it. Track the [upstream compatibility issue](https://github.com/SYSTRAN/faster-whisper/issues/1589) before formal ASR integration.
- The measured feasibility dependencies are reproducible through `pip install -e ".\backend[asr-feasibility]"`; this optional extra is not loaded by the Phase 0 API.
- **Not verified at this ASR-only checkpoint:** live microphone permission/capture, noise and speaker changes, chunk transport, speech endpointing, provider response, first usable answer latency, classroom recording permission. The next section reports a separate local provider response. Codex/Claude executable presence is not provider authorization or a real inference test.

## Local provider feasibility through the official client

- Used the official `ollama` Python client 0.6.5 against a temporary localhost-only Ollama Docker container. The fixture question was the synthetic ASR sentence above; no private course text was sent. The container was stopped after testing. The local models were `qwen2.5:0.5b` and `qwen2.5:1.5b`; this is a feasibility setup, not the selected production provider or a paid-model call.
- 0.5B model, real structured JSON response: first output 0.709 s, complete 1.832 s. It gave an imprecise validity definition; **failed content quality**.
- 1.5B model, real structured JSON response: first output 1.838 s, complete 4.922 s. English distinction was better. A combined warm path (`qa/phase0_feasibility.py`) measured final ASR 0.322 s, first model output 0.667 s after final audio became available, and complete structured output 3.398 s after final audio. These figures exclude the 4.69 s utterance and microphone capture.
- The combined response used the correct English distinction but translated `validity` as `信度` in part of the Chinese explanation. **Failed bilingual terminology acceptance.** Do not show this as a trustworthy professor-specific answer. The model correctly labeled its evidence status `general_knowledge_only`, but that label alone cannot cure the content error.
- Re-tested with a **clearly labeled synthetic source note** defining reliability/信度 and validity/效度. The official client returned a correct, concise bilingual answer with `evidence_status: fixture_source`: first output 1.605 s, complete 3.567 s. This is a narrow fixture success; it does not erase the unguided failure or establish reliability on real course content.
- Re-ran the reproducible combined script with that labeled note and an already loaded local model: final ASR 0.157 s, first output 0.331 s and complete structured answer 2.484 s after the final WAV became available. These are warm local timings, not a live classroom measurement. The test container was stopped afterward.
- This trial uses the official native client and Pydantic schema; no hand-written HTTP model client or formal `llm.py` has been created. Future production `llm.py` must use the selected Provider's official SDK/API as required by the user.

## Authorized USB microphone playback capture

- The user explicitly permitted a short local recording. Played the 4.69 s synthetic question through the Realtek speakers and captured it with `Microphone (USB CAMERA)` using `sounddevice 0.5.6`. Recording length 6.19 s, peak 0.0165, RMS 0.0011; WAV stored in ignored `data/qa/microphone_phase0.wav`. No private recording was imported or sent off-device.
- Local `tiny.en` ASR recognized the entire question from the low-level microphone capture in 0.193 s after recording. Feeding its first 2 seconds separately produced partial text “What is the difference between”; the full recording produced the correct final question.
- `qa/phase0_feasibility.py --microphone-audio` used the official Ollama client and labeled fixture note: partial processing 0.161 s, final ASR 0.160 s, first streamed output 1.885 s and **complete usable structured bilingual answer 3.587 s after the final recording was available**. English and Chinese terminology matched the fixture; evidence status was `fixture_source`. The local container was stopped after testing.
- This was a sequential proof of capture → partial/final ASR → structured response. Concurrent streaming during recording, speaker/noise variation, actual classroom consent, and any external Provider remain **unverified**, not silently counted as passed.

## Completion gate and next work

Phase 0 completion conditions met for the local course/settings foundation, browser shell checks, PostgreSQL regression and synthetic technical chain. Proceed to Phase 1. Ungrounded small-model answers need stronger quality checks before any production use. Real Canvas, paid model, private classroom recording and course-material processing require separate explicit authorization under the user's instructions. Phases 1–8 are **not implemented at this record's close**.
