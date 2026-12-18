"""Phase 3 graph persistence and bounded-query checks on PostgreSQL."""

from fastapi.testclient import TestClient
from sqlalchemy import event

from app.persistence.models import KnowledgePoint, EvidenceRecord, ProfessorSignal
from study_fixture import LESSON, seed_lesson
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
    def add_batch(start, stop):
        with sessions() as db:
            nodes = [KnowledgePoint(course_id=course_id, source_passage_id=passage_id,
                     title=f"Concept {i}", summary="Source-linked") for i in range(start, stop)]
            evidence = EvidenceRecord(course_id=course_id, passage_id=passage_id, claim_kind="source_excerpt",
                                      verification="verified", claim_text="A reference paragraph.")
            db.add_all([*nodes, evidence])
            db.flush()
            db.add_all(ProfessorSignal(course_id=course_id, concept_id=node.id, evidence_id=evidence.id,
                       signal_type="reading_based", evidence_level="E1", title="Study", rationale="Read")
                       for node in nodes)
            db.commit()

    add_batch(0, 10)
    statements: list[str] = []
    def count(_connection, _cursor, statement, _params, _context, _many):
        statements.append(statement)
    event.listen(engine, "before_cursor_execute", count)
    try:
        first = client.get(f"/courses/{course_id}/graph")
        count_10 = len(statements)
        statements.clear()
        assert client.get(f"/courses/{course_id}/graph?weeks=true").json()["weeks"] == []
        week_count_10 = len(statements)
        assert first.status_code == 200 and len(first.json()["nodes"]) == 10
        event.remove(engine, "before_cursor_execute", count)
        add_batch(10, 100)
        statements.clear()
        event.listen(engine, "before_cursor_execute", count)
        second = client.get(f"/courses/{course_id}/graph")
        assert second.status_code == 200 and len(second.json()["nodes"]) == 100
        assert all(n["signal"]["verification"] == "verified" for n in second.json()["nodes"])
        assert (count_10, len(statements)) == (6, 6)
        statements.clear()
        assert client.get(f"/courses/{course_id}/graph?weeks=true").json()["weeks"] == []
        assert (week_count_10, len(statements)) == (7, 7)
        from app.persistence.graph_queries import map_signals, week_sources
        with engine.connect() as conn:
            query = week_sources(course_id, [n["id"] for n in second.json()["nodes"]])
            sql = query.compile(engine, compile_kwargs={"literal_binds": True})
            plan = conn.exec_driver_sql("EXPLAIN (ANALYZE, BUFFERS) " + str(sql)).all()
            print("Week lookup", plan[0][0], plan[1][0], plan[-1][0])
        with engine.connect() as conn:
            query = map_signals(course_id, [n["id"] for n in second.json()["nodes"]])
            sql = query.compile(engine, compile_kwargs={"literal_binds": True})
            print("\n".join(r[0] for r in conn.exec_driver_sql("EXPLAIN (ANALYZE, BUFFERS) " + str(sql))))
    finally:
        event.remove(engine, "before_cursor_execute", count)


def test_reference_lesson_is_complete_and_unverified(client, database, monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.materials.DATA_ROOT", tmp_path)
    _, sessions = database
    with sessions.begin() as db:
        cid = seed_lesson(db)
    graph = client.get(f"/courses/{cid}/graph").json()
    assert len(graph["groups"]) == 2
    assert len(graph["relations"]) == len(LESSON) - 1
    assert len(graph["routes"]) == 1
    nodes = {n["id"]: n for n in graph["nodes"]}
    assert len(nodes) == len(LESSON)
    steps = graph["routes"][0]["steps"]
    assert [nodes[s["concept_id"]]["title"] for s in steps] == [row[0] for row in LESSON]
    assert all(n["assessment_scope"] == "unknown" and n["provenance"] == "reference_fixture"
               and n["signal"]["verification"] == "unverified" for n in nodes.values())
    detail = client.get(f"/courses/{cid}/concepts/{steps[0]['concept_id']}").json()
    assert detail["explanation_parts"][0]["what"] == LESSON[0][1]


def test_saved_reviews_keep_lesson_identity_separate_from_course_and_edges(client: TestClient, database) -> None:
    from app.persistence.models import KnowledgeRelation
    _, sessions = database
    cid = client.post("/courses", json={"name": "Saved lessons"}).json()["id"]
    mid = client.post(f"/courses/{cid}/materials/text", json={"title": "Class", "text": "A class excerpt."}).json()["id"]
    pid = client.get(f"/courses/{cid}/materials/{mid}/passages").json()["items"][0]["id"]
    with sessions() as db:
        entries = [KnowledgePoint(course_id=cid, source_passage_id=pid, title="Same name", summary="Study",
                                  reference_key=key) for key in (None, "review:overview:q", "review:2025-04-03:q",
                                                                 "review:2025-04-10:q", "review:bad-date:q")]
        db.add_all(entries)
        db.flush()
        original, summary, lesson, later, other = [n.id for n in entries]
        db.add(KnowledgeRelation(course_id=cid, source_id=summary, target_id=lesson,
                                 relation_type="review_link", label="Related lesson"))
        db.commit()
    data = client.get(f"/courses/{cid}/graph?weeks=true").json()
    assert data["weeks"] == [{"day": "2025-04-03", "ids": [lesson]}, {"day": "2025-04-10", "ids": [later]}]
    assert data["relations"] == []
    assert data["review_links"] == [{"source_id": summary, "target_id": lesson}]
    assert {n["id"]: n["review_scope"] for n in data["nodes"]} == {
        original: None, summary: "overview", lesson: "2025-04-03", later: "2025-04-10", other: None}
