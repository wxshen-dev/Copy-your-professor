"""Lens evidence provenance and bounded PostgreSQL reads."""

from fastapi.testclient import TestClient
from sqlalchemy import event

from app.persistence.models import EvidenceRecord, ProfessorSignal
from test_phase1 import client, database  # noqa: F401


def course_source(client: TestClient, name: str) -> tuple[int, int, int]:
    course_id = client.post("/courses", json={"name": name}).json()["id"]
    material = client.post(f"/courses/{course_id}/materials/text", json={"title": "Class notes", "text": "Professor discussed sample selection."}).json()
    passage_id = client.get(f"/courses/{course_id}/materials/{material['id']}/passages").json()["items"][0]["id"]
    concept_id = client.post(f"/courses/{course_id}/concepts", json={"title": "Sampling", "summary": "Selection of cases", "source_passage_id": passage_id}).json()["id"]
    return course_id, passage_id, concept_id


def test_lens_source_verification_and_course_isolation(client: TestClient) -> None:
    course_id, passage_id, concept_id = course_source(client, "Lens course")
    other_id, other_passage, other_concept = course_source(client, "Other course")
    assert client.post(f"/courses/{course_id}/evidence", json={"passage_id": other_passage,
        "claim_text": "Wrong source", "claim_kind": "student_note"}).status_code == 422
    evidence = client.post(f"/courses/{course_id}/evidence", json={"passage_id": passage_id,
        "claim_text": "Sampling affects generalization", "claim_kind": "instructor_statement"})
    assert evidence.status_code == 201, evidence.text
    evidence_id = evidence.json()["id"]
    assert evidence.json()["verification"] == "unverified"
    assert client.patch(f"/courses/{course_id}/evidence/{evidence_id}", json={"verification": "verified"}).status_code == 422
    assert client.patch(f"/courses/{course_id}/evidence/{evidence_id}", json={"speaker": "Instructor", "verification": "verified"}).status_code == 200
    assert client.get(f"/courses/{other_id}/evidence/{evidence_id}").status_code == 404
    assert client.post(f"/courses/{course_id}/signals", json={"concept_id": other_concept,
        "evidence_id": evidence_id, "signal_type": "lecture_emphasis", "title": "Wrong", "rationale": "Wrong", "evidence_level": "E2"}).status_code == 422
    signal = client.post(f"/courses/{course_id}/signals", json={"concept_id": concept_id,
        "evidence_id": evidence_id, "signal_type": "lecture_emphasis", "title": "Sampling emphasis",
        "rationale": "Instructor used a sample example", "evidence_level": "E2"})
    assert signal.status_code == 201, signal.text
    signal_id = signal.json()["id"]
    assert signal.json()["evidence"]["locator_index"] == 1
    assert client.get(f"/courses/{other_id}/lens").json()["total"] == 0
    assert client.patch(f"/courses/{other_id}/signals/{signal_id}", json={"title": "Wrong"}).status_code == 404
    assert client.patch(f"/courses/{course_id}/signals/{signal_id}", json={"rationale": "Corrected rationale"}).json()["rationale"] == "Corrected rationale"
    listing = client.get(f"/courses/{course_id}/lens?level=E2").json()
    assert listing["counts"] == {"E0": 0, "E1": 0, "E2": 1, "E3": 0}
    assert listing["items"][0]["evidence"]["verification"] == "verified"
    relation = client.post(f"/courses/{course_id}/relations", json={"source_id": concept_id,
        "target_id": client.post(f"/courses/{course_id}/concepts", json={"title": "Generalization",
        "summary": "Scope of a claim", "source_passage_id": passage_id}).json()["id"],
        "relation_type": "leads_to", "label": "bounds"})
    assert relation.status_code == 201, relation.text
    relation_id = relation.json()["id"]
    assert client.post(f"/courses/{other_id}/relations/{relation_id}/evidence", json={"evidence_id": evidence_id}).status_code == 404
    assert client.post(f"/courses/{course_id}/relations/{relation_id}/evidence", json={"evidence_id": evidence_id}).status_code == 201
    assert client.post(f"/courses/{course_id}/relations/{relation_id}/evidence", json={"evidence_id": evidence_id}).status_code == 409
    assert client.get(f"/courses/{course_id}/relations/{relation_id}/evidence").json()["items"][0]["passage_id"] == passage_id
    assert client.get(f"/courses/{course_id}/evidence").json()["total"] == 1
    assert client.delete(f"/courses/{course_id}/relations/{relation_id}").status_code == 204


def test_lens_query_count_is_fixed_at_10_and_100_signals(client: TestClient, database) -> None:
    engine, sessions = database
    course_id, passage_id, concept_id = course_source(client, "Scale course")
    with sessions() as db:
        evidence = EvidenceRecord(course_id=course_id, passage_id=passage_id, claim_text="Imported analysis",
                                  claim_kind="reference_analysis", verification="unverified")
        db.add(evidence)
        db.flush()
        db.add_all(ProfessorSignal(course_id=course_id, concept_id=concept_id, evidence_id=evidence.id,
                                   signal_type="reading_based", title=f"Signal {i}", rationale="Source linked",
                                   evidence_level="E1") for i in range(10))
        db.commit()
        evidence_id = evidence.id
    statements: list[str] = []
    def count(_connection, _cursor, statement, _params, _context, _many):
        statements.append(statement)
    event.listen(engine, "before_cursor_execute", count)
    try:
        first = client.get(f"/courses/{course_id}/lens?limit=100")
        assert first.status_code == 200 and len(first.json()["items"]) == 10
        count_10 = len(statements)
        event.remove(engine, "before_cursor_execute", count)
        with sessions() as db:
            db.add_all(ProfessorSignal(course_id=course_id, concept_id=concept_id, evidence_id=evidence_id,
                                       signal_type="reading_based", title=f"Signal {i}", rationale="Source linked",
                                       evidence_level="E1") for i in range(10, 100))
            db.commit()
        statements.clear()
        event.listen(engine, "before_cursor_execute", count)
        second = client.get(f"/courses/{course_id}/lens?limit=100")
        assert second.status_code == 200 and len(second.json()["items"]) == 100
        assert (count_10, len(statements)) == (4, 4)
    finally:
        event.remove(engine, "before_cursor_execute", count)
