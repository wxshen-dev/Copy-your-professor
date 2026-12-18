"""Authorized fixture transcript persistence and bounded PostgreSQL reads."""

from fastapi.testclient import TestClient
from sqlalchemy import event

from app.persistence.models import TranscriptSegment
from app.core.config import settings
from app.integrations.llm import ClassroomAnswer
import app.services.live as live_module
import app.services.live_audio as audio_module
from test_phase1 import client, database  # noqa: F401


def start(client: TestClient, mode: str = "discussion_support") -> tuple[int, int]:
    course = client.post("/courses", json={"name": "Live fixture"}).json()["id"]
    response = client.post(f"/courses/{course}/lectures", json={
        "mode": mode, "origin": "fixture", "permission_confirmed": True,
        "provider": "codex_cli" if mode == "discussion_support" else None,
    })
    assert response.status_code == 201, response.text
    return course, response.json()["id"]


def test_classroom_session_and_final_transcript(client: TestClient) -> None:
    course = client.post("/courses", json={"name": "No permission"}).json()["id"]
    assert client.post(f"/courses/{course}/lectures", json={"mode": "captions_only",
        "origin": "microphone", "permission_confirmed": False}).status_code == 422
    assert client.post(f"/courses/{course}/lectures", json={"mode": "captions_only",
        "origin": "fixture", "permission_confirmed": True, "provider": "codex_cli"}).status_code == 422
    course, lecture = start(client)
    first = client.post(f"/lectures/{lecture}/segments", json={"sequence": 1,
        "start_ms": 0, "end_ms": 2400, "text": "We recruited through social networks."})
    assert first.status_code == 201 and first.json()["question"] is None
    question = client.post(f"/lectures/{lecture}/segments", json={"sequence": 2,
        "start_ms": 2400, "end_ms": 5100, "text": "Does random assignment make this a true experiment?"})
    assert question.status_code == 201, question.text
    question_id = question.json()["question"]["id"]
    assert question.json()["question"]["status"] == "needs_answer"
    assert client.post(f"/lectures/{lecture}/segments", json={"sequence": 2,
        "start_ms": 2400, "end_ms": 5100, "text": "Does random assignment make this a true experiment?"}).json()["question"]["id"] == question_id
    assert client.post(f"/lectures/{lecture}/segments", json={"sequence": 2,
        "start_ms": 2400, "end_ms": 5100, "text": "Different?"}).status_code == 409
    assert client.patch(f"/lectures/{lecture}/questions/{question_id}", json={"pinned": True}).json()["pinned"] is True
    assert client.get(f"/lectures/{lecture}/segments").json()["total"] == 2
    assert client.get(f"/lectures/{lecture}/questions").json()["total"] == 1
    assert client.post(f"/lectures/{lecture}/pause").json()["status"] == "paused"
    assert client.post(f"/lectures/{lecture}/segments", json={"sequence": 3,
        "start_ms": 5100, "end_ms": 6100, "text": "Paused"}).status_code == 409
    assert client.post(f"/lectures/{lecture}/resume").json()["status"] == "running"
    ended = client.post(f"/lectures/{lecture}/end")
    assert ended.json()["status"] == "ended" and ended.json()["duration_ms"] >= 0
    assert client.post(f"/lectures/{lecture}/end").json()["duration_ms"] == ended.json()["duration_ms"]
    assert client.get(f"/lectures/{lecture}/segments").json()["items"][1]["text"].endswith("?")
    assert client.post(f"/lectures/{lecture}/segments", json={"sequence": 3,
        "start_ms": 5100, "end_ms": 6100, "text": "Too late"}).status_code == 409
    assert client.get(f"/courses/{course}/lectures").json()["total"] == 1

    _, captions = start(client, "captions_only")
    assert client.post(f"/lectures/{captions}/segments", json={"sequence": 1,
        "start_ms": 0, "end_ms": 1000, "text": "Is this an exam question?"}).json()["question"] is None


