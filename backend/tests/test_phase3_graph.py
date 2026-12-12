"""Phase 3 graph persistence and bounded-query checks on PostgreSQL."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event

from app.persistence.models import KnowledgePoint
from test_phase1 import client, database  # noqa: F401 — shared isolated PostgreSQL fixtures


def concept(test_client: TestClient, course_id: int, passage_id: int, title: str) -> int:
    response = test_client.post(f"/courses/{course_id}/concepts", json={
        "title": title, "summary": f"Explanation for {title}", "source_passage_id": passage_id,
    })
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_groups_directed_relations_routes_and_course_isolation(client: TestClient) -> None:
    course_id = client.post("/courses", json={"name": "Graph fixture"}).json()["id"]
    other_id = client.post("/courses", json={"name": "Other course"}).json()["id"]
    material = client.post(f"/courses/{course_id}/materials/text", json={"title": "Reading", "text": "Sampling shapes generalization."}).json()
    passage_id = client.get(f"/courses/{course_id}/materials/{material['id']}/passages").json()["items"][0]["id"]
    first = concept(client, course_id, passage_id, "Sampling")
    second = concept(client, course_id, passage_id, "Generalization")
    detail = client.patch(f"/courses/{course_id}/concepts/{first}", json={
        "what_text": "Selection of cases", "why_text": "It bounds claims",
        "example_text": "Convenience sample", "english_text": "Sampling method",
        "traps_text": "Sample size does not fix bias",
        "why_matters": "The course evaluates how sampling limits a claim",
        "explanation_parts": [{"title": "Random selection", "what": "Select cases by chance",
                               "why": "Supports population claims", "example": "Draw names",
                               "english": "Selection affects generalization"}],
    })
    assert detail.status_code == 200, detail.text
    assert client.get(f"/courses/{course_id}/concepts/{first}").json()["traps_text"] == "Sample size does not fix bias"
    assert client.get(f"/courses/{course_id}/concepts/{first}").json()["explanation_parts"][0]["english"] == "Selection affects generalization"
    other_material = client.post(f"/courses/{other_id}/materials/text", json={"title": "Other", "text": "Other source"}).json()
    other_passage = client.get(f"/courses/{other_id}/materials/{other_material['id']}/passages").json()["items"][0]["id"]
    outside = concept(client, other_id, other_passage, "Outside")

    group = client.post(f"/courses/{course_id}/groups", json={"position": 1, "title": "Design decisions"})
    assert group.status_code == 201
    assert client.patch(f"/courses/{course_id}/groups/{group.json()['id']}", json={"subtitle": "Methods and sampling"}).json()["subtitle"] == "Methods and sampling"
    assert client.post(f"/courses/{course_id}/groups", json={"position": 1, "title": "Duplicate"}).status_code == 409

    invalid = client.post(f"/courses/{course_id}/relations", json={"source_id": first, "target_id": outside, "relation_type": "prerequisite"})
    assert invalid.status_code == 422
    relation = client.post(f"/courses/{course_id}/relations", json={"source_id": first, "target_id": second, "relation_type": "leads_to", "label": "limits"})
    assert relation.status_code == 201, relation.text
    relation_id = relation.json()["id"]
    assert client.post(f"/courses/{course_id}/relations", json={"source_id": first, "target_id": second, "relation_type": "leads_to"}).status_code == 409
    assert client.patch(f"/courses/{course_id}/relations/{relation_id}", json={"label": "shapes"}).json()["label"] == "shapes"
    route = client.post(f"/courses/{course_id}/routes", json={"position": 1, "title": "From sample to claim", "steps": [
        {"concept_id": first, "guidance": "Check who was sampled"},
        {"concept_id": second, "guidance": "Limit the claim"},
    ]})
    assert route.status_code == 201, route.text
    assert client.post(f"/courses/{course_id}/routes", json={"position": 2, "title": "Wrong course", "steps": [
        {"concept_id": first}, {"concept_id": outside},
    ]}).status_code == 422
    route_id = route.json()["id"]
    assert client.patch(f"/courses/{other_id}/routes/{route_id}", json={"title": "Wrong course"}).status_code == 404
    assert client.patch(f"/courses/{course_id}/routes/{route_id}", json={"steps": [
        {"concept_id": second, "guidance": "Start with the claim"},
        {"concept_id": first, "guidance": "Check the sample"},
    ]}).status_code == 200

    graph = client.get(f"/courses/{course_id}/graph")
    assert graph.status_code == 200, graph.text
    body = graph.json()
    assert {node["id"] for node in body["nodes"]} == {first, second}
    assert body["groups"][0]["subtitle"] == "Methods and sampling"
    assert body["relations"][0]["source_id"] == first and body["relations"][0]["target_id"] == second
    assert [step["concept_id"] for step in body["routes"][0]["steps"]] == [second, first]
    assert body["nodes"][0]["assessment_scope"] == "unknown" and body["nodes"][0]["evidence_level"] == "E0"
    assert client.get(f"/courses/{other_id}/graph").json()["relations"] == []
    assert client.delete(f"/courses/{other_id}/relations/{relation_id}").status_code == 404
    assert client.delete(f"/courses/{course_id}/relations/{relation_id}").status_code == 204
    assert client.get(f"/courses/{course_id}/graph").json()["relations"] == []
    assert client.delete(f"/courses/{other_id}/routes/{route_id}").status_code == 404
    assert client.delete(f"/courses/{course_id}/routes/{route_id}").status_code == 204
    assert client.get(f"/courses/{course_id}/graph").json()["routes"] == []


def test_graph_query_count_stays_fixed_at_10_and_100_nodes(client: TestClient, database) -> None:
    engine, sessions = database
    course_id = client.post("/courses", json={"name": "Graph scale fixture"}).json()["id"]
    material = client.post(f"/courses/{course_id}/materials/text", json={"title": "Source", "text": "A reference paragraph."}).json()
    passage_id = client.get(f"/courses/{course_id}/materials/{material['id']}/passages").json()["items"][0]["id"]
    with sessions() as db:
        db.add_all(KnowledgePoint(course_id=course_id, source_passage_id=passage_id, title=f"Concept {i}", summary="Source-linked") for i in range(10))
        db.commit()
    statements: list[str] = []
    def count(_connection, _cursor, statement, _params, _context, _many):
        statements.append(statement)
    event.listen(engine, "before_cursor_execute", count)
    try:
        first = client.get(f"/courses/{course_id}/graph")
        count_10 = len(statements)
        assert first.status_code == 200 and len(first.json()["nodes"]) == 10
        event.remove(engine, "before_cursor_execute", count)
        with sessions() as db:
            db.add_all(KnowledgePoint(course_id=course_id, source_passage_id=passage_id, title=f"Concept {i}", summary="Source-linked") for i in range(10, 100))
            db.commit()
        statements.clear()
        event.listen(engine, "before_cursor_execute", count)
        second = client.get(f"/courses/{course_id}/graph")
        assert second.status_code == 200 and len(second.json()["nodes"]) == 100
        assert (count_10, len(statements)) == (5, 5)
    finally:
        event.remove(engine, "before_cursor_execute", count)


def test_reference_fixture_is_complete_and_explicitly_unverified() -> None:
    path = Path(__file__).resolve().parents[2] / "qa" / "fixtures" / "ist501a_map.json"
    if not path.is_file():
        pytest.skip("Private course reference fixture is not included in this checkout")
    fixture = json.loads(path.read_text(encoding="utf-8"))
    assert (len(fixture["nodes"]), len(fixture["edges"]), len(fixture["groups"]), len(fixture["routes"])) == (53, 79, 6, 7)
    assert fixture["verification"] == "unverified"
    assert all(node["assessment_scope"] == "unknown" for node in fixture["nodes"])
    assert all(node["prototype_explanation"]["core"] and node["prototype_explanation"]["parts"] for node in fixture["nodes"])
