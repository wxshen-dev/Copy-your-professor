"""Synthetic CLI outputs, real PostgreSQL requests and serialization."""
import json
from io import BytesIO
from zipfile import ZipFile
import pytest
from sqlalchemy import event

from app.core.config import settings
from app.integrations import llm
from app.persistence.models import AssessmentEvent, CanvasResource, DiscussionQuestion, Material, SourcePassage, TranscriptSegment
from app.persistence.study_sources import sample_query, map_query
from app.services.class_recap import slide_query, transcript_query
from test_phase1 import client, database
from test_phase4_live import start


def fixture_response(prompt, schema, provider, timeout_seconds, **kwargs):
    data = json.loads(prompt.split("\n", 1)[1])
    kind = schema["title"]
    if kind == "Brief":
        return json.dumps({"background": "Fixture · Volunteer recruitment limits generalization."})
    if kind in ("ClassroomAnswer", "SlideAnswer"):
        extra = {"slide_text": "Volunteers: 13 / 27"} if kind == "SlideAnswer" else {}
        return json.dumps(dict(**extra, answer_en="I would first check who volunteered.", answer_zh="先看谁自愿参加。",
                               explanation_en="The sample may exclude some groups.", explanation_zh="样本可能不具代表性。",
                               evidence_status="course_context_unverified"))
    if kind == "SlideRecap":
        return json.dumps({"highlights": [dict(segment_id=None, slide_id=int(next(iter(data["slides"]))),
            stars=2, title="Selection", title_zh="选择", takeaway="Check sampling.", takeaway_zh="核对抽样。",
            reason="Slide example", reason_zh="截图示例")]})
    if kind == "Recap":
        return json.dumps(dict(highlights=[dict(segment_id=int(next(iter(data))), stars=3,
            title="Volunteer bias", title_zh="志愿者偏差", takeaway="Compare the sample with the population.",
            takeaway_zh="比较样本与总体。", reason="Recruitment affects the claim.", reason_zh="招募影响结论。")]))
    assert kind == "MapDraft"
    assert "priorities" in schema["required"]
    fields = list(schema["properties"])
    assert fields[:3] == ["goals", "goals_zh", "priorities"]
    assert fields.index("priorities") < fields.index("nodes")
    assert "guide" in schema["$defs"]["Topic"]["required"]
    assert "class_case" in schema["$defs"]["StudyGuide"]["required"]
    assert "difficulty" in schema["$defs"]["StudyGuide"]["required"]
    assert schema["$defs"]["StudyGuide"]["properties"]["difficulty"] == {"$ref": "#/$defs/LearningDifficulty"}
    phrase = dict(en="Compare the groups", zh="比较两组")
    lesson = dict(depth="core", basis="teaching", reason=phrase, class_case=phrase,
                  difficulty=dict(level="moderate", reason=phrase),
                  scenario=phrase, reasoning=phrase, exercise=dict(mode="choice", correct=1,
                  prompt=phrase, options=[dict(label=phrase, feedback=phrase)] * 2))
    return json.dumps(dict(priorities=[dict(node="Sampling", concept=phrase, depth="core", passage=int(next(iter(data))))], cues=[dict(node="Sampling", passage=int(next(iter(data))), kind="reading",
                    quote="Sample selection.", question="Which population?", question_zh="哪个总体？",
                    expectation="Check the sampling frame.", expectation_zh="核对抽样框。"),
                dict(node="External validity", passage=int(next(iter(data))), kind="exam_mention",
                    quote="Invented exam hint", question="Really?", question_zh="真的吗？",
                    expectation="Unsupported", expectation_zh="无证据")], groups=[dict(id="g", name="Study design", name_zh="研究设计", question="What can we infer?", question_zh="能推断什么？")],
        nodes=[dict(id=s, group="g", title=s, title_zh="抽样" if s=="Sampling" else "外部效度", meaning_zh="考虑选择机制。", meaning="Consider the selection mechanism.",
                    guide=lesson if s=="Sampling" else dict(lesson, depth="exam", basis="assessment"),
                    refs=list(map(int, data))[:2],
                    parts=[dict(title="Recruitment", title_zh="招募", meaning="Who joins?", meaning_zh="谁会参与？", example="A survey", example_zh="调查")],
                    question="Who is missing?", question_zh="谁缺席了？", contrast_zh="覆盖", check_zh="如何？", answer_zh="核对招募。", contrast="Coverage", check="How?", answer="Inspect recruitment.")
               for s in ("Sampling", "External validity")],
        edges=[dict(source="Sampling", target="External validity", label="Limits generalization", label_zh="限制推广")],
        routes=[dict(question="Can we generalize?", question_zh="能推广吗？", steps=["Sampling", "External validity"])],
        goals=["Critique research"], goals_zh=["评价研究"], gaps=[], gaps_zh=[]))


