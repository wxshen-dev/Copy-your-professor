"""Rolled-back PostgreSQL EXPLAIN for 100 assessment topics and plan tasks."""

from sqlalchemy import create_engine, text

from app.core.config import settings


def main() -> None:
    assert settings.test_database_url and settings.test_database_url.endswith("/saidtwice_test")
    engine = create_engine(settings.test_database_url)
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            course = connection.scalar(text("INSERT INTO course(name) VALUES ('Phase 5 query fixture') RETURNING id"))
            material = connection.scalar(text("""
                INSERT INTO material(course_id,title,source_kind,status,storage_path,content_sha256,byte_size)
                VALUES (:course,'Query source','manual_text','ready',:path,:hash,1) RETURNING id
            """), {"course": course, "path": f"qa/phase5-{course}.txt", "hash": "0" * 64})
            passage = connection.scalar(text("""
                INSERT INTO source_passage(material_id,locator_kind,locator_index,text)
                VALUES (:material,'paragraph',1,'Query fixture passage') RETURNING id
            """), {"material": material})
            connection.execute(text("""
                INSERT INTO knowledge_point(course_id,source_passage_id,title,summary,evidence_level)
                SELECT :course,:passage,'Concept '||i,'Query fixture','E2' FROM generate_series(1,100) i
            """), {"course": course, "passage": passage})
            exam = connection.scalar(text("""
                INSERT INTO assessment_event(course_id,title,kind)
                VALUES (:course,'Query fixture final','exam') RETURNING id
            """), {"course": course})
            connection.execute(text("""
                INSERT INTO exam_topic(assessment_id,concept_id,scope,importance)
                SELECT :exam,id,'in','high' FROM knowledge_point WHERE course_id=:course
            """), {"exam": exam, "course": course})
            plan = connection.scalar(text("""
                INSERT INTO study_plan(assessment_id,budget_minutes,active)
                VALUES (:exam,1400,true) RETURNING id
            """), {"exam": exam})
            connection.execute(text("""
                INSERT INTO study_plan_item(plan_id,concept_id,position,task_kind,estimated_minutes,reason,status)
                SELECT :plan,id,row_number() OVER (ORDER BY id),'diagnostic',14,'Query fixture','pending'
                FROM knowledge_point WHERE course_id=:course
            """), {"plan": plan, "course": course})
            queries = {
                "assessment topics 100": ("""
                    SELECT k.id,k.title,k.evidence_level,t.scope,t.importance,m.title,p.locator_index
                    FROM knowledge_point k LEFT JOIN exam_topic t ON t.assessment_id=:exam AND t.concept_id=k.id
                    JOIN source_passage p ON p.id=k.source_passage_id JOIN material m ON m.id=p.material_id
                    WHERE k.course_id=:course ORDER BY k.map_order NULLS LAST,k.id LIMIT 100
                """, {"exam": exam, "course": course}),
                "plan choice 100": ("""
                    SELECT k.id,k.evidence_level,t.scope,t.importance FROM knowledge_point k
                    LEFT JOIN exam_topic t ON t.assessment_id=:exam AND t.concept_id=k.id
                    WHERE k.course_id=:course
                """, {"exam": exam, "course": course}),
                "today plan 100": ("""
                    SELECT i.id,i.reason,k.title,c.name,a.title,count(*) OVER () FROM study_plan_item i
                    JOIN study_plan s ON s.id=i.plan_id JOIN assessment_event a ON a.id=s.assessment_id
                    JOIN course c ON c.id=a.course_id JOIN knowledge_point k ON k.id=i.concept_id
                    WHERE s.active AND i.status='pending'
                    ORDER BY a.due_at ASC NULLS LAST,i.position,i.id LIMIT 100
                """, {}),
            }
            for label, (query, params) in queries.items():
                lines = connection.execute(text("EXPLAIN (ANALYZE, BUFFERS) " + query), params).scalars().all()
                print(label + "\n" + "\n".join(lines))
        finally:
            transaction.rollback()
    engine.dispose()


if __name__ == "__main__":
    main()
