# CourseLens

**Build a study map around what your professor actually taught.**

CourseLens is a local study app that uses AI to turn Canvas readings, grading rubrics, and class transcripts into an interactive knowledge map. Trace an idea across weeks, see why your professor emphasized it, and try it in a new setting.

[Quick start](#run-locally) · [First map](#build-your-first-map) · [Privacy](#privacy-and-ai) · [Tests](#development)

## What should I review first?

Imagine a statistics class. Of 100 students surveyed at the library entrance, 80 want longer hours. **Can we say that 80% of all students agree?**

Here’s how **Knowledge** could turn that discussion into a review map.

| On the map | What to review and why |
| --- | --- |
| ◆ **Exam cues** | The professor named **sample proportions** for the exam. Compute 80 ÷ 100. Who does the denominator represent? |
| ○ **Core concepts** | The professor kept asking who the survey missed. Would a larger sample at the same entrance fix **selection bias**? |
| • **Supporting** | The class briefly covered **weighting**. Work through a weighted estimate. What if one group is missing entirely? |

The 80% describes **respondents**. Even 1,000 interviews at the same entrance would miss students who never visit.

**Priority and difficulty are separate.** A simple calculation can be on the exam. A supporting idea like weighting may need a step-by-step example. The model considers the instructor’s explanations, questions, and feedback without a fixed quota for each level.

Select a concept to highlight its connections and open its study guide beside the map. Use **Sources** to check the passage or transcript behind a recommendation. An exam cue points to an explicit mention. Only your instructor can confirm the exam scope.

## From Monday’s reading to the final

- **Before class** — Check **Materials → This week** for readings, discussions, and due dates. For a larger assignment, use **Find references** to gather related material across modules. The ZIP bundles instructions, the available rubric, and saved files. Open `Start here.html` for the index and online links.
- **In class** — Pick a session in **Live Classroom** and prepare a brief once. Paste a question or slide screenshot and include recent transcript lines when useful. Choose **No microphone** to participate without capturing audio.
- **After class** — Choose **Summarize** to rank highlights from one to three stars. Select the ones to revisit and choose **Save as map source**. You can include the full transcript.
- **Before the exam** — Switch between available weeks and the course map. Follow a reasoning path with **Review by question**. Check evidence in **Professor Lens**, set the scope in **Exam Prep**, and test yourself in **Practice**.

**Settings → Language** supports English, English + 中文, and 中文. Changing languages uses saved text and keeps original sources intact.

## Run locally

CourseLens is a single-user app. These commands use Windows PowerShell, Python 3.12, Node.js 22.12+ with npm, and Docker Compose for PostgreSQL 16. Start in the repository root.

### 1. Configure the database

Copy the [environment template](.env.example) if you don’t already have a local configuration.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

In `.env`, replace all three password placeholders with the same unique, URL-safe password. Keep the application and test database names distinct. You can leave Canvas and AI disabled.

### 2. Start the API

```powershell
docker compose up -d --wait
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".\backend[test]"
Push-Location backend
..\.venv\Scripts\python.exe -m alembic upgrade head
Pop-Location
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

### 3. Start the web app

Open a second PowerShell window in the repository root.

```powershell
Set-Location frontend
npm ci
npm run dev -- --host 127.0.0.1
```

Open [CourseLens](http://127.0.0.1:5173/) or check [API health](http://127.0.0.1:8000/health). If port 8000 is busy, change the API port and set `CYP_DEV_API_PORT` to the same value in `frontend/.env.development.local`. Restart Vite.

**Try it without an account.** Choose **Courses → Add manual course**, create a course, then choose **Materials → Upload files**. Add a PDF or a plain-text reading and find it under **All materials**.

## Build your first map

1. **Choose a lesson.** Start with a reading, lecture notes, or a saved recap from the same course.
2. **Enable a provider.** Sign in to Codex CLI or Claude Code on the same machine. Set `STUDY_CLI_ENABLED=true` in `.env` and restart the API. **Settings → Local AI tools** checks whether the command is installed.
3. **Preview the map.** Open **Knowledge → Generate map**, choose sources and a provider, then select **Generate preview**. Review the concepts, examples, reasoning routes, and any gaps before choosing **Add to Knowledge**.
4. **Test the idea.** Try a practice question in a new setting. Move the library survey to a campus gym. Who might be missing now?

**Using Canvas?** Set `CANVAS_BASE_URL` to your school’s HTTPS origin and `CANVAS_TOKEN` to your token in `.env`. Restart the API, open **Settings → Test read-only connection**, preview a course, add it locally, and choose **Sync sources**.

## Privacy and AI

Canvas access is read-only. Write in your preferred editor, then discuss or submit in Canvas. CourseLens stores course data in local PostgreSQL and original files under `data/`. Keep your `.env` private.

**AI is optional and off by default.** A CLI runs on your computer, but an approved request can send course content to OpenAI or Anthropic and consume account quota. Check the request and your course rules before sharing anything.

- `STUDY_CLI_ENABLED=true` enables maps, schedule previews, class briefs, discussion support, and recaps.
- `CODEX_REFERENCES_ENABLED=true` enables assignment reference search through Codex CLI signed in with ChatGPT.
- `CLOUD_LLM_ENABLED=true` enables broader features such as category suggestions. The two settings above inherit this value when omitted.

**Classroom audio.** Get permission before transcribing. The local API transcribes microphone audio. Speaker labels are estimates. Discussion requests can include screenshots. Recaps use the full available transcript and selected screenshot text, with no audio or original images. If a recap exceeds the request limit, use a shorter session or select fewer slides.

**Map coverage.** The model receives selected saved classroom transcripts in full, excerpts from other documents, and available Canvas grading criteria. If the transcripts exceed the request limit, select fewer classes. Check sources before relying on a generated explanation.

### Optional local captions

From the repository root, install the transcription dependencies and download the speaker model. The first transcription may also download the configured Whisper model.

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".\backend[asr-feasibility]"
.\.venv\Scripts\python.exe qa\download_speaker_model.py
```

Restart the API after installation. The speaker model lives in `data/models/`.

## Development

[Architecture](docs/ARCHITECTURE.md) · [React and TypeScript frontend](frontend/src/) · [FastAPI backend](backend/app/) · [Alembic migrations](backend/alembic/versions/) · [Browser checks](qa/)

Run from the repository root with PostgreSQL running. **Use an isolated `cyp_test` database.** The tests clear tables in `TEST_DATABASE_URL`. Never point it at your course database.

```powershell
.\.venv\Scripts\python.exe backend\scripts\init_test_db.py
Push-Location backend
..\.venv\Scripts\python.exe -m pytest -q
Pop-Location
Push-Location frontend
npm run build
Pop-Location
```