def test_after_class_excerpt_requires_review_and_preserves_provenance(client: TestClient) -> None:
    course, lecture = start(client)
    material = client.post(f"/courses/{course}/materials/text", json={"title": "Course notes", "text": "Sampling matters."}).json()
    passage = client.get(f"/courses/{course}/materials/{material['id']}/passages").json()["items"][0]
    concept = client.post(f"/courses/{course}/concepts", json={"title": "Sampling", "summary": "Selection process",
        "source_passage_id": passage["id"]}).json()
    segment = client.post(f"/lectures/{lecture}/segments", json={"sequence": 1,
        "start_ms": 2500, "end_ms": 6000, "text": "We recruited through friends."}).json()["segment"]
    route = f"/lectures/{lecture}/segments/{segment['id']}/candidate"
    proposal = {"concept_id": concept["id"], "signal_type": "lecture_emphasis",
                "title": "Sampling example", "rationale": "Review the recruitment example."}
    assert client.post(route, json=proposal).status_code == 409
    client.post(f"/lectures/{lecture}/end")
    queued = client.post(route, json=proposal)
    assert queued.status_code == 201, queued.text
    item = queued.json()
    assert item["status"] == "pending" and item["proposal"]["evidence_level"] == "E0"
    assert item["proposal"]["claim_kind"] == "student_note"
    assert "fixture text" in item["proposal"]["source_note"]
    assert item["locator_kind"] == "transcript_time" and item["source_text"] == segment["text"]
    assert client.post(route, json=proposal).json()["id"] == item["id"]
    assert client.get(f"/courses/{course}/lens").json()["total"] == 0
    altered = {**item["proposal"], "evidence_level": "E3", "claim_kind": "instructor_statement"}
    assert client.patch(f"/courses/{course}/candidates/{item['id']}", json={"proposal": altered}).status_code == 422
    assert client.patch(f"/courses/{course}/candidates/{item['id']}", json={"proposal": {
        **item["proposal"], "claim_text": "The professor said this is on the exam."}}).status_code == 422
    accepted = client.post(f"/courses/{course}/candidates/{item['id']}/accept")
    assert accepted.status_code == 200, accepted.text
    evidence = client.get(f"/courses/{course}/lens").json()["items"][0]["evidence"]
    assert evidence["verification"] == "unverified" and evidence["claim_kind"] == "student_note"


def test_transcript_query_count_stays_fixed_at_10_and_100(client: TestClient, database) -> None:
    engine, sessions = database
    _, lecture = start(client, "captions_only")
    with sessions() as db:
        db.add_all(TranscriptSegment(lecture_id=lecture, sequence=i + 1, start_ms=i * 1000,
                                     end_ms=(i + 1) * 1000, text=f"Segment {i}", source_kind="fixture")
                   for i in range(10))
        db.commit()
    statements: list[str] = []
    def count(_connection, _cursor, statement, _params, _context, _many):
        statements.append(statement)
    event.listen(engine, "before_cursor_execute", count)
    try:
        first = client.get(f"/lectures/{lecture}/segments?limit=100")
        assert first.status_code == 200 and first.json()["total"] == 10
        count_10 = len(statements)
        event.remove(engine, "before_cursor_execute", count)
        with sessions() as db:
            db.add_all(TranscriptSegment(lecture_id=lecture, sequence=i + 1, start_ms=i * 1000,
                                         end_ms=(i + 1) * 1000, text=f"Segment {i}", source_kind="fixture")
                       for i in range(10, 100))
            db.commit()
        statements.clear()
        event.listen(engine, "before_cursor_execute", count)
        second = client.get(f"/lectures/{lecture}/segments?limit=100")
        assert second.status_code == 200 and len(second.json()["items"]) == 100
        assert (count_10, len(statements)) == (3, 3)
    finally:
        event.remove(engine, "before_cursor_execute", count)