@pytest.fixture
def calls(monkeypatch, tmp_path):
    import app.services.materials as materials
    monkeypatch.setattr(materials, "DATA_ROOT", tmp_path)
    monkeypatch.setattr(settings, "study_cli_enabled", True)
    seen = []

    def fake(*args, **kwargs):
        seen.append((args[0], kwargs.get("image")))
        return fixture_response(*args, **kwargs)

    monkeypatch.setattr(llm, "_run_cli_json", fake)
    return seen


consent = dict(permitted=True, provider="codex_cli")


@pytest.mark.parametrize("provider", ["codex_cli", "claude_cli"])
@pytest.mark.parametrize("depths", [("brief", "brief"), ("core", "brief"), ("core", "core")])
def test_lesson_goals_precede_depth_without_rebalancing(monkeypatch, provider, depths):
    from app.contracts.study_ai import Consent
    from app.integrations.study_ai import build_map
    from app.services.map_generation import prepare_guides, supported_cues

    passages = {1: dict(title="Lesson", kind="lecture_transcript", excerpt="Sample selection.")}
    monkeypatch.setattr(settings, "study_cli_enabled", True)

    def respond(prompt, schema, selected, timeout, **kwargs):
        assert selected == provider
        instructions, data = prompt.split("\n", 1)
        assert json.loads(data) == {"1": passages[1]}
        assert "target of instruction" in instructions and "Any level may be absent" in instructions
        result = json.loads(fixture_response(prompt, schema, selected, timeout))
        result["cues"] = []
        result["priorities"] = []
        for node, depth in zip(result["nodes"], depths, strict=True):
            guide = node["guide"]
            guide.update(depth=depth, basis="teaching" if depth == "core" else "background")
            if depth == "brief":
                guide.update(scenario=None, reasoning=None, exercise=None)
            result["priorities"].append(dict(node=node["id"], passage=1, depth=depth,
                                             concept=dict(en=node["title"], zh=node["title_zh"])))
        return json.dumps(result)

    monkeypatch.setattr(llm, "_run_cli_json", respond)
    draft = build_map(Consent(provider=provider, permitted=True), passages)
    draft.cues = supported_cues(draft, passages)
    prepare_guides(draft)
    assert tuple(n.guide.depth for n in draft.nodes) == depths
    assert tuple(p.depth for p in draft.priorities) == depths


def test_legacy_guide_has_unknown_difficulty():
    from app.contracts.study_ai import SavedGuide

    guide = SavedGuide.model_validate(dict(depth="brief", basis="background",
        reason=dict(en="Recall the term", zh="回忆术语"), scenario=None, reasoning=None, exercise=None))
    assert guide.difficulty is None


