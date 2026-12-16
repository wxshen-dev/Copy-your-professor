"""Materials inventory uses the Phase 1 PostgreSQL fixtures and full HTTP serialization."""

from datetime import date, timedelta

import pytest
from sqlalchemy import event

from app.persistence.category_models import Category, MaterialCategory
from app.persistence.models import AssessmentEvent, CanvasResource, CourseModule, Material, ModuleItem, SourcePassage
from app.services.library import _week_bounds
from test_phase1 import client, database  # noqa: F401


def add_course(client):
    return client.post("/courses", json={"name": "Library fixture"}).json()["id"]


@pytest.mark.parametrize("size", [10, 100])
def test_calendar_week_and_undated_module_materials(client, database, size):
    engine, sessions = database
    cid, other = add_course(client), add_course(client)
    url = f"/courses/{cid}/library"
    start, end = _week_bounds(date.today())
    assert start.weekday() == end.weekday() == 0 and start.hour == end.hour == 0
    assert (end.date() - start.date()).days == 7
    assert client.get(url, params={"view": "week"}).json()["matched"] == 0
    with sessions.begin() as db:
        module = CourseModule(course_id=cid, external_id=1, position=1, title="A module")
        db.add(module)
        db.flush()
        dates = [start, end - timedelta(seconds=1), end, start - timedelta(seconds=1)]
        resources = []
        for n, due in enumerate(dates):
            quiz = n == 1
            title = f"Dated {n}"
            db.add(AssessmentEvent(
                course_id=cid, external_id=n+1, title=title, due_at=due,
                kind="exam" if quiz else "assignment", origin="canvas_quiz" if quiz else "canvas_assignment",
                checked_at=None if quiz else start,
            ))
            resources.append(CanvasResource(
                course_id=cid, resource_type="quizzes" if quiz else "assignments", external_id=str(n+1),
                title=title, status="ready", file_ids=[99] if n == 0 else None,
            ))
        resources.extend(CanvasResource(course_id=cid, resource_type="pages", external_id=str(i+1),
                                        title=f"Reference {i}", status="ready") for i in range(size-3))
        db.add_all(resources)
        db.add_all(CanvasResource(course_id=course, resource_type="files", external_id="99",
                                  title="Linked.pdf", status="discovered") for course in (cid, other))
        db.add(CanvasResource(course_id=cid, resource_type="pages", external_id="200",
                              title="Unrelated", status="ready"))
        db.flush()
        db.add_all(ModuleItem(module_id=module.id, canvas_resource_id=r.id, position=i,
                              external_id=i+1, title=r.title, item_type="Page", locked=False)
                   for i,r in enumerate(resources))
    queries = []

    def capture(_conn, _cursor, sql, *_):
        queries.append(sql)

    event.listen(engine, "before_cursor_execute", capture)
    try:
        page = client.get(url, params={"view": "week", "sort": "due", "limit": 100}).json()
        assert len(queries) == 3
    finally:
        event.remove(engine, "before_cursor_execute", capture)
    assert page["week_start"] == start.date().isoformat()
    assert page["total"] == page["matched"] == len(page["items"]) == size
    for offset, expected in [(-1, "Dated 3"), (1, "Dated 2"), (0, "Dated 0")]:
        adjacent = client.get(url, params={"view": "week", "week_offset": offset,
                                            "sort": "due", "search": "Dated"}).json()
        assert adjacent["week_start"] == (start.date() + timedelta(weeks=offset)).isoformat()
        assert adjacent["items"][0]["title"] == expected
        assert adjacent["matched"] == (1 if offset else 2)
    assert client.get(url, params={"view": "week", "week_offset": 2}).json()["total"] == 0
    assert client.get(url, params={"view": "week", "week_offset": 1000000}).status_code == 422
    assert [r["title"] for r in page["items"][:2]] == ["Dated 0", "Dated 1"]
    assert all(r["due_at"] is None for r in page["items"][2:])
    assert client.get(url, params={"view": "week", "format": "pdf"}).json()["matched"] == 1
    assert client.get(url, params={"view": "week", "search": "Unrelated"}).json()["matched"] == 0
    assert client.get(f"/courses/{other}/library?view=week").json()["matched"] == 0


