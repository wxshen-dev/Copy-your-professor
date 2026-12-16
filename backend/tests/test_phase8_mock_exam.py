"""A mock exam snapshots only explicitly included, sourced questions."""

from sqlalchemy import event, select
from app.persistence.models import MockExamRun

from test_phase1 import client, database  # noqa: F401
from test_phase6_practice import make_route


def setup_exam(client):
    course, route, points = make_route(client)
    question = client.post(f"/courses/{course}/questions/generate", json={"route_id": route}).json()["id"]
    exam = client.post(f"/courses/{course}/assessments", json={"title": "Methods mock", "rules_source": "User-set scope in this workspace"})
    assert exam.status_code == 201, exam.text
    exam_id = exam.json()["id"]
    for point in points:
        updated = client.patch(f"/assessments/{exam_id}/topics/{point}", json={
            "scope": "in", "importance": "high", "reason": "User-set exam practice scope"})
        assert updated.status_code == 200, updated.text
    return course, exam_id, question, points


def test_mock_exam_gate_snapshot_answers_and_reveal(client, database):
    course, exam_id, question_id, points = setup_exam(client)
    other = client.post(f"/courses/{course}/assessments", json={"title": "No rules"}).json()["id"]
    assert client.post(f"/assessments/{other}/mock-exams", json={}).status_code == 422
    created = client.post(f"/assessments/{exam_id}/mock-exams", json={"question_count": 5})
    assert created.status_code == 201, created.text
    run = created.json()
    assert len(run["questions"]) == 1 and run["questions"][0]["id"] == question_id
    assert run["questions"][0]["rubric"] is None
    assert client.get(f"/mock-exams/{run['id']}").json()["questions"][0]["rubric"] is None
    assert client.post(f"/mock-exams/{run['id']}/submit").status_code == 422
    saved = client.put(f"/mock-exams/{run['id']}/answers/{question_id}", json={"answer_text": "My answer"})
    assert saved.status_code == 200 and saved.json()["answers"][str(question_id)] == "My answer"
    assert saved.json()["questions"][0]["rubric"] is None
    assert client.get(f"/mock-exams/{run['id']}").json()["answers"][str(question_id)] == "My answer"
    submitted = client.post(f"/mock-exams/{run['id']}/submit")
    assert submitted.status_code == 200 and len(submitted.json()["questions"][0]["rubric"]) == 2
    assert client.put(f"/mock-exams/{run['id']}/answers/{question_id}", json={"answer_text": "Changed"}).status_code == 422
    assert client.post(f"/mock-exams/{run['id']}/submit").status_code == 422
    assert client.get(f"/assessments/{exam_id}/mock-exams").json()["items"][0]["answered_count"] == 1
    # The old run retains its rubric even if the exam topic is later excluded.
    client.patch(f"/assessments/{exam_id}/topics/{points[1]}", json={
        "scope": "out", "importance": "high", "reason": "User revised the scope"})
    assert client.post(f"/assessments/{exam_id}/mock-exams", json={}).status_code == 422
    assert len(client.get(f"/mock-exams/{run['id']}").json()["questions"][0]["rubric"]) == 2


def test_mock_exam_list_stays_bounded(client, database):
    _, exam_id, _, _ = setup_exam(client)
    for _ in range(10):
        assert client.post(f"/assessments/{exam_id}/mock-exams", json={}).status_code == 201
    engine, sessions = database
    counts = []
    recording = [True]

    def count(_conn, _cursor, _statement, _parameters, _context, _executemany):
        if recording[0]:
            counts[-1] += 1

    event.listen(engine, "before_cursor_execute", count)
    try:
        counts.append(0)
        response = client.get(f"/assessments/{exam_id}/mock-exams")
        assert response.status_code == 200 and len(response.json()["items"]) == 10
        recording[0] = False
        with sessions() as db:
            first = db.scalar(select(MockExamRun).where(MockExamRun.assessment_id == exam_id).limit(1))
            db.add_all(MockExamRun(course_id=first.course_id, assessment_id=exam_id,
                                   status="in_progress", rules_note=first.rules_note,
                                   questions=first.questions, answers={}, question_count=first.question_count,
                                   answered_count=0) for _ in range(90))
            db.commit()
        recording[0] = True
        counts.append(0)
        response = client.get(f"/assessments/{exam_id}/mock-exams")
        assert response.status_code == 200 and response.json()["total"] == 100
        assert len(response.json()["items"]) == 50
    finally:
        event.remove(engine, "before_cursor_execute", count)
    assert counts == [3, 3]
