"""Exercise the full FastAPI / PostgreSQL path. Only Codex and the OS launcher are replaced."""

import io
import json
import os
from datetime import UTC
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

import pytest
import test_phase1
from app.core.config import settings
from app.integrations import llm, reference_inference
from app.persistence.category_models import MaterialCategory
from app.persistence.models import (
    AssessmentEvent,
    CanvasResource,
    Material,
    SourcePassage,
)
from app.services import learning_materials, reference_files
from sqlalchemy import event

client = test_phase1.client
database = test_phase1.database


def test_reference_opt_in_is_scoped_to_chatgpt(monkeypatch):
    monkeypatch.setattr(settings, "cloud_llm_enabled", False)
    monkeypatch.setattr(settings, "codex_references_enabled", True)
    monkeypatch.setattr(llm.shutil, "which", lambda _: "fixture-codex")
    monkeypatch.setenv("OPENAI_API_KEY", "fixture")
    monkeypatch.setenv("CODEX_API_KEY", "fixture")
    login = "API key"
    calls = []

    def fake_run(command, **kwargs):
        assert not {"OPENAI_API_KEY", "CODEX_API_KEY"}.intersection(kwargs["env"])
        calls.append(command[1])
        if command[1] == "login":
            return SimpleNamespace(returncode=0, stdout="", stderr=f"Logged in using {login}")
        assert kwargs["input"] == "fixture"
        target = Path(command[command.index("--output-last-message") + 1])
        target.write_text("{}", encoding="utf-8")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(llm.subprocess, "run", fake_run)
    with pytest.raises(llm.ProviderError, match="disabled"):
        llm.official_cli_json("fixture", {}, "codex_cli", 10)
    with pytest.raises(llm.ProviderError, match="ChatGPT"):
        llm.codex_reference_json("fixture", {})
    login = "ChatGPT"
    assert llm.codex_reference_json("fixture", {}) == "{}"
    assert calls == ["login", "login", "exec"]
    monkeypatch.setattr(settings, "codex_references_enabled", False)
    with pytest.raises(llm.ProviderError, match="disabled"):
        llm.codex_reference_json("fixture", {})


def seed(client, sessions, tmp_path, size):
    course = client.post("/courses", json={"name": "TEST · references"}).json()["id"]
    with sessions.begin() as db:
        db.add(
            AssessmentEvent(
                course_id=course,
                title="Research task",
                origin="canvas_assignment",
                activity_kind="assignment",
                external_id=50,
            )
        )
        result = []
        for i in range(size + 1):
            item = Material(
                course_id=course,
                original_name=f"file{i}.pdf",
                title="Carbon systems" if i else "Research task",
                source_kind="pdf" if i else "canvas_html",
                status="ready",
                byte_size=4,
                content_sha256=f"{i:064}",
                storage_path=f"{course}/{i}.pdf",
            )
            result.append(item)
        db.add_all(result)
        db.flush()
        for i, item in enumerate(result):
            body = "Carbon systems project. See https://example.org/guide" if not i else "Carbon systems."
            db.add(
                SourcePassage(
                    material_id=item.id,
                    locator_index=i + 1,
                    locator_kind="pdf_page" if i else "paragraph",
                    text=body,
                )
            )
            db.add(
                CanvasResource(
                    course_id=course,
                    material_id=item.id,
                    title=item.title,
                    file_ids=[1] if not i else [],
                    resource_type="files" if i else "assignments",
                    status="ready",
                    external_id=str(i or 50),
                )
            )
            p = tmp_path / item.storage_path
            p.parent.mkdir(exist_ok=True)
            p.write_bytes(body.encode("utf-8"))
        return course, [r.id for r in result]