@pytest.mark.parametrize("provider", ["codex_cli", "claude_cli"])
def test_difficult_support_keeps_parts_and_practice_without_promotion(client, calls, monkeypatch, provider):
    cid, _ = start(client)
    course = f"/courses/{cid}"
    doc = client.post(course + "/materials/text", json={"title": "Design", "text": "Sample selection."}).json()
    difficulty = dict(level="challenging", reason=dict(en="Separate access from eligibility.",
                                                        zh="区分可接触性与资格。"))

    def respond(prompt, schema, selected, timeout, **kwargs):
        assert selected == provider
        assert "assess learning difficulty independently" in prompt
        result = json.loads(fixture_response(prompt, schema, selected, timeout))
        support, goal = result["nodes"]
        support["guide"].update(depth="brief", basis="background", difficulty=difficulty)
        support["parts"].append(dict(support["parts"][0], title="Eligibility", title_zh="资格",
                                     meaning="Who qualifies?", meaning_zh="谁符合条件？"))
        goal["guide"].update(depth="core", basis="teaching", difficulty=dict(
            level="straightforward", reason=dict(en="Identify the population.", zh="识别总体。")))
        result["priorities"][0]["depth"] = "brief"
        result["priorities"].append(dict(node=goal["id"], passage=goal["refs"][0], depth="core",
                                           concept=dict(en=goal["title"], zh=goal["title_zh"])))
        result["cues"] = result["cues"][:1]
        return json.dumps(result)

    monkeypatch.setattr(llm, "_run_cli_json", respond)
    url = course + "/map-review"
    review = client.post(url, json=dict(provider=provider, permitted=True, materials=[doc["id"]])).json()
    assert client.get(url).json()["draft"]["nodes"][0]["guide"]["difficulty"] == difficulty
    assert client.post(url + "/apply", json={"token": review["token"]}).is_success
    nodes = {n["title"]: n for n in client.get(course + "/graph").json()["nodes"]}
    assert nodes["Sampling"]["guide"]["depth"] == "brief"
    assert nodes["External validity"]["guide"]["depth"] == "core"
    point = client.get(course + f"/concepts/{nodes['Sampling']['id']}").json()
    assert point["study_guide"]["difficulty"] == difficulty
    assert point["study_guide"]["exercise"]["correct"] == 1
    assert [p["title"] for p in point["explanation_parts"]] == ["Recruitment", "Eligibility"]


