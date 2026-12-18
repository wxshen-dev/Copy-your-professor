"""Canvas protocol fixtures only; no school account or token is contacted."""

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.api.canvas import get_canvas
from app.integrations.canvas_client import CanvasClient, CanvasError
from app.core.config import settings
from app.persistence.database import get_db
from app.main import app
from app.persistence.models import AssessmentEvent, CanvasResource, Course, CourseModule, Material, ModuleItem, SourcePassage
from test_phase0 import clear_test_data


def test_canvas_link_pagination_and_module_fallback() -> None:
    requested: list[str] = []

    def fixture(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.headers["Authorization"] == "Bearer FIXTURE_TOKEN"
        requested.append(str(request.url))
        path = request.url.path
        if path == "/api/v1/courses":
            if request.url.params.get("opaque") == "second":
                return httpx.Response(200, json=[{"id": 20, "name": "Second course"}])
            return httpx.Response(200, headers={"Link": '<https://canvas.test/api/v1/courses?opaque=second>; rel="next"'}, json=[{"id": 10, "name": "First course"}])
        if path == "/api/v1/courses/10/modules":
            return httpx.Response(200, json=[
                {"id": 1, "name": "Week 1", "position": 1, "items": [{"id": 100, "type": "File", "content_id": 900, "title": "Reading"}]},
                {"id": 2, "name": "Week 2", "position": 2, "items": None},
            ])
        if path == "/api/v1/courses/10/modules/2/items":
            return httpx.Response(200, json=[{"id": 200, "type": "ExternalTool", "title": "Studio video"}])
        return httpx.Response(404)

    with CanvasClient("https://canvas.test", "FIXTURE_TOKEN", transport=httpx.MockTransport(fixture)) as canvas:
        courses = canvas.courses()
        modules = canvas.preview_modules(10)
    assert [course["id"] for course in courses] == [10, 20]
    assert [module["name"] for module in modules] == ["Week 1", "Week 2"]
    assert modules[1]["items"][0]["type"] == "ExternalTool"
    assert "opaque=second" in requested[1]
    assert "enrollment_type=student" not in requested[1]
    assert len(requested) == 4


def test_canvas_rejects_cross_origin_link_and_http_origin() -> None:
    def malicious(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, headers={"Link": '<https://other.example/api/v1/courses>; rel="next"'}, json=[])

    with pytest.raises(ValueError):
        CanvasClient("http://canvas.test", "fixture")
    with CanvasClient("https://canvas.test", "fixture", transport=httpx.MockTransport(malicious)) as canvas:
        with pytest.raises(CanvasError, match="pagination URL"):
            canvas.courses()


def test_canvas_permission_failure_is_reported_without_token() -> None:
    def denied(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"errors": [{"message": "forbidden"}]})

    with CanvasClient("https://canvas.test", "secret", transport=httpx.MockTransport(denied)) as canvas:
        with pytest.raises(CanvasError, match="HTTP 403") as result:
            canvas.preview_modules(10)
    assert "secret" not in str(result.value)


