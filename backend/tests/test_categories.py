"""Synthetic materials only. Exercise real PostgreSQL, never launch a provider."""

import json

import pytest
from app.core.config import settings
from app.integrations import category_inference as inference
from app.integrations.llm import ProviderError
from app.persistence.models import CanvasResource, Material
from sqlalchemy import event, update

pytest_plugins = ("test_phase1",)


def course(client):
    cid = client.post("/courses", json={"name": "Category fixture"}).json()["id"]
    return cid, f"/courses/{cid}/categories"


def note(client, cid, title="Handout"):
    return client.post(
        f"/courses/{cid}/materials/text", json={"title": title, "text": "Synthetic content."}
    ).json()["id"]


def add(client, root, name="Research"):
    r = client.post(root, json={"name": name, "definition": "Methods used in this course."})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def review(client, root, pending=True):
    r = client.get(root + "/review", params={"pending": pending})
    assert r.status_code == 200, r.text
    return r.json()["items"]


def decide(client, root, rows, action="accept"):
    return client.post(root + "/review", json={"action": action, "ids": [r["id"] for r in rows]})


def run(client, root, mode="changes"):
    return client.post(root + "/analyze", json={"provider": "codex_cli", "mode": mode, "consent": True})


def fixture(monkeypatch, generate):
    monkeypatch.setattr(settings, "cloud_llm_enabled", True)

    def respond(prompt, schema, *args):
        assert "submitted_at" not in prompt and "grade_recorded" not in prompt
        data = json.loads(prompt.split("Course data:\n")[1])
        return json.dumps({"items": generate(data)})

    monkeypatch.setattr(inference, "official_cli_json", respond)


def prediction(row, target=None):
    return {
        "source_key": row["source_key"],
        "category_id": target,
        "family_only": None,
        "reason": "Synthetic response",
        "new_category": None
        if target
        else {
            "name": "Field studies",
            "family": "class",
            "definition": "Site observations",
        },
    }


def test_manual_local_only_and_course_scoping(client, database, monkeypatch):
    cid, root = course(client)
    other, foreign = course(client)
    material = note(client, cid)
    target = add(client, root)
    assert client.post(root, json={"name": " RESEARCH ", "definition": "Duplicate"}).status_code == 409
    choice = {"source_key": f"m{material}", "category_id": target}
    assert client.put(foreign + "/assignment", json=choice).status_code == 404
    assert (
        client.put(root + "/assignment", json={**choice, "category_id": add(client, foreign)}).status_code
        == 404
    )
    assert client.put(root + "/assignment", json=choice).status_code == 204
    url = f"/courses/{cid}/library"
    row = client.get(url, params={"view": "category", "purpose": target}).json()["items"][0]
    assert (row["purpose"], row["purpose_locked"]) == ("Research", True)
    assert client.get(root).json()["eligible"] == 0
    assert (
        client.patch(root + f"/{target}", json={"name": "Workshop", "definition": "Group work"}).status_code
        == 200
    )
    page = client.get(url, params={"view": "category"}).json()
    parent = page["groups"][1]
    assert parent["key"] == "reading" and not parent["children"]
    assert page["items"][0]["purpose"] == "Workshop"
    assert client.get(f"/courses/{other}/library", params={"purpose": target}).json()["matched"] == 0
    monkeypatch.setattr(settings, "cloud_llm_enabled", False)
    assert run(client, root).status_code == 403
    assert client.post(root + "/analyze", json={"provider": "codex_cli"}).status_code == 422
    fixture(monkeypatch, lambda _: pytest.fail("Locked material must never reach provider"))
    assert run(client, root, "all").json() == {"checked": 0, "proposed": 0}
    assert decide(client, root, review(client, root, False), "undo").status_code == 200
    assert client.get(url, params={"purpose": -1}).json()["matched"] == 1