def test_prepare_ask_recap_and_map(client, calls):
    cid, lid = start(client)
    other, lid2 = start(client)
    course, live = f"/courses/{cid}", f"/lectures/{lid}"
    doc = client.post(course + "/materials/text", json={"title": "Design", "text": "Sample selection."}).json()
    prep = dict(**consent, materials=[doc["id"]], notes="Volunteer bias", previous="")
    assert client.post(f"/courses/{other}/class-brief", json=prep).status_code == 422
    assert client.post(course + f"/class-brief?lecture_id={lid}", json=prep).is_success
    assert client.get(live + "/notes").json()["brief"]["background"].startswith("Fixture")
    seg = client.post(live + "/segments", json=dict(sequence=1, start_ms=1250, end_ms=2600,
                                                    text="Who took part in this survey?")).json()["segment"]
    question = dict(**consent, question="", image="data:image/png;base64,iVBORw0KGgo=",
                    previous_ids=[seg["id"]], share_brief=True)
    assert client.post(f"/lectures/{lid2}/discuss", json=question).status_code == 422
    assert client.post(live + "/discuss", json={**question, "permitted": False}).status_code == 422
    assert client.post(live + "/discuss", json={**question, "image": "bad"}).status_code == 422
    assert len(calls) == 1
    answer = client.post(live + "/discuss", json=question).json()
    assert answer["segment_id"] is None and answer["status"] == "answered"
    assert "Volunteer" in calls[-1][0] and seg["text"] in calls[-1][0] and calls[-1][1]
    assert client.post(live + "/recap", json=consent).status_code == 409
    client.post(live + "/end")
    assert len(calls) == 2
    slides = client.get(live + "/notes").json()["slides"]
    assert slides == [{"id": answer["id"], "text": "Volunteers: 13 / 27"}]
    client.post(f"/lectures/{lid2}/end")
    with_slide = dict(**consent, slide_ids=[answer["id"]])
    assert client.post(f"/lectures/{lid2}/recap", json=with_slide).status_code == 422
    recap = client.post(live + "/recap", json={**consent, "provider": "claude_cli"}).json()
    assert recap["highlights"][0]["start_ms"] == 1250
    assert "13 / 27" not in calls[-1][0]
    recap = client.post(live + "/recap", json=with_slide).json()
    assert "13 / 27" in calls[-1][0] and "iVBOR" not in calls[-1][0]
    assert recap["highlights"][0]["start_ms"] is None
    assert client.get(live + "/notes").json()["recap"] == recap
    assert client.get(course + "/study-sources").json()["items"][0]["id"] == doc["id"]
    choice = dict(token=recap["token"], selected=[0])
    reviewed = client.post(live + "/recap/accept", json=choice).json()
    assert client.post(live + "/recap/accept", json=choice).status_code == 409
    url = course + "/map-review"
    result = client.post(url, json=dict(**consent, materials=[doc["id"], reviewed["material_id"]]))
    assert result.status_code == 200, result.text
    assert "AI review" in calls[-1][0] and "13 / 27" in calls[-1][0]
    assert not reviewed["includes_transcript"] and seg["text"] not in calls[-1][0]
    assert not client.get(course + "/graph").json()["nodes"]
    assert result.json() == client.get(url).json()
    token = dict(token=result.json()["token"])
    assert client.post(url + "/apply", json=token).json()["added"] == 2
    assert client.post(url + "/apply", json=token).status_code == 409
    graph = client.get(course + "/graph").json()
    assert len(graph["routes"][0]["steps"]) == 2 and len(graph["relations"]) == 1
    node = graph["nodes"][0]
    assert len(result.json()["draft"]["cues"]) == 1
    assert node["signal"]["verification"] == "unverified"
    assert node["signal"]["title"] == "Which population?"
    assert node["evidence_level"] == "E0" and node["assessment_scope"] == "unknown"
    assert not graph["nodes"][1]["signal"]
    assert node["guide"]["depth"] == "core" and "exercise" not in node["guide"]
    assert graph["nodes"][1]["guide"]["depth"] == "core"  # fabricated exam cue rejected
    assert "transferable knowledge" in calls[-1][0]
    assert "lecture_transcript" in calls[-1][0]
    signal = client.get(course + "/lens").json()["items"][0]
    assert signal["concept_id"] == node["id"]
    assert not client.get(f"/courses/{other}/lens").json()["items"]
    again = client.post(url, json=dict(**consent, materials=[doc["id"], reviewed["material_id"]])).json()
    assert client.post(url + "/apply", json={"token": again["token"]}).json()["added"] == 0
    assert len(client.get(course + "/lens").json()["items"]) == 1
    assert client.patch(course + "/evidence/" + str(signal["evidence_id"]), json={"verification": "conflicted"}).is_success
    assert not client.get(course + "/graph").json()["nodes"][0]["signal"]
    labels = client.get(course + "/map-labels").json()
    assert labels["Study design"] == {"zh": "研究设计"}
    assert labels["Can we generalize?"]["zh"] == "能推广吗？"
    assert labels["Limits generalization"]["zh"] == "限制推广"
    assert "Who joins?" not in labels and "Consider the selection mechanism." not in labels
    assert client.get(course + "/map-labels?graph=true").json()["Consider the selection mechanism."]["zh"]
    assert client.get(f"/courses/{other}/map-labels").json() == {}
    path = course + f"/concepts/{node['id']}"
    point = client.get(path).json()
    assert point["study_guide"]["exercise"]["correct"] == 1
    assert point["study_guide"]["class_case"]["zh"] == "比较两组"
    assert point["study_guide"]["supplement"] == []
    assert point["translations"]["Who joins?"]["zh"] == "谁会参与？"
    assert client.get(path + "/study").json()["concept"]["translations"] == point["translations"]
    assert "translations" not in node
    assert len(client.get(course + f"/concepts/{node['id']}/references").json()) == 1
    assert client.get(f"/courses/{other}/concepts/{node['id']}/references").json() == []
    assert not client.get(f"/courses/{other}/graph").json()["nodes"]


def test_map_context_includes_only_the_selected_courses_instructor_criteria(client, database, calls):
    cid, _ = start(client)
    other, _ = start(client)
    course = f"/courses/{cid}"
    doc = client.post(course + "/materials/text", json={"title": "Seminar", "text": "Sample selection."}).json()
    with database[1]() as db:
        db.add(CanvasResource(course_id=cid, resource_type="assignments", external_id="52",
                              title="Seminar", status="ready", material_id=doc["id"]))
        for scope, name in [(cid, "Defend the sample"), (other, "Another course")]:
            db.add(AssessmentEvent(course_id=scope, external_id=52, origin="canvas_assignment",
                    title="Seminar", grading_note="Private assessment",
                    canvas_rubric=[{"description": name, "long_description": "Teacher@example.org"}]))
        db.commit()
    result = client.post(course + "/map-review", json=dict(provider="claude_cli", permitted=True, materials=[doc["id"]]))
    assert result.is_success and list(result.json()["sources"].values()) == ["Seminar"]
    prompt = calls[-1][0]
    assert "Defend the sample" in prompt and "Another course" not in prompt
    assert "Private assessment" not in prompt and "Teacher@example.org" not in prompt


