"""Source-linked candidate review changes the graph only after acceptance."""

from fastapi.testclient import TestClient
from sqlalchemy import event

from app.persistence.models import CandidateChange
from app.core.config import settings
from app.integrations.llm import ConceptSuggestions, SuggestedConcept
import app.services.candidates as candidate_module
from test_phase1 import client, database  # noqa: F401
from test_phase3_lens import course_source


def test_candidate_review_is_course_scoped_and_idempotent(client: TestClient) -> None:
    course_id, passage_id, concept_id = course_source(client, "Review course")
    other_id, other_passage, other_concept = course_source(client, "Other course")
    initial = client.get(f"/courses/{course_id}/graph").json()
    assert len(initial["nodes"]) == 1
    assert client.post(f"/courses/{course_id}/candidates", json={"passage_id": other_passage,
        "kind": "concept", "proposal": {"title": "Wrong", "summary": "Wrong source"}}).status_code == 422
    candidate = client.post(f"/courses/{course_id}/candidates", json={"passage_id": passage_id,
        "kind": "concept", "proposal": {"title": "Validity", "summary": "Initial"}})
    assert candidate.status_code == 201, candidate.text
    candidate_id = candidate.json()["id"]
    assert len(client.get(f"/courses/{course_id}/graph").json()["nodes"]) == 1
    assert client.patch(f"/courses/{course_id}/candidates/{candidate_id}", json={"proposal": {
        "title": "Generalization", "summary": "Claims about a population"}}).status_code == 200
    assert client.post(f"/courses/{other_id}/candidates/{candidate_id}/accept").status_code == 404
    accepted = client.post(f"/courses/{course_id}/candidates/{candidate_id}/accept")
    assert accepted.status_code == 200, accepted.text
    second_concept = accepted.json()["accepted_id"]
    assert accepted.json()["status"] == "accepted"
    assert client.post(f"/courses/{course_id}/candidates/{candidate_id}/accept").status_code == 409
    assert client.patch(f"/courses/{course_id}/candidates/{candidate_id}", json={"proposal": {
        "title": "Late", "summary": "No"}}).status_code == 409
    assert {node["id"] for node in client.get(f"/courses/{course_id}/graph").json()["nodes"]} == {concept_id, second_concept}

    invalid = client.post(f"/courses/{course_id}/candidates", json={"passage_id": passage_id,
        "kind": "relation", "proposal": {"source_id": concept_id, "target_id": other_concept,
        "relation_type": "leads_to"}}).json()["id"]
    assert client.post(f"/courses/{course_id}/candidates/{invalid}/accept").status_code == 422
    assert client.get(f"/courses/{course_id}/candidates?status=pending").json()["total"] == 1
    assert client.post(f"/courses/{course_id}/candidates/{invalid}/reject").json()["status"] == "rejected"
    relation = client.post(f"/courses/{course_id}/candidates", json={"passage_id": passage_id,
        "kind": "relation", "proposal": {"source_id": concept_id, "target_id": second_concept,
        "relation_type": "leads_to", "label": "limits"}}).json()["id"]
    assert client.post(f"/courses/{course_id}/candidates/{relation}/accept").status_code == 200
    assert len(client.get(f"/courses/{course_id}/graph").json()["relations"]) == 1

    signal = client.post(f"/courses/{course_id}/candidates", json={"passage_id": passage_id,
        "kind": "signal", "proposal": {"concept_id": concept_id, "claim_text": "Instructor discussed sample selection",
        "claim_kind": "student_note", "signal_type": "lecture_emphasis", "title": "Sampling signal",
        "rationale": "Class note to review", "evidence_level": "E2"}}).json()["id"]
    assert client.get(f"/courses/{course_id}/lens").json()["total"] == 0
    assert client.post(f"/courses/{course_id}/candidates/{signal}/accept").status_code == 200
    item = client.get(f"/courses/{course_id}/lens").json()["items"][0]
    assert item["title"] == "Sampling signal" and item["evidence"]["verification"] == "unverified"


def test_candidate_inbox_has_fixed_query_count_for_10_and_100(client: TestClient, database) -> None:
    engine, sessions = database
    course_id, passage_id, _ = course_source(client, "Candidate scale")
    with sessions() as db:
        db.add_all(CandidateChange(course_id=course_id, passage_id=passage_id, kind="concept",
                                   status="pending", proposal={"title": f"C{i}", "summary": "Candidate"}) for i in range(10))
        db.commit()
    statements: list[str] = []
    def count(_connection, _cursor, statement, _params, _context, _many):
        statements.append(statement)
    event.listen(engine, "before_cursor_execute", count)
    try:
        first = client.get(f"/courses/{course_id}/candidates?limit=100")
        assert first.status_code == 200 and len(first.json()["items"]) == 10
        count_10 = len(statements)
        event.remove(engine, "before_cursor_execute", count)
        with sessions() as db:
            db.add_all(CandidateChange(course_id=course_id, passage_id=passage_id, kind="concept",
                                       status="pending", proposal={"title": f"C{i}", "summary": "Candidate"}) for i in range(10, 100))
            db.commit()
        statements.clear()
        event.listen(engine, "before_cursor_execute", count)
        second = client.get(f"/courses/{course_id}/candidates?limit=100")
        assert second.status_code == 200 and len(second.json()["items"]) == 100
        assert (count_10, len(statements)) == (3, 3)
    finally:
        event.remove(engine, "before_cursor_execute", count)


def test_cli_suggestions_are_gated_and_only_queue_candidates(client: TestClient, monkeypatch) -> None:
    course_id, passage_id, _ = course_source(client, "Suggestion course")
    material_id = client.get(f"/courses/{course_id}/materials").json()["items"][0]["id"]
    path = f"/courses/{course_id}/materials/{material_id}/passages/{passage_id}/suggest-concepts"
    assert client.post(path, json={"provider": "codex_cli"}).status_code == 403
    monkeypatch.setattr(settings, "cloud_llm_enabled", True)
    calls = []
    def fixture(text: str, provider: str):
        calls.append((text, provider))
        return ConceptSuggestions(concepts=[SuggestedConcept(title="Sample bias", summary="Selection can limit claims")])
    monkeypatch.setattr(candidate_module, "suggest_concepts", fixture)
    result = client.post(path, json={"provider": "codex_cli"})
    assert result.status_code == 200, result.text
    assert result.json()["review_required"] is True and len(result.json()["items"]) == 1
    assert len(calls) == 1 and calls[0][1] == "codex_cli"
    assert len(client.get(f"/courses/{course_id}/graph").json()["nodes"]) == 1
    assert client.get(f"/courses/{course_id}/candidates?status=pending").json()["total"] == 1