@pytest.mark.parametrize("size", [10, 100])
def test_incremental_review_and_budget(client, database, monkeypatch, size):
    cid, root = course(client)
    with database[1].begin() as db:
        db.add_all(
            [
                CanvasResource(
                    course_id=cid,
                    resource_type="files",
                    external_id=str(i),
                    title=f"Sample {i}.pptx",
                    status="discovered",
                )
                for i in range(size)
            ]
        )
    library = f"/courses/{cid}/library"
    calls = []
    sql = []

    def generate(data):
        calls.append(len(data["items"]))
        return [prediction(s) for s in data["items"]]

    fixture(monkeypatch, generate)

    def count(*args):
        sql.append(args[2])

    event.listen(database[0], "before_cursor_execute", count)
    try:

        def check(name, limit):
            print("category", name, size, len(sql))
            assert len(sql) <= limit
            sql.clear()

        assert client.get(root).json()["eligible"] == size
        check("catalog", 4)
        result = run(client, root)
        assert result.json() == {"checked": size, "proposed": size}, result.text
        assert sum(calls) == size and max(calls) <= 32
        check("analysis", 14)
        rows = client.get(root + "/review?limit=100").json()["items"]
        assert len(rows) == size and all(r["before"] is None and r["after_family"] == "class" for r in rows)
        check("review", 2)
        pending = client.get(library, params={"view": "category", "review": "pending", "limit": 100}).json()
        assert pending["active"] == "reading" and pending["matched"] == pending["review_count"] == size
        assert all(i["pending_review"] and not i["purpose"] for i in pending["items"])
        check("pending", 3)
        assert client.get(root).json()["categories"] == []
        assert run(client, root).json()["checked"] == 0
        sql.clear()
        assert decide(client, root, rows).json() == {"changed": size}
        check("apply", 9)
        data = client.get(
            library, params={"view": "category", "limit": 100, "format": "pptx", "canvas_type": "files"}
        ).json()
        assert len(data["items"]) == size and data["active"] == "class"
        assert not data["groups"][1]["children"]
        assert all(item["purpose"] == "Field studies" for item in data["items"])
        check("page", 3)
        page = client.get(
            library,
            params={
                "view": "category",
                "group": "class",
                "detail": data["items"][0]["purpose_id"],
                "limit": 100,
            },
        ).json()
        assert page["detail"] == 0 and len(page["items"]) == size and not page["review_count"]
        check("single", 3)
        assert client.get(root).json()["eligible"] == 0
        assert len(client.get(root).json()["categories"]) == 1
        assert run(client, root).json()["checked"] == 0
        assert sum(calls) == size
        sql.clear()
        assert decide(client, root, rows, "undo").json() == {"changed": size}
        check("undo", 7)
        assert client.get(library, params={"purpose": -1}).json()["matched"] == size
        assert run(client, root).json()["checked"] == 0
    finally:
        event.remove(database[0], "before_cursor_execute", count)


def test_purpose_children_paging_and_parent_edit(client):
    cid, root = course(client)
    url = f"/courses/{cid}/library"

    def category(name, family):
        return client.post(root, json={"name": name, "definition": "Course activity", "family": family})

    assert category("Invalid", "made_up").status_code == 422
    case = category("Case studies", "assignments").json()["id"]
    project = category("Research project", "assignments").json()["id"]
    for i, target in enumerate((case, case, project, None)):
        mid = note(client, cid, f"Note {i}")
        if target:
            assert client.put(
                root + "/assignment", json={"source_key": f"m{mid}", "category_id": target}
            ).is_success
    query = {"view": "category", "group": "assignments", "detail": case, "limit": 1, "sort": "title"}
    result = client.get(url, params={**query, "offset": 1}).json()
    assert [(g["key"], g["count"]) for g in result["groups"]] == [
        ("syllabus", 0),
        ("assignments", 3),
        ("reading", 1),
    ]
    assert result["items"][0]["title"] == "Note 1" and result["items"][0]["purpose_locked"]
    assert result["matched"] == 4 and result["offset"] == 1
    assert client.get(url, params={**query, "offset": 2}).json()["offset"] == 0
    edit = {"name": "Projects", "definition": "Updated"}
    assert client.patch(root + f"/{case}", json=edit).json()["family"] == "assignments"
    assert client.patch(root + f"/{case}", json={**edit, "family": "exams"}).is_success
    stale = client.get(url, params=query).json()
    assert stale["detail"] == 0 and stale["items"][0]["purpose_id"] == project
    moved = client.get(url, params={**query, "group": "exams"}).json()
    assert moved["detail"] == 0 and moved["items"][0]["purpose_id"] == case
    assert moved["items"][0]["purpose_locked"]
    assert client.get(url, params={"view": "source"}).json()["groups"][0]["count"] == 4