def test_question_answer_requires_enabled_official_provider(client: TestClient, monkeypatch) -> None:
    course, lecture = start(client)
    material = client.post(f"/courses/{course}/materials/text", json={
        "title": "Study note", "text": "Random assignment protects internal validity."}).json()
    passage = client.get(f"/courses/{course}/materials/{material['id']}/passages").json()["items"][0]["id"]
    assert client.post(f"/courses/{course}/concepts", json={"source_passage_id": passage,
        "title": "Random assignment", "summary": "Random assignment protects internal validity."}).status_code == 201
    segment = client.post(f"/lectures/{lecture}/segments", json={"sequence": 1,
        "start_ms": 0, "end_ms": 2000, "text": "Does random assignment protect internal validity?"}).json()
    question_id = segment["question"]["id"]
    path = f"/lectures/{lecture}/questions/{question_id}/answer"
    consent = {"permitted_discussion": True, "share_context": True}
    assert client.post(path, json=consent).status_code == 403
    calls = []
    def fixture(question: str, context: str, provider: str):
        calls.append((question, context, provider))
        return ClassroomAnswer(answer_zh="有帮助。", explanation_en="Group differences are reduced.", answer_en="Yes, random assignment helps balance groups.",
                               explanation_zh="随机分组有助于控制组间差异。",
                               evidence_status="course_context_unverified")
    monkeypatch.setattr(settings, "cloud_llm_enabled", True)
    monkeypatch.setattr(live_module, "answer_discussion", fixture)
    response = client.post(path, json=consent)
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "answered"
    assert calls and "Random assignment" in calls[0][1] and calls[0][2] == "codex_cli"
    assert client.get(f"/lectures/{lecture}/questions").json()["items"][0]["answer_en"].startswith("Yes")
    assert client.post(path, json=consent).status_code == 409


def test_local_audio_websocket_emits_partial_then_persists_final(client: TestClient, database, monkeypatch) -> None:
    _, sessions = database
    monkeypatch.setattr(audio_module, "SessionLocal", sessions)
    monkeypatch.setattr(audio_module, "transcribe_pcm", lambda _: "Is random assignment enough?")
    course = client.post("/courses", json={"name": "Audio fixture"}).json()["id"]
    lecture = client.post(f"/courses/{course}/lectures", json={"mode": "discussion_support",
        "origin": "microphone", "provider": "claude_cli", "permission_confirmed": True}).json()["id"]
    with client.websocket_connect(f"/ws/lectures/{lecture}") as socket:
        assert socket.receive_json()["type"] == "ready"
        socket.send_bytes(bytes(32_000 * 2))
        assert socket.receive_json()["type"] == "partial"
        socket.send_text("flush")
        final = socket.receive_json()
        assert final["type"] == "final" and final["question"]["status"] == "needs_answer"
        assert socket.receive_json()["type"] == "flushed"
    assert client.get(f"/lectures/{lecture}/segments").json()["items"][0]["source_kind"] == "local_asr"
    with client.websocket_connect(f"/ws/lectures/{lecture}") as socket:
        socket.receive_json()
        socket.send_bytes(bytes(32_000))
        socket.send_text("flush")
        assert socket.receive_json()["segment"]["sequence"] == 2
        assert socket.receive_json()["type"] == "flushed"
    assert client.get(f"/lectures/{lecture}/segments").json()["total"] == 2


