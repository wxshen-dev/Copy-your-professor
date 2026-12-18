"""Read-only EXPLAIN of Phase 1 list paths with 100 rolled-back fixture rows."""

from sqlalchemy import create_engine, text

from app.core.config import settings


def main() -> None:
    assert settings.test_database_url and settings.test_database_url.endswith("/saidtwice_test")
    engine = create_engine(settings.test_database_url)
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            course_id = connection.scalar(text("INSERT INTO course (name) VALUES ('EXPLAIN fixture') RETURNING id"))
            material_ids = connection.execute(
                text("""
                    INSERT INTO material (course_id, title, source_kind, status, storage_path, content_sha256, byte_size)
                    SELECT :course_id, 'Fixture ' || i, 'manual_text', 'ready', 'fixture/' || i, repeat('0', 64), 10
                    FROM generate_series(1, 100) AS i RETURNING id
                """), {"course_id": course_id}
            ).scalars().all()
            passage_id = connection.scalar(text("INSERT INTO source_passage (material_id, locator_kind, locator_index, text) VALUES (:material_id, 'paragraph', 1, 'fixture') RETURNING id"), {"material_id": material_ids[0]})
            concept_ids = connection.execute(
                text("""
                    INSERT INTO knowledge_point (course_id, source_passage_id, title, summary)
                    SELECT :course_id, :passage_id, 'Concept ' || i, 'fixture'
                    FROM generate_series(1, 100) AS i RETURNING id
                """), {"course_id": course_id, "passage_id": passage_id}
            ).scalars().all()
            connection.execute(
                text("INSERT INTO study_task (course_id, concept_id, status) SELECT :course_id, unnest(:concept_ids), 'pending'"),
                {"course_id": course_id, "concept_ids": concept_ids},
            )
            queries = {
                "materials_list": """
                    SELECT id, title, status, created_at FROM material
                    WHERE course_id = :course_id ORDER BY created_at DESC, id DESC LIMIT 100
                """,
                "materials_count": "SELECT count(id) FROM material WHERE course_id = :course_id",
                "today_pending": """
                    SELECT t.id, c.name, k.title FROM study_task t
                    JOIN course c ON c.id=t.course_id JOIN knowledge_point k ON k.id=t.concept_id
                    WHERE t.status='pending' ORDER BY t.created_at, t.id LIMIT 100
                """,
            }
            for name, sql in queries.items():
                lines = connection.execute(text("EXPLAIN (ANALYZE, BUFFERS) " + sql), {"course_id": course_id}).scalars().all()
                print(f"[{name}]")
                print("\n".join(lines))
        finally:
            transaction.rollback()
    engine.dispose()


if __name__ == "__main__":
    main()