@pytest.mark.parametrize("size", [10, 100])
def test_purpose_links_cover_filtered_parent_without_writing_categories(client, database, size):
    cid, root = course(client)
    library = f"/courses/{cid}/library"
    query = {"view": "category", "group": "reading", "limit": 100, "sort": "title"}
    with database[1].begin() as db:
        db.add_all(
            [
                CanvasResource(
                    course_id=cid,
                    resource_type="files",
                    external_id=str(i),
                    title=f"Match {i:03}.pdf",
                    status="discovered",
                )
                for i in range(size)
            ]
        )
    tags = [add(client, root, name) for name in ("Articles", "Books")]
    for title, tag in zip(("Match article", "Novel"), tags, strict=True):
        key = f"m{note(client, cid, title)}"
        assert client.put(root + "/assignment", json={"source_key": key, "category_id": tag}).is_success
    # A broad manual choice and unsorted files have no saved child, regardless of review state.
    key = f"m{note(client, cid, 'Broad only')}"
    assert client.put(
        root + "/assignment", json={"source_key": key, "category_id": None, "family_only": "reading"}
    ).is_success
    sql = []

    def count(*args):
        sql.append(args[2])

    event.listen(database[0], "before_cursor_execute", count)
    try:

        def browse(**patch):
            sql.clear()
            response = client.get(library, params={**query, **patch})
            assert response.is_success, response.text
            print("purpose navigation", size, patch, len(sql))
            assert len(sql) <= 3
            return response.json()

        page = browse(detail="auto:files")
        parent = page["groups"][1]
        assert [c["id"] for c in parent["children"]] == [*tags, "auto:files", "auto:manual_text"]
        assert [c["title"] for c in parent["children"]] == ["Articles", "Books", "Course files", "Notes"]
        assert [c["count"] for c in parent["children"]] == [1, 1, size, 1]
        assert sum(c["count"] for c in parent["children"]) == parent["count"] == size + 3
        assert page["detail"] == "auto:files" and not page["review_count"]
        notes = browse(detail="auto:manual_text")["items"]
        assert len(notes) == 1 and notes[0]["family_only"] == "reading"
        assert len({item["source_key"] for item in page["items"] + notes}) == size + 1
        assert all(
            item["purpose_id"] is None and item["family_label"] == "Readings & resources"
            for item in page["items"] + notes
        )
        assert browse(detail="auto:files", limit=5, offset=5)["items"] == page["items"][5:10]
        for tag in tags:
            named = browse(detail=tag)
            assert named["detail"] == tag and named["groups"][1] == parent
            assert [item["purpose_id"] for item in named["items"]] == [tag]
        # The remainder alone must never turn one real subcategory into a branch.
        for detail in ("auto:files", tags[0]):
            one = browse(search="Match", detail=detail, offset=2)
            assert one["detail"] == one["offset"] == 0 and not one["groups"][1]["children"]
            assert one["matched"] == size + 1
        assert browse(purpose=tags[0])["matched"] == 1
        assert browse(purpose=-1)["matched"] == size + 1
        assert browse(view="source", detail="auto:files")["detail"] == 0
        assert browse(detail="auto:announcements")["detail"] == 0
    finally:
        event.remove(database[0], "before_cursor_execute", count)
    assert len(client.get(root).json()["categories"]) == 2


