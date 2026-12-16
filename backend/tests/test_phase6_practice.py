"""Route practice keeps rubric behind submission and self-check outside mastery."""

from sqlalchemy import event, select
from app.persistence.models import KnowledgePoint, KnowledgeRelation, PracticeAttempt, PracticeQuestion, SourcePassage
from test_phase1 import client, database  # noqa: F401


def make_route(client):
    course = client.post("/courses", json={"name": "Methods"}).json()["id"]
    material = client.post(f"/courses/{course}/materials/text", json={
        "title": "Course notes", "text": "Assignment controls treatment.\n\nSampling controls who enters the study."}).json()["id"]
    passages = client.get(f"/courses/{course}/materials/{material}/passages").json()["items"]
    points = []
    for index, title in enumerate(("Random assignment", "Sampling")):
        point = client.post(f"/courses/{course}/concepts", json={
            "title": title, "summary": title, "source_passage_id": passages[index]["id"]}).json()["id"]
        points.append(point)
    route = client.post(f"/courses/{course}/routes", json={
        "position": 1, "title": "Distinguish assignment and sampling",
        "question": "How does each affect validity?",
        "steps": [{"concept_id": points[0], "guidance": "Explain treatment assignment."},
                  {"concept_id": points[1], "guidance": "Explain sample selection."}],
    }).json()["id"]
    return course, route, points


def test_practice_submission_review_and_course_isolation(client, database):
    course, route, points = make_route(client)
    other = client.post("/courses", json={"name": "Other"}).json()["id"]
    assert client.post(f"/courses/{other}/questions/generate", json={"route_id": route}).status_code == 404
    published = client.post(f"/courses/{course}/questions/generate", json={"route_id": route})
    assert published.status_code == 201, published.text
    question = published.json()
    assert question["step_count"] == 2 and "rubric" not in question
    assert client.post(f"/courses/{course}/questions/generate", json={"route_id": route}).json()["id"] == question["id"]
    listed = client.get(f"/courses/{course}/questions").json()
    assert listed["total"] == 1 and "criterion" not in str(listed)
    assert client.get(f"/courses/{other}/questions").json()["total"] == 0
    assert client.post(f"/questions/{question['id']}/attempts", json={"answer_text": "  ", "self_rating": "partial"}).status_code == 422
    result = client.post(f"/questions/{question['id']}/attempts", json={
        "answer_text": "Random assignment helps isolate treatment effects.", "self_rating": "partial"})
    assert result.status_code == 201, result.text
    attempt = result.json()
    assert len(attempt["rubric"]) == 2 and attempt["checked_steps"] is None
    assert all(item["source_passage_id"] for item in attempt["rubric"])
    assert client.patch(f"/practice-attempts/{attempt['id']}/review", json={"checked_steps": [0, 0]}).status_code == 422
    reviewed = client.patch(f"/practice-attempts/{attempt['id']}/review", json={
        "checked_steps": [0], "mistake_note": "I missed sample selection."})
    assert reviewed.status_code == 200, reviewed.text
    assert reviewed.json()["checked_steps"] == [0]
    summaries = client.get(f"/courses/{course}/practice-attempts?question_id={question['id']}").json()["items"]
    assert summaries[0]["checked_count"] == 1 and "rubric" not in summaries[0] and "answer_text" not in summaries[0]
    assert client.get(f"/practice-attempts/{attempt['id']}").json()["mistake_note"]
    today = client.get(f"/today?course_id={course}").json()
    assert points[1] in [item["concept_id"] for item in today["items"]]
    assert client.get(f"/courses/{other}/practice-attempts").json()["total"] == 0
    # Self-check never writes an assessed mastery result.
    assert "mastery" not in reviewed.json()


def test_question_requires_question_and_grounded_guidance(client, database):
    course, route, points = make_route(client)
    empty = client.post(f"/courses/{course}/routes", json={
        "position": 2, "title": "Incomplete", "steps": [
            {"concept_id": points[0], "guidance": "One"},
            {"concept_id": points[1], "guidance": ""}]})
    assert empty.status_code == 201
    assert client.post(f"/courses/{course}/questions/generate", json={"route_id": empty.json()["id"]}).status_code == 422


