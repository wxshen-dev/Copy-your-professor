"""Rolled-back PostgreSQL EXPLAIN for the Phase 6 practice and Study reads."""

from sqlalchemy import create_engine, text
from app.core.config import settings


def main() -> None:
    assert settings.test_database_url and settings.test_database_url.endswith("/saidtwice_test")
    engine = create_engine(settings.test_database_url)
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            course_id = connection.scalar(text(
                "SELECT id FROM course WHERE code='TEST-REVIEW' ORDER BY id DESC LIMIT 1"
            ))
            if course_id is None:
                raise RuntimeError("Run backend/tests/study_fixture.py against saidtwice_test first")
            route_id = connection.scalar(text("SELECT id FROM reasoning_route WHERE course_id=:course ORDER BY position LIMIT 1"), {"course": course_id})
            concept_id = connection.scalar(text("SELECT id FROM knowledge_point WHERE course_id=:course ORDER BY id LIMIT 1"), {"course": course_id})
            question_id = connection.scalar(text("SELECT id FROM practice_question WHERE course_id=:course AND route_id=:route"),
                                            {"course": course_id, "route": route_id})
            if question_id is None:
                question_id = connection.scalar(text("""
                    INSERT INTO practice_question (course_id,route_id,title,prompt,rubric,provenance)
                    VALUES (:course,:route,'EXPLAIN fixture','Explain the route','[]'::jsonb,'reference_fixture') RETURNING id
                """), {"course": course_id, "route": route_id})
            connection.execute(text("""
                INSERT INTO practice_attempt (course_id,concept_id,question_id,answer_text,self_rating,rubric_snapshot)
                SELECT :course,:concept,:question,'Test answer '||n,'unsure','[]'::jsonb FROM generate_series(1,100) n
            """), {"course": course_id, "concept": concept_id, "question": question_id})
            checks = {
                "Practice history, 100 rows": ("""
                    SELECT id,question_id,course_id,self_rating,reviewed_at,created_at,
                           coalesce(jsonb_array_length(checked_steps),0)
                    FROM practice_attempt WHERE course_id=:course AND question_id IS NOT NULL
                    ORDER BY created_at DESC,id DESC LIMIT 100
                """, {"course": course_id}),
                "Study connected concepts": ("""
                    SELECT r.id,p.id,p.title FROM knowledge_relation r
                    JOIN knowledge_point p ON p.id=CASE WHEN r.source_id=:concept THEN r.target_id ELSE r.source_id END
                    WHERE r.course_id=:course AND p.course_id=:course
                      AND (r.source_id=:concept OR r.target_id=:concept)
                    ORDER BY r.id LIMIT 12
                """, {"course": course_id, "concept": concept_id}),
            }
            for label, (query, params) in checks.items():
                print(f"\n{label}")
                for row in connection.execute(text("EXPLAIN (ANALYZE, BUFFERS) " + query), params):
                    print(row[0])
        finally:
            transaction.rollback()
    engine.dispose()


if __name__ == "__main__":
    main()
