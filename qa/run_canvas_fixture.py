"""Explicit browser QA fixture. Uses saidtwice_test and never contacts real Canvas."""

from pathlib import Path
import sys

import httpx
import uvicorn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import settings  # noqa: E402

assert settings.test_database_url and settings.test_database_url.endswith("/saidtwice_test")
settings.database_url = settings.test_database_url
settings.canvas_base_url = "https://canvas.test"
settings.canvas_token = "TEST_FIXTURE_ONLY"

from app.api.canvas import get_canvas  # noqa: E402
from app.integrations.canvas_client import CanvasClient  # noqa: E402
from app.main import app  # noqa: E402


def fixture(request: httpx.Request) -> httpx.Response:
    if request.url.host == "files.test":
        assert "authorization" not in request.headers
        return httpx.Response(200, content=b"Reliability means consistent results.\n\nValidity means measuring the intended construct.")
    path = request.url.path
    if path == "/api/v1/courses":
        return httpx.Response(200, json=[{"id": 501, "name": "TEST FIXTURE — Research Methods", "course_code": "TEST-CANVAS"}])
    if path == "/api/v1/courses/501/modules":
        return httpx.Response(200, json=[
            {"id": 1, "name": "Week 1 · Readings", "position": 1, "items": [{"id": 10, "position": 1, "type": "File", "content_id": 100, "title": "Reliability reading", "html_url": "https://canvas.test/courses/501/files/100"}, {"id": 11, "position": 2, "type": "Page", "page_url": "course-overview", "title": "Course overview", "html_url": "https://canvas.test/courses/501/pages/course-overview"}]},
            {"id": 2, "name": "Week 2 · Application", "position": 2, "items": [{"id": 20, "position": 1, "type": "File", "content_id": 100, "title": "Reliability reading again", "html_url": "https://canvas.test/courses/501/files/100"}, {"id": 21, "position": 2, "type": "ExternalTool", "title": "Video — needs access", "html_url": "https://canvas.test/courses/501/external_tools/7"}]},
        ])
    if path == "/api/v1/courses/501/files":
        return httpx.Response(200, json=[{"id": 100, "display_name": "Reliability.txt", "html_url": "https://canvas.test/courses/501/files/100", "url": "https://files.test/reliability.txt", "size": 83}])
    if path == "/api/v1/courses/501/pages":
        return httpx.Response(200, json=[{"url": "course-overview", "title": "Course overview", "html_url": "https://canvas.test/courses/501/pages/course-overview", "body": "<h1>Course overview</h1><p>Distinguish reliability from validity in exam answers.</p>"}])
    if path == "/api/v1/courses/501/assignments":
        return httpx.Response(200, json=[{"id": 300, "name": "TEST FIXTURE — Method critique", "description": "<p>Critique a research design and cite the course reading.</p>", "due_at": "2027-01-05T00:00:00Z", "html_url": "https://canvas.test/courses/501/assignments/300", "points_possible": 20,
                                          "rubric": [{"description": "Course reasoning", "long_description": "Connect the design choice to validity.", "points": 10,
                                                      "ratings": [{"description": "Clear evidence", "points": 10}]}]}])
    if path == "/api/v1/courses/501/quizzes":
        return httpx.Response(200, json=[{"id": 300, "title": "TEST FIXTURE — Canvas final quiz",
                                         "due_at": "2027-01-18T09:00:00Z",
                                         "html_url": "https://canvas.test/courses/501/quizzes/300"}])
    if path == "/api/v1/courses/501/discussion_topics":
        return httpx.Response(200, json=[])
    if path == "/api/v1/courses/501":
        return httpx.Response(200, json={"id": 501, "syllabus_body": "<p>TEST FIXTURE — Syllabus text.</p>", "html_url": "https://canvas.test/courses/501/assignments/syllabus"})
    return httpx.Response(404)


def fixture_canvas():
    with CanvasClient("https://canvas.test", "TEST_FIXTURE_ONLY", transport=httpx.MockTransport(fixture)) as canvas:
        yield canvas


app.dependency_overrides[get_canvas] = fixture_canvas

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")