def test_canvas_preview_api_uses_fixture_and_missing_config_is_honest(monkeypatch) -> None:
    monkeypatch.setattr(settings, "canvas_base_url", None)
    monkeypatch.setattr(settings, "canvas_token", None)
    with TestClient(app) as client:
        assert client.get("/canvas/status").json()["configured"] is False
        assert client.get("/canvas/courses").status_code == 503

    def fixture(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/courses":
            return httpx.Response(200, json=[{"id": 10, "name": "Fixture course", "course_code": "FIX10"}])
        if request.url.path == "/api/v1/courses/10/modules":
            return httpx.Response(200, json=[{"id": 1, "name": "Week 1", "position": 1, "items": []}])
        return httpx.Response(404)

    def fixture_canvas():
        with CanvasClient("https://canvas.test", "FIXTURE_TOKEN", transport=httpx.MockTransport(fixture)) as canvas:
            yield canvas

    app.dependency_overrides[get_canvas] = fixture_canvas
    try:
        with TestClient(app) as client:
            assert client.post("/canvas/test").json() == {"connected": True, "accessible_course_count": 1, "scope": "student_read_only", "items": [{"id": 10, "name": "Fixture course", "course_code": "FIX10"}]}
            assert client.get("/canvas/courses").json()["items"][0]["course_code"] == "FIX10"
            assert client.get("/canvas/courses/10/preview").json()["modules"][0]["name"] == "Week 1"
    finally:
        app.dependency_overrides.pop(get_canvas, None)


def test_canvas_metadata_sync_is_idempotent_and_preserves_module_references() -> None:
    assert settings.test_database_url and settings.test_database_url.endswith(("/saidtwice_test", "/saidtwice_test_speaker"))
    engine = create_engine(settings.test_database_url)
    with engine.begin() as connection:
        clear_test_data(connection)
    sessions = sessionmaker(engine, expire_on_commit=False)
    file_body = [b"Reliability is repeated consistency.\n\nValidity is measuring the intended construct."]

    def fixture(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if request.url.host == "files.test":
            assert "Authorization" not in request.headers
            return httpx.Response(200, content=file_body[0])
        if path == "/api/v1/courses":
            assert "term" in request.url.params.get_list("include[]")
            return httpx.Response(200, json=[{"id": 10, "name": "Fixture Research Methods", "course_code": "FIX10",
                                              "term": {"name": "Spring 2027"}}])
        if path == "/api/v1/courses/10/modules":
            return httpx.Response(200, json=[
                {"id": 1, "name": "Week 1", "position": 1, "items": [{"id": 101, "position": 1, "type": "File", "content_id": 900, "title": "Reading", "html_url": "https://canvas.test/courses/10/files/900"}]},
                {"id": 2, "name": "Week 2", "position": 2, "items": [{"id": 201, "position": 1, "type": "File", "content_id": 900, "title": "Reading again", "html_url": "https://canvas.test/courses/10/files/900"}, {"id": 202, "position": 2, "type": "ExternalTool", "title": "Studio video", "html_url": "https://canvas.test/courses/10/external_tools/7"}]},
            ])
        if path == "/api/v1/courses/10/files":
            return httpx.Response(200, json=[{"id": 900, "display_name": "Reading.txt", "html_url": "https://canvas.test/courses/10/files/900", "url": "https://files.test/reading.txt"}])
        if path == "/api/v1/courses/10/pages":
            return httpx.Response(403, json={"errors": [{"message": "locked"}]})
        if path == "/api/v1/courses/10/assignments":
            return httpx.Response(200, json=[{"id": 500, "name": "Essay", "due_at": "2027-01-05T00:00:00Z", "points_possible": 20,
                                              "rubric": [{"description": "Course reasoning", "long_description": "Use assigned evidence.", "points": 10,
                                                          "ratings": [{"description": "Strong", "points": 10}]}]}])
        if path == "/api/v1/courses/10/quizzes":
            return httpx.Response(200, json=[{"id": 500, "title": "Final quiz", "due_at": "2027-01-18T00:00:00Z",
                                             "html_url": "https://canvas.test/courses/10/quizzes/500"}])
        if path == "/api/v1/courses/10/discussion_topics":
            return httpx.Response(200, json=[])
        if path == "/api/v1/courses/10":
            return httpx.Response(200, json={"id": 10, "syllabus_body": "<p>Read the syllabus.</p>"})
        return httpx.Response(404)

    def fixture_canvas():
        with CanvasClient("https://canvas.test", "FIXTURE_TOKEN", transport=httpx.MockTransport(fixture)) as canvas:
            yield canvas

    def test_db():
        with sessions() as session:
            yield session

    app.dependency_overrides[get_canvas] = fixture_canvas
    app.dependency_overrides[get_db] = test_db
    try:
        with TestClient(app) as client:
            imported = client.post("/canvas/courses/10/import")
            assert imported.status_code == 200 and imported.json()["created"] is True
            course_id = imported.json()["course_id"]
            assert client.get(f"/courses/{course_id}").json()["term"] == "Spring 2027"
            assert client.post("/canvas/courses/10/import").json() == {"course_id": course_id, "created": False}
            first = client.post(f"/canvas/courses/{course_id}/sync")
            assert first.status_code == 200, first.text
            assert first.json()["status"] == "partial" and first.json()["resource_count"] == 5 and first.json()["attention_count"] == 1
            assert "pages" in first.json()["errors"][0]
            summary = client.get(f"/canvas/courses/{course_id}/summary").json()
            assert "HTTP 403" in summary["last_sync"]["error"]
            metadata = client.get(f"/canvas/courses/{course_id}/resources?metadata_only=true").json()
            assert metadata["total"] == 3 and all(item["material_id"] is None for item in metadata["items"])
            matches = client.get(f"/courses/{course_id}/materials", params={"search": "Week 2", "limit": 1}).json()
            assert matches["total"] == 1
            reading = matches["items"][0]
            assert reading["canvas_modules"] == ["Week 1", "Week 2"]
            assert reading["canvas_url"] == "https://canvas.test/courses/10/files/900"
            detail = client.get(f"/courses/{course_id}/materials/{reading['id']}").json()
            assert detail["canvas_url"] == reading["canvas_url"] and detail["origin"] == "canvas"
            imported_exams = client.get(f"/courses/{course_id}/assessments").json()
            assert imported_exams["total"] == 1
            quiz_exam = imported_exams["items"][0]
            assert quiz_exam["origin"] == "canvas_quiz" and quiz_exam["title"] == "Final quiz"
            assert quiz_exam["html_url"] == "https://canvas.test/courses/10/quizzes/500"
            with sessions() as session:
                origins = set(session.scalars(select(AssessmentEvent.origin).where(AssessmentEvent.course_id == course_id)).all())
                assert origins == {"canvas_assignment", "canvas_quiz"}
                rubric = session.scalar(select(AssessmentEvent.canvas_rubric).where(
                    AssessmentEvent.course_id == course_id, AssessmentEvent.origin == "canvas_assignment",
                    AssessmentEvent.external_id == 500,
                ))
            assert rubric[0]["description"] == "Course reasoning"
            assert rubric[0]["ratings"][0]["points"] == 10
            assert client.patch(f"/courses/{course_id}/assessments/{quiz_exam['id']}", json={"title": "Overwrite Canvas"}).status_code == 422
            assert client.patch(f"/courses/{course_id}/assessments/{quiz_exam['id']}", json={"scope_note": "Student rule note"}).status_code == 200
            with sessions() as session:
                syllabus = session.scalar(select(CanvasResource).where(CanvasResource.course_id == course_id, CanvasResource.resource_type == "syllabus"))
                assert syllabus is not None and syllabus.status == "ready" and syllabus.material_id is not None
                passage = session.scalar(select(SourcePassage).where(SourcePassage.material_id == syllabus.material_id))
                assert passage is not None and passage.locator_kind == "html_block" and passage.text == "Read the syllabus."
                passage_id = passage.id
                material_id = syllabus.material_id
                file_resource = session.scalar(select(CanvasResource).where(CanvasResource.course_id == course_id, CanvasResource.resource_type == "files"))
                file_material_id = file_resource.material_id
                file_passage_id = session.scalar(select(SourcePassage.id).where(SourcePassage.material_id == file_material_id).order_by(SourcePassage.locator_index))
            concept = client.post(f"/courses/{course_id}/concepts", json={"title": "Syllabus rule", "summary": "Read the syllabus", "source_passage_id": passage_id})
            assert concept.status_code == 201
            assert client.post(f"/courses/{course_id}/attempts", json={"concept_id": concept.json()["id"], "answer_text": "I should read it.", "self_rating": "partial"}).status_code == 201
            file_concept = client.post(f"/courses/{course_id}/concepts", json={"title": "Reliability", "summary": "Consistency", "source_passage_id": file_passage_id})
            assert file_concept.status_code == 201
            assert client.post(f"/courses/{course_id}/attempts", json={"concept_id": file_concept.json()["id"], "answer_text": "Repeated consistency", "self_rating": "partial"}).status_code == 201
            second = client.post(f"/canvas/courses/{course_id}/sync/{first.json()['run_id']}/retry")
            assert second.status_code == 200 and second.json()["resource_count"] == 5
            assert client.get(f"/courses/{course_id}/assessments").json()["items"][0]["scope_note"] == "Student rule note"
            assert client.get(f"/canvas/courses/{course_id}/sync/{second.json()['run_id']}").json()["status"] == "partial"
            assert client.get(f"/courses/{course_id}/concepts/{concept.json()['id']}").json()["source_passage_id"] == passage_id
            assert client.get(f"/courses/{course_id}/attempts?concept_id={concept.json()['id']}").json()["total"] == 1
            file_body[0] = b"Reliability remains consistent across repeated trials. This is a revised course file."
            third = client.post(f"/canvas/courses/{course_id}/sync")
            assert third.status_code == 200, third.text
            assert client.get(f"/courses/{course_id}/materials").json()["total"] == 2
            assert client.get(f"/courses/{course_id}/materials/{file_material_id}").json()["is_current"] is False
            assert client.get(f"/courses/{course_id}/concepts/{file_concept.json()['id']}").json()["source_passage_id"] == file_passage_id
            assert client.get(f"/courses/{course_id}/attempts?concept_id={file_concept.json()['id']}").json()["total"] == 1
            resources = client.get(f"/canvas/courses/{course_id}/resources")
            assert resources.status_code == 200, resources.text
            reading = next(item for item in resources.json()["items"] if item["title"] == "Reading.txt")
            assert set(reading["modules"]) == {"Week 1", "Week 2"}
            module_page = client.get(f"/canvas/courses/{course_id}/modules").json()
            assert [item["title"] for item in module_page["items"]] == ["Week 1", "Week 2"]
            week_two = client.get(f"/canvas/courses/{course_id}/modules/{module_page['items'][1]['id']}/items").json()["items"]
            assert [item["title"] for item in week_two] == ["Reading again", "Studio video"]
            assert week_two[1]["status"] == "needs_access" and week_two[1]["material_id"] is None
        with sessions() as session:
            assert session.scalar(select(func.count(CourseModule.id))) == 2
            assert session.scalar(select(func.count(ModuleItem.id))) == 3
            assert session.scalar(select(func.count(CanvasResource.id))) == 5
            assert session.scalar(select(func.count(Material.id))) == 3
            assert session.get(CanvasResource, syllabus.id).material_id == material_id
            rows = session.execute(select(ModuleItem.canvas_resource_id).order_by(ModuleItem.id)).scalars().all()
            assert rows[0] == rows[1] and rows[0] is not None
    finally:
        app.dependency_overrides.pop(get_canvas, None)
        app.dependency_overrides.pop(get_db, None)
        with engine.begin() as connection:
            clear_test_data(connection)
        engine.dispose()


def test_canvas_resource_list_query_count_is_fixed_for_10_and_100() -> None:
    assert settings.test_database_url and settings.test_database_url.endswith(("/saidtwice_test", "/saidtwice_test_speaker"))
    engine = create_engine(settings.test_database_url)
    with engine.begin() as connection:
        clear_test_data(connection)
    sessions = sessionmaker(engine, expire_on_commit=False)
    with sessions() as session:
        course = Course(name="Query fixture")
        session.add(course); session.flush()
        session.add_all(CanvasResource(course_id=course.id, resource_type="files", external_id=str(i), title=f"File {i}", status="discovered") for i in range(10))
        session.commit()
        course_id = course.id

    def test_db():
        with sessions() as session:
            yield session
    app.dependency_overrides[get_db] = test_db
    statements: list[str] = []
    def count_sql(_conn, _cursor, statement, _parameters, _context, _executemany) -> None:
        statements.append(statement)
    event.listen(engine, "before_cursor_execute", count_sql)
    try:
        with TestClient(app) as client:
            first = client.get(f"/canvas/courses/{course_id}/resources?limit=100")
            first_count = len(statements)
            assert first.status_code == 200 and first.json()["total"] == 10
            statements.clear()
            with sessions() as session:
                session.add_all(CanvasResource(course_id=course_id, resource_type="files", external_id=str(i), title=f"File {i}", status="discovered") for i in range(10, 100))
                session.commit()
            statements.clear()
            second = client.get(f"/canvas/courses/{course_id}/resources?limit=100")
            assert second.status_code == 200 and second.json()["total"] == 100 and len(second.json()["items"]) == 100
            assert (first_count, len(statements)) == (4, 4)
    finally:
        event.remove(engine, "before_cursor_execute", count_sql)
        app.dependency_overrides.pop(get_db, None)
        with engine.begin() as connection:
            clear_test_data(connection)
        engine.dispose()
