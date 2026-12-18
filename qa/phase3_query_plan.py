"""EXPLAIN Phase 3 bounded graph and evidence reads using 100 rolled-back rows."""

from sqlalchemy import bindparam, create_engine, text

from app.core.config import settings


def main() -> None:
    assert settings.test_database_url and settings.test_database_url.endswith("/saidtwice_test")
    engine = create_engine(settings.test_database_url)
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            course_id = connection.scalar(text("INSERT INTO course (name) VALUES ('Phase 3 query fixture') RETURNING id"))
            material_id = connection.scalar(text("""
                INSERT INTO material (course_id,title,source_kind,status,storage_path,content_sha256,byte_size)
                VALUES (:course_id,'QA source','manual_text','ready','qa/fixture.txt',repeat('0',64),9)
                RETURNING id
            """), {"course_id": course_id})
            passage_id = connection.scalar(text("""
                INSERT INTO source_passage (material_id,locator_kind,locator_index,text)
                VALUES (:material_id,'paragraph',1,'A bounded query fixture.') RETURNING id
            """), {"material_id": material_id})
            connection.execute(text("""
                INSERT INTO knowledge_point (course_id,source_passage_id,title,summary,map_order)
                SELECT :course_id,:passage_id,'Concept '||i,'Fixture summary',i FROM generate_series(1,100) i
            """), {"course_id": course_id, "passage_id": passage_id})
            ids = connection.execute(text("SELECT id FROM knowledge_point WHERE course_id=:course_id ORDER BY id"),
                                     {"course_id": course_id}).scalars().all()
            connection.execute(text("""
                INSERT INTO knowledge_relation (course_id,source_id,target_id,relation_type,label)
                SELECT :course_id,a.id,b.id,'leads_to','next'
                FROM (SELECT id,row_number() OVER (ORDER BY id) n FROM knowledge_point WHERE course_id=:course_id) a
                JOIN (SELECT id,row_number() OVER (ORDER BY id) n FROM knowledge_point WHERE course_id=:course_id) b
                ON b.n=a.n+1
            """), {"course_id": course_id})
            connection.execute(text("""
                INSERT INTO evidence_record (course_id,passage_id,claim_text,claim_kind,verification)
                SELECT :course_id,:passage_id,'Claim '||i,'reference_analysis','unverified'
                FROM generate_series(1,100) i
            """), {"course_id": course_id, "passage_id": passage_id})
            connection.execute(text("""
                INSERT INTO professor_signal (course_id,concept_id,evidence_id,signal_type,title,rationale,evidence_level)
                SELECT :course_id,k.id,e.id,'reading_based','Signal '||k.n,'Fixture rationale','E1'
                FROM (SELECT id,row_number() OVER (ORDER BY id) n FROM knowledge_point WHERE course_id=:course_id) k
                JOIN (SELECT id,row_number() OVER (ORDER BY id) n FROM evidence_record WHERE course_id=:course_id) e
                ON e.n=k.n
            """), {"course_id": course_id})
            connection.execute(text("""
                INSERT INTO candidate_change (course_id,passage_id,kind,status,proposal)
                SELECT :course_id,:passage_id,'concept','pending',jsonb_build_object('title','Candidate '||i,'summary','Fixture')
                FROM generate_series(1,100) i
            """), {"course_id": course_id, "passage_id": passage_id})
            queries = {
                "graph nodes": ("""
                    SELECT id,group_id,map_order,title,summary,source_passage_id,evidence_level,assessment_scope,provenance
                    FROM knowledge_point WHERE course_id=:course_id
                    ORDER BY group_id NULLS LAST,map_order NULLS LAST,id LIMIT 101
                """, {"course_id": course_id}),
                "graph directed relations": ("""
                    SELECT id,source_id,target_id,relation_type,label FROM knowledge_relation
                    WHERE course_id=:course_id AND source_id IN :node_ids AND target_id IN :node_ids
                    ORDER BY id LIMIT 1001
                """, {"course_id": course_id, "node_ids": ids}),
                "Lens joined signals": ("""
                    SELECT s.id,k.title,e.claim_kind,e.verification,p.locator_index,m.title
                    FROM professor_signal s JOIN knowledge_point k ON k.id=s.concept_id
                    JOIN evidence_record e ON e.id=s.evidence_id
                    JOIN source_passage p ON p.id=e.passage_id
                    JOIN material m ON m.id=p.material_id
                    WHERE s.course_id=:course_id ORDER BY s.evidence_level DESC,s.id LIMIT 100
                """, {"course_id": course_id}),
                "candidate inbox": ("""
                    SELECT c.id,c.kind,c.status,c.proposal,p.locator_index,m.title
                    FROM candidate_change c JOIN source_passage p ON p.id=c.passage_id
                    JOIN material m ON m.id=p.material_id
                    WHERE c.course_id=:course_id AND c.status='pending'
                    ORDER BY c.created_at,c.id LIMIT 100
                """, {"course_id": course_id}),
            }
            for title, (query, parameters) in queries.items():
                statement = text("EXPLAIN (ANALYZE, BUFFERS) " + query)
                if title == "graph directed relations":
                    statement = statement.bindparams(bindparam("node_ids", expanding=True))
                lines = connection.execute(statement, parameters).scalars().all()
                print(title + "\n" + "\n".join(lines))
        finally:
            transaction.rollback()
    engine.dispose()


if __name__ == "__main__":
    main()