def test_family_only_needs_no_new_category_and_undo_restores_parent(client, monkeypatch):
    cid, root = course(client)
    key = f"m{note(client, cid)}"
    url = f"/courses/{cid}/library?view=category"
    choice = {"source_key": key, "category_id": None, "family_only": "info", "locked": False}
    assert client.put(root + "/assignment", json={**choice, "category_id": 1}).status_code == 422
    assert client.put(root + "/assignment", json=choice).status_code == 204
    assert client.get(url).json()["active"] == "info"

    def suggest(data):
        row = data["items"][0]
        assert row["browse_family"] == "info"
        return [{**prediction(row), "family_only": "exams", "new_category": None}]

    fixture(monkeypatch, suggest)
    assert run(client, root, "all").json()["proposed"] == 1
    pending = review(client, root)
    assert pending[0]["before_family"] == "info" and pending[0]["after_family"] == "exams"
    assert client.get(url).json()["active"] == "info"
    assert decide(client, root, pending).is_success
    page = client.get(url).json()
    assert page["active"] == "exams" and page["items"][0]["family_label"] == "Exams & quizzes"
    assert not page["groups"][1]["children"] and not client.get(root).json()["categories"]
    assert decide(client, root, pending, "undo").is_success
    assert client.get(url).json()["active"] == "info"
    target = add(client, root)
    assert client.put(root + "/assignment", json={"source_key": key, "category_id": target}).is_success
    assert client.get(url).json()["items"][0]["family_only"] is None
    assert decide(client, root, review(client, root, False)[:1], "undo").is_success
    assert client.get(url).json()["active"] == "info"


def test_syllabus_entry_and_same_course_originals(client, database):
    cid, root = course(client)
    other, _ = course(client)
    url = f"/courses/{cid}/library?view=category"
    empty = client.get(url).json()
    assert empty["groups"][0]["title"] == "Syllabus" and not empty["groups"][0]["count"]
    assert not empty["items"] and not empty["active"]
    with database[1].begin() as db:
        for course_id, kind, key, title, links in (
            (cid, "syllabus", "syllabus", "Overview", [31, 31]),
            (cid, "files", "31", "A course guide.pdf", None),
            (cid, "files", "32", "Supplement.pdf", None),
            (cid, "announcements", "34", "Syllabus update", [31]),
            (other, "syllabus", "syllabus", "Separate course", [32]),
        ):
            db.add(
                CanvasResource(
                    course_id=course_id,
                    resource_type=kind,
                    external_id=key,
                    title=title,
                    file_ids=links,
                    status="ready",
                )
            )
    result = client.get(url).json()
    assert result["total"] == sum(g["count"] for g in result["groups"]) == 4
    assert result["active"] == "syllabus"
    assert [r["resource_type"] for r in result["items"]] == ["syllabus", "files"]
    filtered = client.get(url + "&canvas_type=announcements").json()
    assert filtered["active"] == "updates" and not filtered["groups"][0]["count"]
    assert client.get(url + "&search=Absent").json()["matched"] == 0
    key = result["items"][1]["source_key"]
    assert client.put(
        root + "/assignment", json={"source_key": key, "category_id": None, "family_only": "class"}
    ).is_success
    assert client.get(url).json()["groups"][0]["count"] == 1
    assert client.put(
        root + "/assignment", json={"source_key": key, "category_id": None, "family_only": "syllabus"}
    ).is_success
    assert client.get(url).json()["groups"][0]["count"] == 2


