"""Phase 5: manual exam rules and per-assessment topic decisions."""

from sqlalchemy import event, select

from app.persistence.models import ExamTopic, KnowledgePoint, SourcePassage
from test_phase1 import client, database  # noqa: F401 — isolated PostgreSQL fixtures


def seed_concepts(client, database, count: int) -> tuple[int, int, int]:
    course = client.post("/courses", json={"name": "Exam course"}).json()["id"]
    material = client.post(f"/courses/{course}/materials/text", json={"title": "Course note", "text": "A source passage."}).json()["id"]
    engine, sessions = database
    with sessions() as db:
        passage = db.scalar(select(SourcePassage.id).where(SourcePassage.material_id == material))
        db.add_all(KnowledgePoint(course_id=course, source_passage_id=passage, title=f"Concept {index}",
                                  summary="Course interpretation", evidence_level="E0") for index in range(count))
        db.commit()
        first = db.scalar(select(KnowledgePoint.id).where(KnowledgePoint.course_id == course).order_by(KnowledgePoint.id))
    return course, passage, first


def test_exam_topic_decisions_are_independent_and_audited(client, database) -> None:
    course, passage, concept = seed_concepts(client, database, 2)
    other = client.post("/courses", json={"name": "Other course"}).json()["id"]
    exam = client.post(f"/courses/{course}/assessments", json={"title": "Final", "due_at": "2027-01-18T09:00:00-08:00",
                       "format_note": "Format not confirmed", "rules_source": "Student-entered note"})
    assert exam.status_code == 201
    exam_id = exam.json()["id"]
    page = client.get(f"/assessments/{exam_id}/topics").json()
    assert page["total"] == 2
    assert page["items"][0]["scope"] == "unknown" and page["items"][0]["importance"] == "unknown"
    assert page["items"][0]["evidence_level"] == "E0"
    first = client.patch(f"/assessments/{exam_id}/topics/{concept}", json={"scope": "in", "importance": "high",
                         "reason": "Student checked exam instructions", "source_passage_id": passage})
    assert first.status_code == 200, first.text
    assert first.json()["scope"] == "in" and first.json()["importance"] == "high"
    second = client.patch(f"/assessments/{exam_id}/topics/{concept}", json={"scope": "out", "importance": "low",
                          "reason": "Correction from updated instructions"})
    assert second.status_code == 200
    history = client.get(f"/assessments/{exam_id}/topics/{concept}/revisions").json()
    assert [(row["old_scope"], row["new_scope"]) for row in history] == [("in", "out"), ("unknown", "in")]
    assert client.get(f"/courses/{other}/assessments").json()["total"] == 0
    assert client.patch(f"/courses/{other}/assessments/{exam_id}", json={"title": "Wrong course"}).status_code == 404
    other_material = client.post(f"/courses/{other}/materials/text", json={"title": "Other note", "text": "Other passage"}).json()
    other_passage = client.get(f"/courses/{other}/materials/{other_material['id']}/passages").json()["items"][0]["id"]
    assert client.patch(f"/assessments/{exam_id}/topics/{concept}", json={"scope": "in", "importance": "high",
                         "reason": "Cross-course source", "source_passage_id": other_passage}).status_code == 422


def test_exam_topic_list_query_count_is_fixed(client, database) -> None:
    course, _, _ = seed_concepts(client, database, 100)
    exam = client.post(f"/courses/{course}/assessments", json={"title": "Final"}).json()["id"]
    engine, _ = database
    counts: list[int] = []

    def count_sql(_conn, _cursor, _statement, _parameters, _context, _executemany) -> None:
        counts[-1] += 1

    event.listen(engine, "before_cursor_execute", count_sql)
    try:
        for limit in (10, 100):
            counts.append(0)
            response = client.get(f"/assessments/{exam}/topics?limit={limit}")
            assert response.status_code == 200
            assert len(response.json()["items"]) == limit
    finally:
        event.remove(engine, "before_cursor_execute", count_sql)
    assert counts == [3, 3]


def test_plan_respects_budget_scope_and_completion_history(client, database) -> None:
    course, _, first = seed_concepts(client, database, 6)
    exam = client.post(f"/courses/{course}/assessments", json={"title": "Final"}).json()["id"]
    for concept, scope in ((first, "in"), (first + 1, "in"), (first + 2, "out")):
        response = client.patch(f"/assessments/{exam}/topics/{concept}", json={"scope": scope,
                                "importance": "high", "reason": "Student checked course instructions"})
        assert response.status_code == 200
    created = client.post(f"/assessments/{exam}/plan", json={"budget_minutes": 50})
    assert created.status_code == 201, created.text
    plan = created.json()
    assert plan["scheduled_minutes"] <= 50
    assert plan["remaining_minutes"] == plan["scheduled_minutes"]
    assert [item["concept_id"] for item in plan["items"]] == [first, first + 1, first + 3]
    assert [item["task_kind"] for item in plan["items"]] == ["diagnostic", "diagnostic", "confirm_scope"]
    assert first + 2 not in [item["concept_id"] for item in plan["items"]]
    completed = client.patch(f"/plan-items/{plan['items'][0]['id']}", json={"status": "completed"})
    assert completed.status_code == 200
    current = client.get(f"/assessments/{exam}/plan").json()
    assert current["remaining_minutes"] == plan["scheduled_minutes"] - 20
    regenerated = client.post(f"/assessments/{exam}/plan", json={"budget_minutes": 30}).json()
    assert regenerated["scheduled_minutes"] <= 30
    assert first not in [item["concept_id"] for item in regenerated["items"]]
    assert client.patch(f"/plan-items/{plan['items'][0]['id']}", json={"status": "pending"}).status_code == 404
    assert client.post(f"/assessments/{exam}/plan", json={"budget_minutes": 5}).status_code == 422