@pytest.mark.parametrize("size", [10, 100])
def test_full_discovery_archive_and_consent(client, database, monkeypatch, tmp_path, size):
    engine, sessions = database
    monkeypatch.setattr(learning_materials, "DATA_ROOT", tmp_path)
    cid, ids = seed(client, sessions, tmp_path, size)
    other, foreign = seed(client, sessions, tmp_path, 1)
    url = f"/courses/{cid}/materials/{ids[0]}/references"
    wrong = f"/courses/{other}/materials/{ids[0]}/references"
    assert client.get(wrong).status_code == 404
    assert client.get(wrong + "/archive").status_code == 404
    assert client.post(url, json={}).status_code == 422
    monkeypatch.setattr(settings, "cloud_llm_enabled", False)
    monkeypatch.setattr(settings, "codex_references_enabled", False)
    assert not client.get(url).json()["enabled"]
    assert client.post(url, json={"consent": True}).status_code == 403
    monkeypatch.setattr(settings, "codex_references_enabled", True)
    assert client.get(url).json()["enabled"]
    calls = []

    def simulate(prompt, schema):
        catalog = json.loads(prompt.split("\n", 1)[1])["catalog"]
        assert len(catalog) == size
        assert {r["material_id"] for r in catalog} == set(ids[1:])
        calls.append(1)
        chosen = next(r for r in catalog if r["material_id"] == ids[2])
        return json.dumps(
            {
                "matches": [
                    {
                        "material_id": ids[2],
                        "passage_id": chosen["passages"][0]["id"],
                        "reason": "Background reading",
                    }
                ],
                "unmatched_titles": ["Invented title"],
            }
        )

    monkeypatch.setattr(reference_inference, "codex_reference_json", simulate)
    sql = []

    def observe(conn, cursor, statement, *args):
        sql.append(statement)

    event.listen(engine, "before_cursor_execute", observe)
    try:
        res = client.post(url, json={"consent": True})
        assert res.status_code == 200, res.text
        pack = res.json()
        assert len(sql) == 7, len(sql)
        assert pack["links"] == ["https://example.org/guide"] and not pack["unmatched_titles"]
        assert pack["items"][0]["attached"] and pack["items"][1]["page"] == 3
        assert [r["material_id"] for r in pack["items"] if r["local_match"]] == ids[3:6]
        sql.clear()
        assert client.get(url).json()["pack"] == pack
        assert len(sql) == 3
        sql.clear()
        archive = client.get(url + "/archive")
        assert len(sql) == 4 and archive.status_code == 200
        with ZipFile(io.BytesIO(archive.content)) as z:
            assert z.testzip() is None and len(z.namelist()) == len(pack["items"]) + 3
            assert b"Carbon systems project" in z.read("Assignment.txt")
            assert b"Carbon systems project" in z.read("Start here.html")
            assert b"Background reading" in z.read("References.txt")
            assert b"https://example.org/guide" in z.read("References.txt")
        assert calls == [1]
    finally:
        event.remove(engine, "before_cursor_execute", observe)
    monkeypatch.setattr(
        reference_inference,
        "codex_reference_json",
        lambda *_: json.dumps(
            {
                "matches": [
                    {
                        "material_id": foreign[1],
                        "passage_id": 1,
                        "reason": "Bad result",
                    }
                ],
                "unmatched_titles": [],
            }
        ),
    )
    assert client.post(url, json={"consent": True}).status_code == 422
    assert client.get(url).json()["pack"] == pack
    with sessions.begin() as db:
        db.get(Material, ids[2]).is_current = False
    saved = client.get(url).json()["pack"]
    assert saved["outdated"] and all(i["material_id"] != ids[2] for i in saved["items"])
    with sessions.begin() as db:
        db.query(AssessmentEvent).filter_by(course_id=cid).update({"ai_policy": "prohibited"})
    assert client.post(url, json={"consent": True}).status_code == 403


def test_exam_listed_as_canvas_assignment_is_not_searchable(client, database, monkeypatch, tmp_path):
    _, sessions = database
    monkeypatch.setattr(settings, "codex_references_enabled", True)
    monkeypatch.setattr(reference_inference, "find_sources", lambda *_: pytest.fail("Unexpected inference"))
    cid, ids = seed(client, sessions, tmp_path, 1)
    with sessions.begin() as db:
        resource = db.query(CanvasResource).filter_by(course_id=cid, material_id=ids[0]).one()
        db.add(
            MaterialCategory(course_id=cid, source_key=f"r{resource.id}", family_only="exams", origin="user")
        )
    url = f"/courses/{cid}/materials/{ids[0]}/references"
    assert client.get(url).status_code == 403
    assert client.post(url, json={"consent": True}).status_code == 403


def test_explicit_powerpoint_action(client, database, monkeypatch, tmp_path):
    _, sessions = database
    monkeypatch.setattr(learning_materials, "DATA_ROOT", tmp_path)
    cid, ids = seed(client, sessions, tmp_path, 1)
    url = f"/courses/{cid}/materials/{ids[1]}/open-slides"
    assert client.post(url, json={}).status_code == 422
    assert client.post(url, json={"consent": True}).status_code == 415
    with sessions.begin() as db:
        item = db.get(Material, ids[1])
        item.storage_path = f"{cid}/lecture.pptx"
        item.source_kind = "attachment"
        path = tmp_path / item.storage_path
        path.write_bytes(b"Fixture only")
    opened = []
    monkeypatch.setattr(reference_files.os, "startfile", lambda *a: opened.append(a), raising=False)
    response = client.post(url, json={"consent": True})
    if os.name == "nt":
        assert response.status_code == 204 and opened == [(str(path), "open")]
    else:
        assert response.status_code == 503 and not opened