def test_page_art_is_opt_in_and_independent_of_name_and_format(client, database):
    cid = add_course(client)
    url = f"/courses/{cid}/library"
    with database[1].begin() as db:
        art = Category(course_id=cid, name="Layout", family="info", definition="Art", origin="ai",
                       page_assets=True)
        files = [CanvasResource(course_id=cid, resource_type="files", external_id=str(i),
                                title=name, status="saved")
                 for i, name in enumerate(["Logo.png", "Research diagram.png"])]
        db.add_all([art, *files])
        db.flush()
        db.add(MaterialCategory(course_id=cid, source_key=f"r{files[0].id}", category_id=art.id, origin="ai"))
    for view in ("category", "module", "all"):
        page = client.get(url, params={"view": view}).json()
        assert page["total"] == page["matched"] == page["page_asset_count"] == 1
        assert [item["title"] for item in page["items"]] == ["Research diagram.png"]
        assert client.get(url, params={"view": view, "search": "Logo"}).json()["matched"] == 0
        page = client.get(url, params={"view": view, "include_page_assets": True, "search": "Logo"}).json()
        assert page["total"] == 2 and page["matched"] == 1
        assert page["items"][0]["title"] == "Logo.png"


def test_reading_attachments_follow_the_visible_parent(client, database):
    cid = add_course(client)
    url = f"/courses/{cid}/library"
    with database[1].begin() as db:
        week = CourseModule(course_id=cid, external_id=1, title="Week 1", position=1)
        docs = [Material(course_id=cid, title=name, source_kind=kind, status="ready",
                         storage_path=name, byte_size=1, content_sha256="0"*64)
                for name, kind in [("Readings", "canvas_html"), ("Paper.pdf", "pdf"), ("Exam.pdf", "pdf")]]
        db.add_all([week, *docs])
        db.flush()
        parent, paper, exam = rows = [
            CanvasResource(course_id=cid, resource_type="files" if n else "pages", external_id=str(n),
                           title=doc.title, status="ready", material_id=doc.id, file_ids=None if n else [1, 2, 1])
            for n, doc in enumerate(docs)]
        db.add_all(rows)
        db.flush()
        db.add(MaterialCategory(course_id=cid, source_key=f"r{exam.id}", family_only="exams", origin="user"))
        db.add(ModuleItem(module_id=week.id, canvas_resource_id=parent.id, external_id=1, position=1,
                          item_type="Page", title="Readings", locked=False))
    category = client.get(url, params={"view": "category", "group": "reading"}).json()
    assert category["total"] == 2
    assert [item["title"] for item in category["items"]] == ["Readings"]
    assert client.get(url, params={"view": "category", "group": "exams"}).json()["items"][0]["title"] == "Exam.pdf"
    assert client.get(url, params={"view": "module"}).json()["total"] == 1
    for view in ("module", "category"):
        found = client.get(url, params={"view": view, "search": "Paper"}).json()
        assert found["matched"] == 1 and found["items"][0]["resource_id"] == paper.id
    with database[1].begin() as db:
        db.get(Material, docs[0].id).status = "failed"
    assert client.get(url, params={"view": "category"}).json()["total"] == 3
    assert client.get(url, params={"view": "module"}).json()["total"] == 3


@pytest.mark.parametrize("size", [10, 100])
def test_citation_with_gaps_uses_passage_order(client, database, size):
    engine, sessions = database
    cid = add_course(client)
    with sessions.begin() as db:
        source = Material(course_id=cid, title="Scanned reading", source_kind="pdf", status="ready",
                          storage_path="fixture-sparse", byte_size=1, content_sha256="0"*64)
        db.add(source)
        db.flush()
        pages = [SourcePassage(material_id=source.id, locator_kind="pdf_page", locator_index=i*3,
                               text=f"Page {i*3}") for i in range(1, size+1)]
        db.add_all(pages)
    queries = []

    def count(_conn, _cursor, sql, *_):
        queries.append(sql)

    url = f"/courses/{cid}/materials/{source.id}/passages"
    event.listen(engine, "before_cursor_execute", count)
    try:
        result = client.get(url, params={"anchor_id": pages[-1].id}).json()
        assert result["offset"] == (size-1)//20*20 and result["total"] == size
        assert result["items"][-1]["locator_index"] == size*3
        assert len(queries) == 3
    finally:
        event.remove(engine, "before_cursor_execute", count)
    assert client.get(url, params={"anchor_id": pages[-1].id + 1}).status_code == 404
    assert client.get(url.replace(f"/{cid}/", f"/{add_course(client)}/"),
                      params={"anchor_id": pages[-1].id}).status_code == 404