def test_slides(client):
    file = BytesIO()
    with ZipFile(file, "w") as z:
        for n in [10, 2]:
            z.writestr(f"ppt/slides/slide{n}.xml", f'<slide xmlns:a="urn:x"><a:t>Slide {n}</a:t></slide>')
    assert client.post("/handouts", files={"file": ("slides.pptx", file.getvalue())}).json()["text"] == "Slide 2\nSlide 10"
    assert client.post("/handouts", files={"file": ("bad.pptx", b"bad")}).status_code == 415


@pytest.mark.parametrize("count", [10, 100])
def test_study_query_budget(client, database, calls, count):
    engine, sessions = database
    cid, lid = start(client)
    with sessions() as db:
        docs = [Material(course_id=cid, title=f"Fixture {i}", source_kind="manual_text", status="ready",
                         storage_path=f"test/{i}", content_sha256="a"*64, byte_size=30) for i in range(count)]
        db.add_all(docs)
        db.flush()
        ids = [d.id for d in docs]
        db.add_all(SourcePassage(material_id=i, locator_kind="paragraph", locator_index=1, text="Study design") for i in ids)
        db.add_all(TranscriptSegment(lecture_id=lid, sequence=i+1, start_ms=i*1000, end_ms=i*1000+500,
                                    text="Sample bias", source_kind="fixture") for i in range(count))
        slides = [DiscussionQuestion(lecture_id=lid, question_text="Slide", slide_text="Volunteers: 13 / 27",
                                     status="answered") for _ in range(count)]
        db.add_all(slides)
        db.flush()
        slide_ids = [s.id for s in slides[:50]]
        db.commit()
    client.post(f"/lectures/{lid}/end")
    statements = []

    def observe(*args):
        statements.append(args[2])

    event.listen(engine, "before_cursor_execute", observe)
    try:
        sizes = []
        for url, body in [(f"/courses/{cid}/study-sources", None),
                          (f"/courses/{cid}/map-review", dict(**consent, materials=ids)),
                          (f"/lectures/{lid}/recap", consent),
                          (f"/lectures/{lid}/notes", None),
                          (f"/lectures/{lid}/recap", dict(**consent, slide_ids=slide_ids))]:
            statements.clear()
            response = client.post(url, json=body) if body else client.get(url)
            assert response.is_success, response.text
            sizes.append(len(statements))
        print("study-sources / draft / recap / notes / slides", count, sizes)
        assert sizes == [2, 5, 6, 4, 7]
    finally:
        event.remove(engine, "before_cursor_execute", observe)
    if count == 100:
        with engine.connect() as conn:
            from app.persistence.study_sources import course_context_query
            for stmt in (course_context_query(cid, ids), sample_query(cid, ids), map_query(cid, ids, set(ids[::2])), transcript_query(lid), slide_query(lid, slide_ids)):
                query = stmt.compile(engine, compile_kwargs={"literal_binds": True})
                plan = conn.exec_driver_sql("EXPLAIN (ANALYZE, BUFFERS) " + str(query))
                print("\n".join(r[0] for r in plan))


def test_manual_class_no_capture_or_automatic_requests(client, calls, monkeypatch):
    cid = client.post("/courses", json={"name": "Class without recording"}).json()["id"]
    payload = dict(origin="manual", mode="discussion_support", provider="claude_cli",
                   permission_confirmed=True, background="A prepared class brief")
    lid = client.post(f"/courses/{cid}/lectures", json=payload).json()["id"]
    url = f"/lectures/{lid}"
    assert client.post(url+"/segments", json=dict(sequence=1, start_ms=0, end_ms=1000, text="fake")).status_code == 403
    assert client.get(url+"/notes").json()["brief"]["background"] == payload["background"]
    monkeypatch.setattr(settings, "study_cli_enabled", False)
    ask = dict(permitted=True, provider="claude_cli", question="Which sample?", previous_ids=[], share_brief=True)
    assert client.post(url+"/discuss", json=ask).status_code == 403
    assert not calls
    monkeypatch.setattr(settings, "study_cli_enabled", True)
    assert client.post(url+"/discuss", json=ask).is_success
    client.post(url+"/end")
    assert client.post(url+"/recap", json=consent).status_code == 422
    assert len(calls) == 1 and payload["background"] in calls[0][0]


