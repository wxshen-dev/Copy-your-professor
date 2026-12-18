"""EXPLAIN the Canvas resource inventory with 100 rolled-back fixture rows."""

from sqlalchemy import bindparam, create_engine, text

from app.core.config import settings


def main() -> None:
    assert settings.test_database_url and settings.test_database_url.endswith("/saidtwice_test")
    engine = create_engine(settings.test_database_url)
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            course_id = connection.scalar(text("INSERT INTO course (name) VALUES ('Canvas query fixture') RETURNING id"))
            connection.execute(text("""
                INSERT INTO canvas_resource (course_id, resource_type, external_id, title, status)
                SELECT :course_id, 'files', i::text, 'File ' || i, 'discovered'
                FROM generate_series(1, 100) AS i
            """), {"course_id": course_id})
            module_id = connection.scalar(text("""
                INSERT INTO course_module (course_id, external_id, title, position)
                VALUES (:course_id, 1, 'Week 1', 1) RETURNING id
            """), {"course_id": course_id})
            connection.execute(text("""
                INSERT INTO module_item (module_id, external_id, canvas_resource_id, position, title, item_type)
                SELECT :module_id, row_number() OVER (ORDER BY id), id,
                    row_number() OVER (ORDER BY id), title, 'File'
                FROM canvas_resource WHERE course_id=:course_id
            """), {"module_id": module_id, "course_id": course_id})
            page_ids = connection.execute(text("""
                SELECT id FROM canvas_resource WHERE course_id=:course_id
                ORDER BY id DESC LIMIT 100
            """), {"course_id": course_id}).scalars().all()
            queries = {
                "bounded resource page": """
                    SELECT id, title, status FROM canvas_resource
                    WHERE course_id=:course_id ORDER BY id DESC LIMIT 100
                """,
                "batch module titles for page": """
                    SELECT i.canvas_resource_id, m.title
                    FROM module_item i JOIN course_module m ON m.id=i.module_id
                    WHERE i.canvas_resource_id IN :page_ids
                """,
            }
            for title, query in queries.items():
                statement = text("EXPLAIN (ANALYZE, BUFFERS) " + query)
                if title.startswith("batch"):
                    statement = statement.bindparams(bindparam("page_ids", expanding=True))
                    parameters = {"page_ids": page_ids}
                else:
                    parameters = {"course_id": course_id}
                lines = connection.execute(statement, parameters).scalars().all()
                print(title + "\n" + "\n".join(lines))
        finally:
            transaction.rollback()
    engine.dispose()


if __name__ == "__main__":
    main()