def test_unknown_scope_does_not_consume_whole_budget(client, database) -> None:
    course, _, _ = seed_concepts(client, database, 20)
    exam = client.post(f"/courses/{course}/assessments", json={"title": "Unconfirmed exam"}).json()["id"]
    plan = client.post(f"/assessments/{exam}/plan", json={"budget_minutes": 180}).json()
    assert plan["scheduled_minutes"] == 30
    assert len(plan["items"]) == 3
    assert {item["task_kind"] for item in plan["items"]} == {"confirm_scope"}


def test_plan_read_query_count_is_fixed(client, database) -> None:
    course, _, _ = seed_concepts(client, database, 100)
    exam = client.post(f"/courses/{course}/assessments", json={"title": "Final"}).json()["id"]
    engine, sessions = database
    with sessions() as db:
        concept_ids = db.scalars(select(KnowledgePoint.id).where(KnowledgePoint.course_id == course)).all()
        db.add_all(ExamTopic(assessment_id=exam, concept_id=concept_id, scope="in", importance="high") for concept_id in concept_ids)
        db.commit()
    counts: list[int] = []

    def count_sql(_conn, _cursor, _statement, _parameters, _context, _executemany) -> None:
        counts[-1] += 1

    for budget, expected in ((200, 10), (1400, 70)):
        assert client.post(f"/assessments/{exam}/plan", json={"budget_minutes": budget}).status_code == 201
        counts.append(0)
        event.listen(engine, "before_cursor_execute", count_sql)
        try:
            response = client.get(f"/assessments/{exam}/plan")
            assert response.status_code == 200
            assert len(response.json()["items"]) == expected
        finally:
            event.remove(engine, "before_cursor_execute", count_sql)
    assert counts == [3, 3]


def test_today_shows_cross_course_plan_and_status_persists(client, database) -> None:
    first_course, _, first_concept = seed_concepts(client, database, 2)
    second_course, _, second_concept = seed_concepts(client, database, 2)
    first_exam = client.post(f"/courses/{first_course}/assessments", json={"title": "First final"}).json()["id"]
    second_exam = client.post(f"/courses/{second_course}/assessments", json={"title": "Second final"}).json()["id"]
    for exam, concept in ((first_exam, first_concept), (second_exam, second_concept)):
        assert client.patch(f"/assessments/{exam}/topics/{concept}", json={"scope": "in", "importance": "high",
                            "reason": "Student checked assessment rules"}).status_code == 200
        assert client.post(f"/assessments/{exam}/plan", json={"budget_minutes": 30}).status_code == 201
    response = client.get("/today")
    assert response.status_code == 200
    planned = response.json()["planned_items"]
    assert {item["course_id"] for item in planned} == {first_course, second_course}
    assert all(item["assessment_id"] in (first_exam, second_exam) for item in planned)
    first_item = next(item for item in planned if item["course_id"] == first_course)
    assert client.patch(f"/plan-items/{first_item['id']}", json={"status": "completed"}).status_code == 200
    refreshed = client.get("/today").json()["planned_items"]
    assert first_item["id"] not in {item["id"] for item in refreshed}
    assert any(item["course_id"] == second_course for item in refreshed)
    scoped_today = client.get(f"/today?course_id={first_course}").json()
    assert scoped_today["focus_exam"]["id"] == first_exam
    assert scoped_today["focus_exam"]["due_at"] is None
    assert scoped_today["signals"] == []


def test_today_10_100_plan_rows_have_fixed_query_count(client, database) -> None:
    course, _, _ = seed_concepts(client, database, 100)
    exam = client.post(f"/courses/{course}/assessments", json={"title": "Final"}).json()["id"]
    engine, sessions = database
    with sessions() as db:
        ids = db.scalars(select(KnowledgePoint.id).where(KnowledgePoint.course_id == course)).all()
        db.add_all(ExamTopic(assessment_id=exam, concept_id=concept_id, scope="in", importance="high") for concept_id in ids)
        db.commit()
    assert client.post(f"/assessments/{exam}/plan", json={"budget_minutes": 1400}).status_code == 201
    counts: list[int] = []

    def count_sql(_conn, _cursor, _statement, _parameters, _context, _executemany) -> None:
        counts[-1] += 1

    event.listen(engine, "before_cursor_execute", count_sql)
    try:
        for limit in (10, 100):
            counts.append(0)
            response = client.get(f"/today?course_id={course}&limit={limit}")
            assert response.status_code == 200, response.text
            assert len(response.json()["planned_items"]) == (10 if limit == 10 else 70)
    finally:
        event.remove(engine, "before_cursor_execute", count_sql)
    assert counts == [6, 6]
