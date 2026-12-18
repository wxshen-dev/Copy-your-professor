from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from io import BytesIO
from sqlalchemy import create_engine, event, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.persistence.database import get_db
from app.main import app
from app.persistence.models import Course, KnowledgePoint, Material, SourcePassage, StudyTask
from test_phase0 import clear_test_data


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


def test_source_to_recall_persists_and_is_course_scoped(client: TestClient) -> None:
    first = client.post("/courses", json={"name": "Evidence Methods"}).json()["id"]
    second = client.post("/courses", json={"name": "Other course"}).json()["id"]
    material = client.post(
        f"/courses/{first}/materials/text",
        json={"title": "Course reading", "text": "Reliability is consistency.\n\nValidity is measurement of the intended construct."},
    )
    assert material.status_code == 201 and material.json()["status"] == "ready"
    material_id = material.json()["id"]
    assert client.get(f"/courses/{first}/materials/{material_id}").json()["passage_count"] == 2
    passages = client.get(f"/courses/{first}/materials/{material_id}/passages").json()["items"]
    assert [p["locator_index"] for p in passages] == [1, 2]
    assert [p["locator_kind"] for p in passages] == ["paragraph", "paragraph"]
    assert client.get(f"/courses/{second}/materials/{material_id}").status_code == 404
    assert client.get(f"/courses/{second}/passages/{passages[0]['id']}").status_code == 404
    original = client.get(f"/courses/{first}/materials/{material_id}/original")
    assert original.status_code == 200 and b"Reliability is consistency" in original.content

    concept = client.post(
        f"/courses/{first}/concepts",
        json={"title": "Reliability", "summary": "Consistency of measurement", "source_passage_id": passages[0]["id"]},
    )
    assert concept.status_code == 201
    concept_id = concept.json()["id"]
    assert concept.json()["source_text"].startswith("Reliability")
    assert client.post(f"/courses/{second}/concepts", json={"title": "Wrong", "summary": "Wrong", "source_passage_id": passages[0]["id"]}).status_code == 404
    revised = client.patch(f"/courses/{first}/concepts/{concept_id}", json={"summary": "Consistent outcomes on repeated trials"})
    assert revised.status_code == 200 and revised.json()["summary"] == "Consistent outcomes on repeated trials"
    assert client.patch(f"/courses/{first}/concepts/{concept_id}", json={"source_passage_id": 999999}).status_code == 404
    assert client.patch(f"/courses/{second}/concepts/{concept_id}", json={"title": "wrong course"}).status_code == 404
    assert client.get("/today").json()["items"][0]["concept_id"] == concept_id
    assert client.post(f"/courses/{first}/attempts", json={"concept_id": concept_id, "answer_text": "   ", "self_rating": "confident"}).status_code == 422
    attempt = client.post(
        f"/courses/{first}/attempts",
        json={"concept_id": concept_id, "answer_text": "A measure gives similar results over repeated trials.", "self_rating": "partial"},
    )
    assert attempt.status_code == 201 and attempt.json()["self_rating"] == "partial"
    assert client.get(f"/courses/{first}/attempts?concept_id={concept_id}").json()["total"] == 1
    today = client.get("/today").json()
    assert today["total"] == 0 and today["completed_recently"][0]["concept_id"] == concept_id
    assert client.get(f"/courses/{second}/concepts/{concept_id}").status_code == 404