def test_offline_assignment_includes_original_and_rubrics_without_model(
    client, database, monkeypatch, tmp_path
):
    _, sessions = database
    monkeypatch.setattr(learning_materials, "DATA_ROOT", tmp_path)
    monkeypatch.setattr(reference_inference, "find_sources", lambda *_: pytest.fail("Unexpected inference"))
    cid, ids = seed(client, sessions, tmp_path, 2)
    url = f"/courses/{cid}/materials/{ids[0]}/references"
    with sessions.begin() as db:
        assignment = db.query(AssessmentEvent).filter_by(course_id=cid).one()
        assignment.ai_policy = "prohibited"
        assignment.canvas_rubric = [
            {
                "description": "Clarity",
                "long_description": "Specific details",
                "points": 10,
                "ratings": [{"description": "Missing", "long_description": "No evidence", "points": 0}],
            }
        ]
        assignment.rubric_text = "Manual criterion"
        src = db.query(CanvasResource).filter_by(material_id=ids[0]).one()
        src.html_url = "https://canvas.example/courses/7/assignments/50"
        src.file_ids = [1, 99]
        linked = db.query(CanvasResource).filter_by(material_id=ids[2]).one()
        linked.resource_type = "assignments"
        linked.html_url = "https://canvas.example/courses/7/assignments/2"
        local = db.get(Material, ids[2])
        local.source_kind = "canvas_html"
        (tmp_path / local.storage_path).write_text("<div>Prior instructions</div>", encoding="utf8")
        path = tmp_path / db.get(Material, ids[0]).storage_path
        path.write_text(
            "<p>" + "A" * 13500 + "</p><p>End of long instructions</p>"
            '<a href="/courses/7/files/1/download?verifier=hiddenToken">Attachment</a>'
            '<a href="/courses/7/assignments/2">Report 1</a>'
            '<a href="https://example.org/paper">Paper</a>'
            "<script>notAllowed()</script><h3>Grading</h3><ol><li><p>Coherence</p></li></ol>",
            encoding="utf8",
        )
    assert client.get(url).json()["restricted"]
    assert client.post(url, json={"consent": True}).status_code == 403
    response = client.get(url + "/archive")
    assert response.status_code == 200
    with ZipFile(io.BytesIO(response.content)) as z:
        assert len(z.namelist()) == 6
        assert b"End of long instructions" in z.read("Assignment.txt")
        assert b"Prior instructions" in z.read(next(n for n in z.namelist() if n.startswith(f"{ids[2]}-")))
        grading = z.read("Rubric.txt").decode()
        assert grading.count("Coherence") == 1 and "Specific details" in grading
        assert "Missing (0 pts)" in grading and "No evidence" in grading and "Manual criterion" in grading
        index = z.read("Start here.html").decode()
        assert "hiddenToken" not in index and "notAllowed" not in index
        assert "https://example.org/paper" in index and "Canvas file 99" in index


def test_broad_search_keeps_title_only_and_later_review(client, database, monkeypatch, tmp_path):
    from datetime import datetime

    _, sessions = database
    monkeypatch.setattr(settings, "codex_references_enabled", True)
    cid, ids = seed(client, sessions, tmp_path, 3)
    with sessions.begin() as db:
        a = db.query(AssessmentEvent).filter_by(course_id=cid).one()
        a.due_at = datetime(2026, 1, 1, tzinfo=UTC)
        a.canvas_rubric = [{"description": "Analyze carbon systems"}]
        db.get(Material, ids[3]).title = "2026-01-07 Future review"

    def simulate(prompt, schema):
        data = json.loads(prompt.split("\n", 1)[1])
        assert set(data["assignment"]) == {"title", "instructions"}
        assert set(data["catalog"][0]) == {"material_id", "kind", "title", "attached", "passages"}
        assert ids[3] in {r["material_id"] for r in data["catalog"]}
        row = next(r for r in data["catalog"] if r["material_id"] == ids[2])
        return json.dumps(
            {
                "matches": [
                    {
                        "material_id": ids[2],
                        "passage_id": row["passages"][0]["id"],
                        "reason": "A match",
                    },
                    {
                        "material_id": ids[3],
                        "passage_id": None,
                        "reason": "Later review: useful for comparison",
                    },
                ],
                "unmatched_titles": [],
            }
        )

    monkeypatch.setattr(reference_inference, "codex_reference_json", simulate)
    url = f"/courses/{cid}/materials/{ids[0]}/references"
    pack = client.post(url, json={"consent": True})
    assert pack.status_code == 200
    items = pack.json()["items"]
    assert items[1]["page"] == 3
    assert [i["material_id"] for i in items] == ids[1:]
    assert items[2]["page"] is None and items[2]["passage_id"] is None
    assert items[2]["reason"].startswith("Later review:")
    assert client.get(url).json()["pack"] == pack.json()
