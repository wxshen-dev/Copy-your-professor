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