@pytest.mark.parametrize("provider", ["codex_cli", "claude_cli"])
def test_native_slide_transport(monkeypatch, provider):
    import base64
    from pathlib import Path
    from types import SimpleNamespace
    monkeypatch.setattr(settings, "study_cli_enabled", True)
    monkeypatch.setattr(llm.shutil, "which", lambda name: name)
    slide = b"\x89PNG\r\n\x1a\nfixture"
    paths = []

    def fake(command, **kwargs):
        paths.append(kwargs["cwd"])
        assert "CANVAS_TOKEN" not in kwargs["env"]
        if provider == "codex_cli":
            assert Path(command[command.index("--image") + 1]).read_bytes() == slide
            Path(command[command.index("--output-last-message") + 1]).write_text("{}")
            return SimpleNamespace(returncode=0, stdout="")
        content = json.loads(kwargs["input"])["message"]["content"]
        assert base64.b64decode(content[0]["source"]["data"]) == slide
        assert content[1]["text"] == "test"
        return SimpleNamespace(returncode=0, stdout=json.dumps({"type":"result","structured_output":{}}))

    monkeypatch.setattr(llm.subprocess, "run", fake)
    assert llm.study_cli_json("test", {}, provider, 15, slide) == "{}"
    assert not paths[0].exists()


def test_full_transcript_survives_recap_and_reaches_map_only_if_selected(client, calls):
    cid, lid = start(client)
    course, live = f"/courses/{cid}", f"/lectures/{lid}"
    for i in range(1, 26):
        assert client.post(live + "/segments", json=dict(sequence=i, start_ms=i*1000,
                           end_ms=i*1000+800, text=f"Line-{i:02}")).is_success
    client.post(live + "/end")
    recap = client.post(live + "/recap", json=consent).json()
    assert recap["sampled"] is False
    assert calls[-1][0].index("Line-01") < calls[-1][0].index("Line-13") < calls[-1][0].index("Line-25")
    reviewed = client.post(live + "/recap/accept", json=dict(token=recap["token"], selected=[0],
                            include_transcript=True)).json()
    assert reviewed["includes_transcript"]
    doc = client.post(course + "/materials/text", json={"title": "Other", "text": "Sample selection."}).json()
    url = course + "/map-review"
    assert client.post(url, json=dict(**consent, materials=[doc["id"]])).is_success
    assert "Line-13" not in calls[-1][0]
    assert client.post(url, json=dict(**consent, materials=[reviewed["material_id"]])).is_success
    text = calls[-1][0]
    draft = client.get(url).json()
    assert client.post(url + "/apply", json={"token": draft["token"]}).is_success
    graph = client.get(course + "/graph?weeks=true").json()
    assert len(graph["weeks"]) == 1
    assert graph["weeks"][0]["ids"] == sorted(node["id"] for node in graph["nodes"])
    assert all(f"Line-{i:02}" in text for i in range(1,26))
    assert text.index("Line-12") < text.index("Line-13") < text.index("Line-25")


def test_quotes_outside_initial_refs_must_belong_to_current_selection():
    from types import SimpleNamespace
    from app.services.map_generation import supported_cues
    concept = SimpleNamespace(id='example', refs=list(range(1,16)))
    quote = SimpleNamespace(passage=16, node='example', quote='Follow the evidence')
    draft = SimpleNamespace(nodes=[concept], cues=[quote])
    assert not supported_cues(draft, {})
    assert not supported_cues(draft, {16:dict(excerpt='A different passage')})
    assert len(concept.refs) == 15
    assert supported_cues(draft, {16:dict(excerpt='Follow the evidence.')}) == [quote]
    assert concept.refs[-1] == 16