def test_manual_question_types_require_current_course_sources(client, database):
    course, _, points = make_route(client)
    other = client.post("/courses", json={"name": "Other"}).json()["id"]
    first = {"concept_id": points[0], "criterion": "Explain how treatment allocation works."}
    second = {"concept_id": points[1], "criterion": "Explain how sample selection works."}
    for question_type, criteria in (("recall", [first]), ("comparison", [first, second]), ("case", [first, second])):
        created = client.post(f"/courses/{course}/questions", json={
            "title": f"{question_type} example", "prompt": "Explain this course case.",
            "question_type": question_type, "criteria": criteria})
        assert created.status_code == 201, created.text
        assert created.json()["route_id"] is None and created.json()["question_type"] == question_type
        assert "rubric" not in created.json()
        submitted = client.post(f"/questions/{created.json()['id']}/attempts", json={
            "answer_text": "A reasoned response", "self_rating": "unsure"})
        assert submitted.status_code == 201 and len(submitted.json()["rubric"]) == len(criteria)
    assert client.post(f"/courses/{other}/questions", json={
        "title": "Cross-course", "prompt": "Explain.", "question_type": "recall", "criteria": [first]}).status_code == 422
    assert client.post(f"/courses/{course}/questions", json={
        "title": "Incomplete", "prompt": "Explain.", "question_type": "comparison", "criteria": [first]}).status_code == 422


def test_practice_list_query_counts_stay_fixed(client, database):
    course, route, points = make_route(client)
    question_id = client.post(f"/courses/{course}/questions/generate", json={"route_id": route}).json()["id"]
    engine, sessions = database
    with sessions() as db:
        rubric = db.scalar(select(PracticeQuestion.rubric).where(PracticeQuestion.id == question_id))
        db.add_all(PracticeAttempt(course_id=course, concept_id=points[0], question_id=question_id,
                                   answer_text=f"Answer {index}", self_rating="unsure", rubric_snapshot=rubric)
                   for index in range(100))
        db.commit()
    counts = []

    def count_sql(_conn, _cursor, _statement, _parameters, _context, _executemany):
        counts[-1] += 1

    event.listen(engine, "before_cursor_execute", count_sql)
    try:
        for limit in (10, 100):
            counts.append(0)
            response = client.get(f"/courses/{course}/practice-attempts?limit={limit}")
            assert response.status_code == 200, response.text
            assert len(response.json()["items"]) == limit
    finally:
        event.remove(engine, "before_cursor_execute", count_sql)
    assert counts == [3, 3]


def test_question_list_does_not_load_or_expose_rubric_for_each_row(client, database):
    course, _, points = make_route(client)
    engine, sessions = database
    with sessions() as db:
        source = db.scalar(select(KnowledgePoint.source_passage_id).where(KnowledgePoint.id == points[0]))
        material_id = db.scalar(select(SourcePassage.material_id).where(SourcePassage.id == source))
        rubric = [{"concept_id": points[0], "concept_title": "Random assignment",
                   "criterion": "Explain the treatment allocation.", "source_passage_id": source,
                   "material_id": material_id, "locator_kind": "paragraph", "locator_index": 1}]
        db.add_all(PracticeQuestion(course_id=course, route_id=None, question_type="recall",
                                    title=f"Question {index}", prompt="Explain source evidence.",
                                    rubric=rubric, provenance="student") for index in range(100))
        db.commit()
    counts = []

    def count_sql(_conn, _cursor, _statement, _parameters, _context, _executemany):
        counts[-1] += 1

    event.listen(engine, "before_cursor_execute", count_sql)
    try:
        for limit in (10, 100):
            counts.append(0)
            response = client.get(f"/courses/{course}/questions?limit={limit}")
            assert response.status_code == 200, response.text
            assert len(response.json()["items"]) == limit
            assert all("rubric" not in item and item["step_count"] == 1 for item in response.json()["items"])
    finally:
        event.remove(engine, "before_cursor_execute", count_sql)
    assert counts == [3, 3]


def test_study_context_is_scoped_and_bounded(client, database):
    course, route, points = make_route(client)
    other = client.post("/courses", json={"name": "Other"}).json()["id"]
    assert client.get(f"/courses/{other}/concepts/{points[0]}/study").status_code == 404
    engine, sessions = database
    def add_related(start, stop):
        with sessions() as db:
            source = db.scalar(select(KnowledgePoint.source_passage_id).where(KnowledgePoint.id == points[0]))
            new_points = [KnowledgePoint(course_id=course, source_passage_id=source,
                                         title=f"Related {index}", summary="Course context") for index in range(start, stop)]
            db.add_all(new_points)
            db.flush()
            db.add_all(KnowledgeRelation(course_id=course, source_id=points[0], target_id=point.id,
                                         relation_type="supports", label="supports") for point in new_points)
            db.commit()
    add_related(0, 10)
    counts = []

    def count_sql(_conn, _cursor, _statement, _parameters, _context, _executemany):
        counts[-1] += 1

    for extra in (False, True):
        if extra:
            add_related(10, 100)
        counts.append(0)
        event.listen(engine, "before_cursor_execute", count_sql)
        try:
            response = client.get(f"/courses/{course}/concepts/{points[0]}/study")
            assert response.status_code == 200, response.text
            assert len(response.json()["related"]) == (10 if not extra else 12)
            assert response.json()["practice_route_id"] == route
        finally:
            event.remove(engine, "before_cursor_execute", count_sql)
    assert counts == [4, 4]