def test_empty_local_and_unavailable_sources(client, database):
    cid = add_course(client)
    other = add_course(client)
    url = f"/courses/{cid}/library"
    assert client.get(url).json()["groups"] == []
    assert client.get(url, params={"limit": 101}).status_code == 422
    assert client.get(url, params={"view": "unknown"}).status_code == 422
    note = client.post(f"/courses/{cid}/materials/text",
                       json={"title": "100%_valid", "text": "Private passage text."}).json()
    files = ["Topic.PPTX", "Stats.xlsx", "Scan.pdf", "Draft.docx", "Lab.zip", "A.vtt", "Clip.mov", "one.txt"]
    with database[1].begin() as db:
        db.add_all(CanvasResource(course_id=cid, resource_type="files", external_id=str(i),
                                  title=name, status="needs_access" if i == 2 else "discovered")
                   for i, name in enumerate(files))
        db.add(Material(course_id=cid, title="Lesson", source_kind="lecture_transcript",
                        status="ready", storage_path="fixture-history", byte_size=1, content_sha256="0"*64))
        db.add(Material(course_id=cid, title="Earlier", source_kind="pdf", is_current=False,
                        status="ready", storage_path="old-pdf", byte_size=1, content_sha256="1"*64))
    assert client.get(f"/courses/{other}/library").json()["total"] == 0
    page = client.get(url).json()
    assert (page["total"], page["ready"], page["attention"], page["discovered"]) == (10, 2, 1, 7)
    assert page["module_count"] == 0
    assert [g["key"] for g in page["groups"]] == [
        "PDFs", "Slides", "Documents", "Text files", "Spreadsheets", "Lecture transcripts",
        "Notes", "Media", "Captions", "Other files",
    ]
    assert page["items"][0]["material_id"] is None
    result = client.get(url, params={"focus_id": note["id"]}).json()
    assert result["focused"]["material_id"] == note["id"]
    assert result["focused"]["category"] == "Notes"
    assert client.get(f"/courses/{other}/library", params={"focus_id": note["id"]}).json()["focused"] is None
    assert client.get(url, params={"group": "Notes", "focus_id": note["id"]}).json()["focused"] is None
    assert client.get(url, params={"origin": "classroom"}).json()["matched"] == 1
    assert client.get(url, params={"origin": "manual"}).json()["matched"] == 1
    assert client.get(url, params={"status": "attention"}).json()["matched"] == 1
    assert client.get(url, params={"status": "failed"}).json()["items"] == []
    found = client.get(url, params={"search": "%_"}).json()
    assert found["matched"] == 1 and found["items"][0]["material_id"] == note["id"]
    assert "Private passage text" not in str(found)


def test_repeated_module_links_and_unfiled_sources(client, database):
    cid = add_course(client)
    url = f"/courses/{cid}/library"
    mid = client.post(f"/courses/{cid}/materials/text", json={"title": "Article", "text": "Body"}).json()["id"]
    with database[1].begin() as db:
        source = CanvasResource(course_id=cid, resource_type="pages", external_id="article",
                                title="Article", status="ready", material_id=mid)
        modules = [CourseModule(course_id=cid, external_id=i, title=f"Week {i}", position=i) for i in (2, 1, 3)]
        db.add_all([source, *modules, CanvasResource(course_id=cid, resource_type="announcements",
                    external_id="news", title="Update", status="discovered")])
        db.flush()
        db.add_all(ModuleItem(module_id=m.id, canvas_resource_id=source.id, external_id=i, position=1,
                              title=f"Reading {i}", item_type="Page", locked=i == 1)
                   for i, m in enumerate(modules[:2]))
    page = client.get(url).json()
    assert page["total"] == 2 and page["items"][0]["modules"] == ["Week 1", "Week 2"]
    assert page["items"][0]["origin"] == "canvas"
    assert client.get(url, params={"search": "reading 0"}).json()["matched"] == 1
    page = client.get(url, params={"view": "module"}).json()
    assert page["matched"] == 2
    assert [(g["title"], g["count"]) for g in page["groups"]] == [
        ("Week 1", 1), ("Week 2", 1), ("Week 3", 0), ("Announcements", 1)]
    assert page["items"][0]["locked"] and page["items"][0]["title"] == "Reading 1"
    second = client.get(url, params={"view": "module", "group": page["groups"][1]["key"]}).json()
    assert second["items"][0]["material_id"] == mid and second["items"][0]["title"] == "Reading 0"
    assert client.get(url, params={"view": "module", "group": "Announcements"}).json()["items"][0]["title"] == "Update"