def test_upload_failure_is_visible_and_material_list_has_fixed_query_count(client: TestClient, database: tuple[object, sessionmaker]) -> None:
    engine, sessions = database
    course_id = client.post("/courses", json={"name": "Files"}).json()["id"]
    invalid = client.post(f"/courses/{course_id}/materials", files={"file": ("bad.pdf", b"not a PDF", "application/pdf")})
    assert invalid.status_code == 201 and invalid.json()["status"] == "failed"
    assert client.get(f"/courses/{course_id}/materials?status=failed").json()["total"] == 1
    assert client.post(f"/courses/{course_id}/materials", files={"file": ("bad.exe", b"data")}).status_code == 415
    pdf = PdfWriter()
    pdf.add_blank_page(width=612, height=792)
    buffer = BytesIO()
    pdf.write(buffer)
    scanned = client.post(f"/courses/{course_id}/materials", files={"file": ("blank.pdf", buffer.getvalue(), "application/pdf")})
    assert scanned.status_code == 201 and scanned.json()["status"] == "needs_ocr"

    with sessions() as session:
        session.add_all(
            Material(course_id=course_id, title=f"Fixture reading {i}", source_kind="manual_text", status="ready", storage_path=f"query-fixture/{i}.txt", content_sha256="0" * 64, byte_size=10)
            for i in range(10)
        )
        session.commit()

    statements: list[str] = []

    def count_sql(_conn, _cursor, statement, _parameters, _context, _executemany) -> None:
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", count_sql)
    try:
        first = client.get(f"/courses/{course_id}/materials?limit=100&status=ready")
        first_count = len(statements)
        assert first.status_code == 200 and first.json()["total"] == 10 and len(first.json()["items"]) == 10
        statements.clear()
        with sessions() as session:
            session.add_all(
                Material(course_id=course_id, title=f"Fixture reading {i}", source_kind="manual_text", status="ready", storage_path=f"query-fixture/{i}.txt", content_sha256="0" * 64, byte_size=10)
                for i in range(10, 100)
            )
            session.commit()
        statements.clear()
        second = client.get(f"/courses/{course_id}/materials?limit=100&status=ready")
        second_count = len(statements)
        assert second.status_code == 200 and second.json()["total"] == 100 and len(second.json()["items"]) == 100
        assert (first_count, second_count) == (4, 4)
    finally:
        event.remove(engine, "before_cursor_execute", count_sql)


def test_today_query_count_does_not_grow_with_tasks(client: TestClient, database: tuple[object, sessionmaker]) -> None:
    engine, sessions = database
    with sessions() as session:
        course = Course(name="Tasks")
        session.add(course); session.flush()
        material = Material(course_id=course.id, title="fixture", source_kind="manual_text", status="ready", storage_path="fixture.txt", content_sha256="0" * 64, byte_size=1)
        session.add(material); session.flush()
        passage = SourcePassage(material_id=material.id, locator_kind="paragraph", locator_index=1, text="Fixture passage")
        session.add(passage); session.flush()
        for i in range(10):
            concept = KnowledgePoint(course_id=course.id, source_passage_id=passage.id, title=f"Concept {i}", summary="fixture")
            session.add(concept); session.flush()
            session.add(StudyTask(course_id=course.id, concept_id=concept.id, status="pending"))
        session.commit()
    statements: list[str] = []
    def count_sql(_conn, _cursor, statement, _parameters, _context, _executemany) -> None:
        statements.append(statement)
    event.listen(engine, "before_cursor_execute", count_sql)
    try:
        first = client.get("/today?limit=100")
        first_count = len(statements)
        assert first.status_code == 200 and first.json()["total"] == 10
        statements.clear()
        with sessions() as session:
            for i in range(10, 100):
                concept = KnowledgePoint(course_id=course.id, source_passage_id=passage.id, title=f"Concept {i}", summary="fixture")
                session.add(concept); session.flush()
                session.add(StudyTask(course_id=course.id, concept_id=concept.id, status="pending"))
            session.commit()
        statements.clear()
        second = client.get("/today?limit=100")
        second_count = len(statements)
        assert second.status_code == 200 and second.json()["total"] == 100 and len(second.json()["items"]) == 100
        assert (first_count, second_count) == (3, 3)
    finally:
        event.remove(engine, "before_cursor_execute", count_sql)


def test_postgres_source_foreign_key_and_anchor_uniqueness(database: tuple[object, sessionmaker]) -> None:
    engine, _ = database
    with engine.begin() as connection:
        course_id = connection.scalar(text("INSERT INTO course (name) VALUES ('Constraints') RETURNING id"))
        material_id = connection.scalar(text("INSERT INTO material (course_id, title, source_kind, status, storage_path, content_sha256, byte_size) VALUES (:course_id, 'Reading', 'manual_text', 'ready', 'fixture', repeat('0', 64), 1) RETURNING id"), {"course_id": course_id})
        connection.execute(text("INSERT INTO source_passage (material_id, locator_kind, locator_index, text) VALUES (:material_id, 'paragraph', 1, 'first')"), {"material_id": material_id})
        with pytest.raises(IntegrityError):
            with connection.begin_nested():
                connection.execute(text("INSERT INTO source_passage (material_id, locator_kind, locator_index, text) VALUES (:material_id, 'paragraph', 1, 'duplicate')"), {"material_id": material_id})
        with pytest.raises(IntegrityError):
            with connection.begin_nested():
                connection.execute(text("INSERT INTO source_passage (material_id, locator_kind, locator_index, text) VALUES (999999, 'paragraph', 2, 'missing material')"))
