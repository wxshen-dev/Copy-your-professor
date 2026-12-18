from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.persistence.database import get_db
from app.main import app
from app.persistence.models import Course


def clear_test_data(connection) -> None:
    for table in ("concept_reference", "study_plan_item", "study_plan", "exam_topic_revision", "exam_topic", "mock_exam_run", "assignment_draft_version", "assignment_source", "assignment_requirement", "discussion_question", "transcript_segment", "lecture_session", "relation_evidence", "candidate_change", "professor_signal", "evidence_record", "practice_attempt", "practice_question", "route_step", "reasoning_route", "knowledge_relation", "module_item", "course_module", "canvas_resource", "sync_run", "assessment_event", "canvas_link", "study_task", "knowledge_point", "concept_group", "source_passage", "processing_run", "material", "course"):
        connection.execute(text(f"DELETE FROM {table}"))


@pytest.fixture
def database() -> Generator[tuple[object, sessionmaker], None, None]:
    assert settings.test_database_url and settings.test_database_url.endswith(("/saidtwice_test", "/saidtwice_test_speaker"))
    engine = create_engine(settings.test_database_url)
    with engine.begin() as connection:
        clear_test_data(connection)
    yield engine, sessionmaker(engine, expire_on_commit=False)
    with engine.begin() as connection:
        clear_test_data(connection)
    engine.dispose()


@pytest.fixture
def client(database: tuple[object, sessionmaker]) -> Generator[TestClient, None, None]:
    _, sessions = database

    def test_db() -> Generator[Session, None, None]:
        with sessions() as session:
            yield session

    app.dependency_overrides[get_db] = test_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_course_create_reload_and_validation(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/courses").json()["total"] == 0
    created = client.post("/courses", json={"code": " TEST101 ", "name": "  Research Methods  ", "term": "Fall"})
    assert created.status_code == 201
    course_id = created.json()["id"]
    assert created.json()["code"] == "TEST101"
    assert client.get(f"/courses/{course_id}").json()["name"] == "Research Methods"
    assert client.get("/courses").json()["items"][0]["id"] == course_id
    assert client.post("/courses", json={"name": "   "}).status_code == 422
    assert client.get("/courses/999999").status_code == 404


def test_settings_persist_and_provider_is_honest(client: TestClient) -> None:
    saved = client.put("/settings", json={"tutor_language": "en", "practice_language": "en", "daily_budget_minutes": 75, "classroom_mode": "off"})
    assert saved.status_code == 200
    assert client.get("/settings").json()["daily_budget_minutes"] == 75
    assert client.put("/settings", json={"tutor_language": "xx"}).status_code == 422
    provider = client.post("/settings/providers/test", json={"provider": "codex_cli"})
    assert provider.status_code == 200
    assert provider.json()["inference_verified"] is False


def test_course_picker_hides_only_marked_fixtures_before_pagination(client: TestClient) -> None:
    for name, term in [("TEST FIXTURE design", None), ("Studio", "Verification only"),
                       ("TEST FIXTURE — smoke", "Verification only")]:
        created = client.post("/courses", json={"name": name, "term": term}).json()
    assert client.get(f"/courses/{created['id']}").status_code == 200
    pages = [client.get(f"/courses?limit=1&offset={n}").json() for n in range(2)]
    assert [p["total"] for p in pages] == [2, 2]
    assert [p["items"][0]["name"] for p in pages] == ["Studio", "TEST FIXTURE design"]


def test_course_list_has_fixed_query_count(client: TestClient, database: tuple[object, sessionmaker]) -> None:
    engine, sessions = database
    with sessions() as session:
        session.add_all(Course(code=f"C{i}", name=f"Course {i}") for i in range(10))
        session.commit()

    statements: list[str] = []

    def count_sql(_conn, _cursor, statement, _parameters, _context, _executemany) -> None:
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", count_sql)
    try:
        first = client.get("/courses?limit=100")
        first_count = len(statements)
        assert first.status_code == 200 and first.json()["total"] == 10
        statements.clear()
        with sessions() as session:
            session.add_all(Course(code=f"C{i}", name=f"Course {i}") for i in range(10, 100))
            session.commit()
        statements.clear()
        second = client.get("/courses?limit=100")
        second_count = len(statements)
        assert second.status_code == 200 and second.json()["total"] == 100
        assert len(second.json()["items"]) == 100
        assert (first_count, second_count) == (2, 2)
    finally:
        event.remove(engine, "before_cursor_execute", count_sql)


def test_display_preference_preserves_other_settings(client):
    previous = client.get("/settings").json()
    for language in ("zh", "bilingual", "en"):
        response = client.patch("/settings", json={"display_language": language})
        assert response.status_code == 200
        assert client.get("/settings").json() == {**previous, "display_language": language}
    assert client.patch("/settings", json={"display_language": "other"}).status_code == 422