def test_anonymous_speakers_remain_stable_in_postgresql(client: TestClient, database, monkeypatch) -> None:
    _, sessions = database
    monkeypatch.setattr(audio_module, "SessionLocal", sessions)
    course = client.post("/courses", json={"name": "Two voices"}).json()["id"]
    lecture = client.post(f"/courses/{course}/lectures", json={
        "mode": "captions_only", "origin": "microphone", "permission_confirmed": True,
    }).json()["id"]
    voice_a = [1.0] + [0.0] * 511
    voice_b = [0.0, 1.0] + [0.0] * 510
    for sequence, embedding in enumerate((voice_a, voice_a, voice_b, None), start=1):
        event = audio_module.persist_final(lecture, sequence, (sequence - 1) * 5000,
                                           sequence * 5000, f"Utterance {sequence}", embedding)
        assert event["segment"]["speaker"] == ("Speaker 1", "Speaker 1", "Speaker 2", None)[sequence - 1]
    rows = client.get(f"/lectures/{lecture}/segments").json()["items"]
    assert [row["speaker"] for row in rows] == ["Speaker 1", "Speaker 1", "Speaker 2", None]
    with sessions() as db:
        from app.persistence.models import LectureSession
        profiles = db.get(LectureSession, lecture).speaker_profiles
        assert [row["number"] for row in profiles] == [1, 2]
        assert [row["count"] for row in profiles] == [2, 1]
    assert client.post(f"/lectures/{lecture}/end").status_code == 200
    with sessions() as db:
        assert db.get(LectureSession, lecture).speaker_profiles == []
    assert [row["speaker"] for row in client.get(f"/lectures/{lecture}/segments").json()["items"]] == [
        "Speaker 1", "Speaker 1", "Speaker 2", None]


def test_first_voice_returns_after_two_other_speakers(client: TestClient, database, monkeypatch) -> None:
    from math import sqrt
    from app.persistence.models import LectureSession

    _, sessions = database
    monkeypatch.setattr(audio_module, "SessionLocal", sessions)
    course = client.post("/courses", json={"name": "Three voices"}).json()["id"]
    lecture = client.post(f"/courses/{course}/lectures", json={
        "mode": "captions_only", "origin": "microphone", "permission_confirmed": True,
    }).json()["id"]
    voices = [[float(index == voice) for index in range(512)] for voice in range(3)]
    borderline = [0.5, 0.0, 0.0, sqrt(0.75)] + [0.0] * 508
    returning = [0.72, 0.0, 0.0, sqrt(1 - 0.72 ** 2)] + [0.0] * 508
    expected = ["Speaker 1", "Speaker 2", "Speaker 3", None, "Speaker 1"]
    for sequence, (embedding, label) in enumerate(zip([*voices, borderline, returning], expected), start=1):
        saved = audio_module.persist_final(lecture, sequence, (sequence - 1) * 5000,
                                           sequence * 5000, f"Speech {sequence}", embedding)
        assert saved["segment"]["speaker"] == label
    assert [row["speaker"] for row in client.get(f"/lectures/{lecture}/segments").json()["items"]] == expected
    with sessions() as db:
        profiles = db.get(LectureSession, lecture).speaker_profiles
        assert [row["number"] for row in profiles] == [1, 2, 3]
        assert profiles[0]["count"] == 2


def test_discuss_any_turn_with_explicit_scope_and_retry(client, monkeypatch):
    _, lecture = start(client)
    _, other = start(client)
    _, captions = start(client, "captions_only")

    def add(session, i, text):
        return client.post(f"/lectures/{session}/segments", json={
            "sequence": i, "start_ms": i * 1000, "end_ms": i * 1000 + 600,
            "text": text}).json()["segment"]["id"]

    add(other, 1, "Other class")
    hidden = add(captions, 1, "Captions only")
    for i in range(1, 9):
        add(lecture, i, f"Earlier turn {i}")
    turn = add(lecture, 9, "Discuss the possible selection bias")
    add(lecture, 10, "Later turn")
    path = f"/lectures/{lecture}/segments/{turn}/question"
    assert client.post(f"/lectures/{captions}/segments/{hidden}/question").status_code == 409
    assert client.post(f"/lectures/{other}/segments/{turn}/question").status_code == 404
    question = client.post(path).json()
    assert question["id"] == client.post(path).json()["id"]
    endpoint = f"/lectures/{lecture}/questions/{question['id']}/answer"
    calls = []

    def fixture(text, context, provider):
        calls.append(context)
        if len(calls) == 1:
            raise live_module.ProviderError("Fixture failure")
        return ClassroomAnswer(answer_en="Selection matters.", answer_zh="选择很重要。",
                               explanation_en="The sample can be biased.", explanation_zh="样本可能有偏差。",
                               evidence_status="course_context_unverified")

    monkeypatch.setattr(settings, "cloud_llm_enabled", True)
    monkeypatch.setattr(live_module, "answer_discussion", fixture)
    assert client.post(endpoint).status_code == 422
    assert client.post(endpoint, json={"permitted_discussion": False}).status_code == 403
    assert not calls
    assert client.post(endpoint, json={"permitted_discussion": True}).status_code >= 500
    assert calls == [""]
    result = client.post(endpoint, json={"permitted_discussion": True, "share_context": True})
    assert result.status_code == 200
    assert calls[-1].splitlines() == [f"Prior speech: Earlier turn {i}" for i in range(3, 9)]
    assert client.post(path).json()["answer_zh"] == "选择很重要。"
    assert client.post(path).json()["explanation_en"] == "The sample can be biased."