def test_changed_content_review_and_lock(client, database, monkeypatch):
    cid, root = course(client)
    mid = note(client, cid)
    with database[1].begin() as db:
        ref = CanvasResource(
            course_id=cid,
            resource_type="assignments",
            external_id="8",
            title="First",
            status="ready",
            material_id=mid,
        )
        db.add(ref)
    target = add(client, root)
    fixture(monkeypatch, lambda data: [prediction(i, target) for i in data["items"]])
    assert run(client, root).json()["checked"] == 1
    assert decide(client, root, review(client, root)).status_code == 200

    def change(**values):
        with database[1].begin() as db:
            db.execute(update(CanvasResource).where(CanvasResource.id == ref.id).values(**values))

    change(file_version="v2")
    assert run(client, root).json()["checked"] == 0
    change(title="Revised")
    fixture(monkeypatch, lambda data: [prediction(i) for i in data["items"]])
    assert run(client, root).json()["proposed"] == 1
    pending = review(client, root)
    assert pending[0]["before"] == "Research"
    change(title="Latest")
    assert not review(client, root)
    assert decide(client, root, pending).status_code == 409
    assert run(client, root).json()["proposed"] == 1
    assert decide(client, root, review(client, root), "dismiss").status_code == 200
    assert run(client, root).json()["checked"] == 0

    def intervene(data):
        assert (
            client.put(
                root + "/assignment", json={"source_key": f"r{ref.id}", "category_id": target}
            ).status_code
            == 204
        )
        return [prediction(i) for i in data["items"]]

    fixture(monkeypatch, intervene)
    assert run(client, root, "all").status_code == 409
    assert client.get(root).json()["unlocked"] == 0
    assert not review(client, root)


def test_invalid_and_failed_results_do_not_write(client, database, monkeypatch):
    cid, root = course(client)
    note(client, cid)
    for generate in (
        lambda _: [],
        lambda d: [prediction(i, 999999) for i in d["items"]],
        lambda d: [prediction(i) for i in d["items"]] * 2,
    ):
        fixture(monkeypatch, generate)
        assert run(client, root).status_code == 422
        assert not review(client, root)

    def failed(*args):
        raise ProviderError("Fixture offline")

    monkeypatch.setattr(inference, "official_cli_json", failed)
    assert run(client, root).status_code == 503
    assert client.get(root).json()["eligible"] == 1
    assert not review(client, root, False)


def test_version_changed_under_same_title_and_safe_context(client, database, monkeypatch):
    cid, root = course(client)
    mid = note(client, cid)
    locked = note(client, cid, "Private locked example")
    target = add(client, root)
    assert (
        client.put(
            root + "/assignment", json={"source_key": f"m{locked}", "category_id": target}
        ).status_code
        == 204
    )
    calls = []

    def propose(data):
        assert "Private locked example" not in json.dumps(data)
        assert ("outline" in data["context"]) == (not calls)
        assert len(data["items"]) == 1
        assert data["items"][0]["source_key"] == f"m{mid}"
        calls.append(1)
        return [prediction(i, target) for i in data["items"]]

    fixture(monkeypatch, propose)
    assert run(client, root).json()["checked"] == 1
    assert decide(client, root, review(client, root)).status_code == 200
    with database[1].begin() as db:
        db.execute(update(Material).where(Material.id == mid).values(content_sha256="a" * 64))
    assert run(client, root).json() == {"checked": 1, "proposed": 0}
    assert run(client, root).json()["checked"] == 0
    assert len(calls) == 2
    assert not review(client, root)
    assert (
        client.get(f"/courses/{cid}/library", params={"view": "category", "purpose": target}).json()[
            "matched"
        ]
        == 2
    )


def test_renaming_between_decisions_preserves_one_category(client, monkeypatch):
    cid, root = course(client)
    note(client, cid, "Site A")
    note(client, cid, "Site B")
    fixture(monkeypatch, lambda data: [prediction(i) for i in data["items"]])
    assert run(client, root).json()["proposed"] == 2
    first, other = review(client, root)
    assert decide(client, root, [first]).status_code == 200
    target = client.get(root).json()["categories"][0]["id"]
    assert (
        client.patch(
            root + f"/{target}", json={"name": "Site observation", "definition": "Updated"}
        ).status_code
        == 200
    )
    assert review(client, root)[0]["after"] == "Site observation"
    assert decide(client, root, [other]).status_code == 200
    assert len(client.get(root).json()["categories"]) == 1
    assert client.get(f"/courses/{cid}/library", params={"purpose": target}).json()["matched"] == 2