def test_module_files_follow_readable_parents_without_duplicate_positions(client, database):
    cid, other = add_course(client), add_course(client)
    url = f"/courses/{cid}/library"
    with database[1].begin() as db:
        weeks = [CourseModule(course_id=cid, external_id=i, position=i, title=f"Week {i}") for i in (1, 2, 3)]
        pages = [CanvasResource(course_id=cid, resource_type="pages", external_id=str(i),
                                title=f"Page {i}", status="ready", file_ids=[33, 33]) for i in (1, 2)]
        doc = CanvasResource(course_id=cid, resource_type="files", external_id="33",
                             title="Notes.docx", status="saved")
        foreign = CanvasResource(course_id=other, resource_type="files", external_id="33",
                                 title="Different file.pdf", status="saved")
        db.add_all([*weeks, *pages, doc, foreign])
        db.flush()
        for week in weeks:
            for i, page in enumerate(pages):
                db.add(ModuleItem(module_id=week.id, canvas_resource_id=page.id, external_id=i+1, position=i+1,
                                  item_type="Page", title=page.title, locked=week is weeks[2]))
        db.add(ModuleItem(module_id=weeks[1].id, canvas_resource_id=doc.id, external_id=3, position=3,
                          title="Direct file", item_type="File", locked=False))
    data = client.get(url, params={"view":"module"}).json()
    assert data["total"] == 3
    assert [g["count"] for g in data["groups"]] == [3, 3, 2]
    assert [item["title"] for item in data["items"]] == ["Page 1", "Notes.docx", "Page 2"]
    assert data["items"][1]["modules"] == ["Week 1", "Week 2"]
    scoped = client.get(url, params={"view":"module", "module":weeks[1].id, "format":"docx"}).json()
    assert scoped["group_count"] == scoped["matched"] == 1
    assert scoped["items"][0]["title"] == "Direct file"
    assert client.get(url, params={"view":"all", "module":weeks[2].id, "format":"docx"}).json()["matched"] == 0


@pytest.mark.parametrize("size", [10, 100])
def test_library_fixed_query_budget(client, database, size):
    engine, sessions = database
    cid = add_course(client)
    url = f"/courses/{cid}/library"
    with sessions.begin() as db:
        module = CourseModule(course_id=cid, external_id=1, title="Readings", position=1)
        sources = [CanvasResource(course_id=cid, external_id=str(i), title="Lecture.pdf",
                                  resource_type="files", status="discovered") for i in range(size)]
        db.add_all([module, *sources])
        db.flush()
        db.add_all(ModuleItem(module_id=module.id, canvas_resource_id=s.id, position=i,
                              external_id=i, title="Lecture.pdf", item_type="File") for i, s in enumerate(sources))
    queries = []

    def count(_conn, _cursor, sql, *_):
        queries.append(sql)

    event.listen(engine, "before_cursor_execute", count)
    try:
        for view in ("type", "source", "category", "module", "all"):
            queries.clear()
            response = client.get(url, params={"view": view, "limit": 100, "search": "readings"})
            assert len(response.json()["items"]) == size
            assert len(queries) == 3  # course check, group counts, selected group
            assert "storage_path" not in response.text and "content_sha256" not in response.text
        queries.clear()
        target = client.get(url, params={"view": "all", "limit": 100, "focus_id": 9999999}).json()
        assert len(target["items"]) == size and target["focused"] is None
        assert len(queries) == 4  # at most one additional lookup per citation, never per item
    finally:
        event.remove(engine, "before_cursor_execute", count)
    first = client.get(url, params={"limit": 5, "sort": "title"}).json()
    more = client.get(url, params={"limit": 5, "sort": "title", "group": first["active"], "offset": 5}).json()
    assert len({i["resource_id"] for i in first["items"] + more["items"]}) == 10