def test_classroom_context_fixed_sql(client, database, monkeypatch):
    from app.persistence.discussion import related_concepts
    from app.persistence.models import KnowledgePoint

    engine, sessions = database
    course, lecture = start(client)
    source = client.post(f"/courses/{course}/materials/text", json={
        "title": "Fixture note", "text": "Example of sampling."}).json()
    passage = client.get(f"/courses/{course}/materials/{source['id']}/passages").json()["items"][0]["id"]
    contexts = []

    def fixture(question, context, provider):
        contexts.append(context)
        return ClassroomAnswer(answer_en="Sample.", answer_zh="样本。", explanation_zh="抽样。", explanation_en="Sampling.",
                               evidence_status="course_context_unverified")

    monkeypatch.setattr(settings, "cloud_llm_enabled", True)
    monkeypatch.setattr(live_module, "answer_discussion", fixture)
    counts = []
    for i, size in enumerate([10, 100], start=1):
        with sessions.begin() as db:
            db.add_all(KnowledgePoint(course_id=course, title=f"Sample {j}", summary="Sampling methods",
                                      source_passage_id=passage) for j in range(10 if i == 1 else 90))
        question = client.post(f"/lectures/{lecture}/segments", json={"sequence": i,
            "start_ms": (i - 1)*1000, "end_ms": i*1000, "text": "How was sampling done?"}).json()["question"]
        sql = []
        def count(_conn, _cursor, statement, *_):
            sql.append(statement)
        event.listen(engine, "before_cursor_execute", count)
        try:
            result = client.post(f"/lectures/{lecture}/questions/{question['id']}/answer",
                json={"permitted_discussion": True, "share_context": True})
            assert result.status_code == 200
            assert contexts[-1].count("Study note:") == 3
            counts.append(len(sql))
        finally:
            event.remove(engine, "before_cursor_execute", count)
    print("Discussion query count:", counts)
    assert counts[0] == counts[1] <= 9
    with engine.connect() as connection:
        stmt = related_concepts(course, "How was sampling done?").compile(dialect=engine.dialect)
        plan = connection.exec_driver_sql("EXPLAIN (ANALYZE, BUFFERS) " + str(stmt), stmt.params)
        print("\n".join(plan.scalars()))


def test_latest_turn_pages_are_chronological_without_gaps(client, database):
    _, sessions = database
    _, lecture = start(client, "captions_only")
    with sessions.begin() as db:
        db.add_all(TranscriptSegment(lecture_id=lecture, sequence=i, start_ms=i*1000, end_ms=i*1000+700,
                                     text=f"Turn {i}", source_kind="fixture") for i in range(1,106))
    path = f"/lectures/{lecture}/segments?latest=true"
    last = client.get(path).json()
    first = client.get(path + "&offset=100").json()
    assert last["total"] == first["total"] == 105
    assert [turn["sequence"] for turn in first["items"] + last["items"]] == list(range(1,106))
