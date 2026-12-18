"""Rolled-back EXPLAIN of the Phase 8 mock-exam history read."""

from sqlalchemy import create_engine, text

from app.core.config import settings


def main() -> None:
    assert settings.test_database_url and settings.test_database_url.endswith("/saidtwice_test")
    engine = create_engine(settings.test_database_url)
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            course = connection.scalar(text("INSERT INTO course (name) VALUES ('Phase 8 plan fixture') RETURNING id"))
            exam = connection.scalar(text("""
                INSERT INTO assessment_event (course_id,kind,origin,title)
                VALUES (:course,'exam','manual','Plan exam') RETURNING id
            """), {"course": course})
            connection.execute(text("""
                INSERT INTO mock_exam_run (course_id,assessment_id,status,rules_note,questions,answers,question_count,answered_count)
                SELECT :course,:exam,'in_progress','User-set fixture','[]'::jsonb,'{}'::jsonb,1,0
                FROM generate_series(1,100)
            """), {"course": course, "exam": exam})
            query = """
                SELECT id,status,question_count,answered_count,created_at,submitted_at
                FROM mock_exam_run WHERE assessment_id=:exam
                ORDER BY created_at DESC,id DESC LIMIT 50
            """
            for row in connection.execute(text("EXPLAIN (ANALYZE, BUFFERS) " + query), {"exam": exam}):
                print(row[0])
        finally:
            transaction.rollback()
    engine.dispose()


if __name__ == "__main__":
    main()
