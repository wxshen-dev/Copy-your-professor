"""Read-only PostgreSQL EXPLAIN for bounded classroom transcript reads."""

from sqlalchemy import create_engine, text

from app.core.config import settings


def main() -> None:
    assert settings.test_database_url and settings.test_database_url.endswith("/saidtwice_test")
    engine = create_engine(settings.test_database_url)
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            course_id = connection.scalar(text("INSERT INTO course (name) VALUES ('Phase 4 query fixture') RETURNING id"))
            lecture_id = connection.scalar(text("""
                INSERT INTO lecture_session (course_id,status,mode,origin,permission_confirmed)
                VALUES (:course,'ended','discussion_support','fixture',true) RETURNING id
            """), {"course": course_id})
            connection.execute(text("""
                INSERT INTO transcript_segment (lecture_id,sequence,start_ms,end_ms,text,source_kind)
                SELECT :lecture,i,i*1000,(i+1)*1000,'Fixture utterance '||i,'fixture'
                FROM generate_series(1,100) i
            """), {"lecture": lecture_id})
            connection.execute(text("""
                INSERT INTO discussion_question (lecture_id,segment_id,question_text,status)
                SELECT :lecture,id,text,'needs_answer' FROM transcript_segment
                WHERE lecture_id=:lecture AND sequence%5=0
            """), {"lecture": lecture_id})
            for title, query in {
                "transcript 100": """SELECT id,sequence,start_ms,end_ms,text,source_kind FROM transcript_segment
                    WHERE lecture_id=:lecture ORDER BY start_ms,id LIMIT 100""",
                "discussion 20": """SELECT id,segment_id,question_text,status FROM discussion_question
                    WHERE lecture_id=:lecture ORDER BY created_at,id LIMIT 100""",
            }.items():
                lines = connection.execute(text("EXPLAIN (ANALYZE, BUFFERS) " + query),
                                           {"lecture": lecture_id}).scalars().all()
                print(title + "\n" + "\n".join(lines))
        finally:
            transaction.rollback()
    engine.dispose()


if __name__ == "__main__":
    main()
