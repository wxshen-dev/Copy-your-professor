"""Fixture timetables and real PostgreSQL. No device, Canvas or model access."""
from datetime import date, time
import pytest
from sqlalchemy import event

from app.persistence.class_context import timetable_excerpts_query
from app.persistence.class_context import modules_query, sample_text_query, plans_query, schedule_query, sources_query, notices_query
from app.persistence.models import CanvasLink, CanvasResource, Course, CourseModule, Material, ModuleItem, SourcePassage
from app.services.class_schedule import meetings, resolve_notice
from test_phase1 import client, database


def test_schedule_does_not_invent_recurring_classes():
    rows = list(meetings("""Office Hours: Tuesdays 1:00 pm - 2:00 pm
Meeting day and time: Mondays, 1:00 p.m.–3:50 p.m.
1 Aug 31 Introduction
2 Sep 7 No class
3 Sep 14 Midterm Exam
4 Sep 22 Wrong day
5 Nov
23
THANKSGIVING BREAK - No
Class Meeting
6 Nov 30 Design""", "FA2026"))
    assert [r[0] for r in rows] == [date(2026, 8, 31), date(2026, 11, 30)]
    assert rows[0][1].hour == 13 and rows[0][2].minute == 50
    assert not list(meetings("Course schedule: Fridays 9:00am - 10:00am\n11/06 1 Intro", "unknown"))
    assert not list(meetings("Due Sep 1, 2026, 11:00 am - 1:50 pm", "2026"))
    assert not list(meetings("Session 1: Topic\nFeb 31, 2026, 10:00 am - 1:00 pm", "2026"))


def test_announced_move_and_break():
    original = (1, date(2026, 10, 7), time(9), time(11), 2)
    notice = ("Session 2 moved to Tuesday, Oct 6", 18, "Tuesday, October 6, 10:00 AM – 11:00 AM")
    assert resolve_notice(original, [notice]) == (1, date(2026, 10, 6), time(10), time(11), 2, 18, "announcement")
    assert resolve_notice(original, [("No class next week", 99, "We meet on September 30.")]) is None
    assert resolve_notice(original, [("No class on 10/7", 1, "See you next week.")]) is None
    assert resolve_notice(original, [("No class on 10/8", 1, "See you next week.")])[:5] == original
    assert resolve_notice(original, [("Session 3 rescheduled", 2, "October 3")])[:5] == original


def test_notices_target_the_meeting_date_when_numbers_repeat():
    monday = (1, date(2031, 1, 6), time(9), time(11), 1)
    wednesday = (1, date(2031, 1, 8), time(9), time(11), 1)
    cancellation = ("Week 1 cancelled on Jan 6", 12, "No class on January 6")
    assert resolve_notice(monday, [cancellation], unique_number=False) is None
    assert resolve_notice(wednesday, [cancellation], unique_number=False)[:5] == wednesday
    assert resolve_notice(monday, [("No class on Jan 6, 2030", 13, "")])[:5] == monday
    move = ("Lecture 1 moved to 2031-01-07", 14, "January 7, 2031 14:00–15:00")
    assert resolve_notice(monday, [move], unique_number=False)[:5] == monday
    assert resolve_notice(monday, [move])[1:4] == (date(2031, 1, 7), time(14), time(15))


def test_multiple_meeting_days_and_explicit_times_without_term():
    rows = list(meetings("""Lectures Mon & Wed 09:00-10:15
Lab Fridays 14:00 to 16:00
Week 1: Mon, Jan 6
Week 1: Wed, Jan 8
Week 1: Friday, Jan 10
Week 2: Jan 14
Week 2: Jan 15 Due by 09:00
Week 3: Jan 20 10:00-11:00
Week 4: Jan 27 09:00-10:00 or 12:00-14:00""", "Winter 2031"))
    assert rows == [
        (date(2031, 1, 6), time(9), time(10, 15), 1),
        (date(2031, 1, 8), time(9), time(10, 15), 1),
        (date(2031, 1, 10), time(14), time(16), 1),
        (date(2031, 1, 20), time(10), time(11), 3),
    ]
    assert list(meetings("""Lecture #3: 2032-02-04 11:00-12:15
Session 5
March 4, 2032 9am – 11am
Unit 8: 03/22/2032 12:30-14:00
03/23/2032 10 am - 11 am
Week 9: March 24 12:30-14:00""", "")) == [
        (date(2032, 2, 4), time(11), time(12, 15), 3),
        (date(2032, 3, 4), time(9), time(11), 5),
        (date(2032, 3, 22), time(12, 30), time(14), 8),
    ]
    assert not list(meetings("Classes Mon 9am-10am\nClasses Mon 3pm-4pm\n1 Jan 6", "2031"))


def test_cross_course_schedule_and_map_share_actual_class_dates(client, database):
    from app.persistence.models import KnowledgePoint

    _, sessions = database
    with sessions() as db:
        ids = []
        for title in ("Ceramics", "Sound design"):
            course = Course(name=title, code="ART 2020", term="Winter 2031")
            db.add(course)
            db.flush()
            cid = course.id
            syllabus = Material(course_id=cid, title="Welcome", source_kind="canvas_html",
                                status="ready", storage_path=f"welcome/{cid}", content_sha256="a"*64, byte_size=90)
            db.add(syllabus)
            db.flush()
            db.add(CanvasResource(course_id=cid, resource_type="syllabus", external_id="1",
                                  title="Welcome", status="ready", material_id=syllabus.id))
            for i, text in enumerate(("Lecture #1", "January 6 10:00-11:00",
                                      "Lecture #2", "January 8, 2031 11:00-12:00"), 1):
                db.add(SourcePassage(material_id=syllabus.id, locator_kind="html_block", locator_index=i, text=text))
            for i, label in enumerate(("Lecture #01", "第2讲"), 1):
                module = CourseModule(course_id=cid, external_id=i, position=i, title=f"{label}: {title}")
                doc = Material(course_id=cid, title=title, source_kind="pdf", status="ready",
                               storage_path=f"notes/{cid}/{i}", content_sha256=str(i)*64, byte_size=40)
                db.add_all([module, doc])
                db.flush()
                passage = SourcePassage(material_id=doc.id, locator_kind="pdf_page", locator_index=1, text=f"{title} {i}")
                file = CanvasResource(course_id=cid, resource_type="files", external_id=str(i),
                                      title=title, status="ready", material_id=doc.id)
                db.add_all([file, passage])
                db.flush()
                db.add(ModuleItem(module_id=module.id, external_id=i, canvas_resource_id=file.id,
                                  position=1, title=title, item_type="File"))
                db.add(KnowledgePoint(course_id=cid, source_passage_id=passage.id, title=f"Concept {i}", summary=title))
            db.add(KnowledgePoint(course_id=cid, source_passage_id=passage.id, title="Saved lesson", summary=title,
                                  reference_key="review:2031-01-06:studio"))
            ids.append(cid)
        db.commit()
    for cid, name in zip(ids, ("Ceramics", "Sound design")):
        slots = client.get(f"/class-schedule?course_id={cid}").json()["slots"]
        assert [slot["module_title"] for slot in slots] == [f"Lecture #01: {name}", f"第2讲: {name}"]
        assert all(s["source"] == "syllabus" for s in slots)
        for i, slot in enumerate(slots, 1):
            ctx = client.get(f"/courses/{cid}/class-context?module_id={slot['module_id']}").json()
            assert f"{name} {i}" in ctx["background"] and len(ctx["sources"]) == 1
        graph = client.get(f"/courses/{cid}/graph?weeks=true").json()
        titles = {node["id"]: node["title"] for node in graph["nodes"]}
        assert {node["summary"] for node in graph["nodes"]} == {name}
        assert [(w["day"], [titles[k] for k in w["ids"]]) for w in graph["weeks"]] == [
            ("2031-01-06", ["Saved lesson"]), ("2031-01-08", ["Concept 2"])]


def test_week_materials_without_modules_are_scoped_to_course_and_week(client, database):
    _, sessions = database
    with sessions() as db:
        courses = [Course(name=name) for name in ("Robotics", "Dance")]
        db.add_all(courses)
        db.flush()
        for c in courses:
            for i, title in enumerate(("Week 3: Studio", "Week 30", "Week 3 cancelled", "Week 3 quiz")):
                doc = Material(course_id=c.id, title=title, source_kind="canvas_html", status="ready",
                               storage_path=f"posts/{c.id}/{i}", content_sha256=str(i)*64, byte_size=30)
                db.add(doc)
                db.flush()
                db.add_all([SourcePassage(material_id=doc.id, locator_kind="html_block", locator_index=1, text=c.name),
                            CanvasResource(course_id=c.id, resource_type="announcements", external_id=str(i),
                                           title=title, status="ready", material_id=doc.id)])
        cid = courses[0].id
        db.commit()
    path = f"/courses/{cid}/class-context"
    result = client.get(path + "?number=3").json()
    assert result["module_id"] is None and result["background"] == "Week 3: Studio\nRobotics"
    assert client.get(path).json()["background"] == ""
    assert client.get(path + "?number=4").json()["background"] == ""


def test_week_title_outranks_an_unrelated_deadline():
    from types import SimpleNamespace
    from datetime import datetime
    from app.services.class_context import match_module

    midnight = datetime(2031, 1, 6)
    previous = SimpleNamespace(id=1, title="Week 3", dates=[midnight])
    current = SimpleNamespace(id=2, title="Week #04", dates=[])
    assert match_module([previous, current], midnight, 4) == 2
    assert match_module([previous, current], None, None) is None
    current.title = "Module 4"
    assert match_module([previous, current], midnight, 4) == 1
    assert match_module([current, current], None, 4) is None


@pytest.mark.parametrize("n", [10, 100])
def test_class_context_budget(client, database, n):
    engine, sessions = database
    with sessions() as db:
        courses = [Course(name=f"Class {i}", term="Fall 2026") for i in range(n)]
        db.add_all(courses)
        db.flush()
        ids = [c.id for c in courses]
        cid = ids[0]
        modules = [CourseModule(course_id=cid, external_id=i, position=i, title=f"Week {i}") for i in range(1,n+1)]
        db.add_all(modules)
        docs = [Material(course_id=c.id, title="Course Syllabus", source_kind="pdf", status="ready",
                         storage_path=f"test/{i}", content_sha256="a"*64, byte_size=50) for i,c in enumerate(courses)]
        db.add_all(docs)
        db.flush()
        db.add_all(SourcePassage(material_id=d.id, locator_kind="pdf_page", locator_index=1,
                   text="Course schedule: Fridays 10:00am – 11:50am PST\n09/04 1 Welcome") for d in docs)
        readings = [Material(course_id=cid, title=title, source_kind="pdf", status="ready",
                             storage_path=f"read/{i}", content_sha256="b"*64, byte_size=40)
                    for i,title in enumerate(["Intro","Linked","Locked","Final Exam","Stale"])]
        readings[-1].is_current = False
        db.add_all(readings)
        db.flush()
        db.add_all(SourcePassage(material_id=d.id, locator_kind="pdf_page", locator_index=1,
                   text=f"{d.title} details teacher@example.org") for d in readings)
        files = [CanvasResource(course_id=cid, resource_type="pages" if i==0 else "files",
                 title=d.title, external_id=str(i), status="ready", material_id=d.id,
                 file_ids=[1,1] if i==0 else []) for i,d in enumerate(readings)]
        db.add_all(files)
        db.flush()
        db.add_all(ModuleItem(module_id=modules[0].id, external_id=i, canvas_resource_id=f.id,
                   position=i, title=f.title, locked=i==2, item_type="File")
                   for i,f in enumerate(files) if i!=1)
        mid = modules[0].id
        keys = [d.id for d in readings[:2]]
        db.commit()

    statements = []
    def count(*args):
        statements.append(args[2])
    event.listen(engine, "before_cursor_execute", count)
    try:
        result = client.get("/class-schedule", params={"course_id":ids})
        assert len(result.json()["slots"]) == n
        assert result.json()["slots"][0]["module_title"] == "Week 1"
        assert all(s["module_id"] is None for s in result.json()["slots"][1:])
        assert len(statements) == 4
        statements.clear()
        assert client.get(f"/courses/{cid}/map-labels?graph=true").status_code == 200
        assert len(statements) == 1
        statements.clear()
        result = client.get(f"/courses/{cid}/class-context?number=1").json()
        assert len(statements) == 4
        print("course/module count", n, "schedule 4 context",len(statements))
        assert result["module_id"] == mid and len(result["modules"]) == n
        assert {r["id"] for r in result["sources"]} == set(keys)
        assert "Linked details" in result["background"] and "@" not in result["background"]
        assert client.get(f"/courses/{ids[-1]}/class-context?module_id={mid}").status_code == 422
        assert client.get(f"/courses/{cid}/class-context?module_id={modules[-1].id}").json()["background"] == ""
    finally:
        event.remove(engine, "before_cursor_execute", count)
    if n == 100:
        with engine.connect() as conn:
            for q in [plans_query(ids), schedule_query(ids), notices_query(ids), modules_query(ids), timetable_excerpts_query(cid, keys), sources_query(cid, mid, 1), sample_text_query(cid, keys)]:
                plan = conn.exec_driver_sql("EXPLAIN (ANALYZE, BUFFERS) " + str(q.compile(
                    engine, compile_kwargs={"literal_binds": True})), execution_options={"no_parameters": True})
                print("\n".join(line[0] for line in plan))


def test_schedule_only_offers_course_canvas(client, database, monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "canvas_base_url", "https://school.example.edu/")
    _, sessions = database
    with sessions() as db:
        course = Course(name="Seminar", term="FA2026")
        db.add(course)
        db.flush()
        doc = Material(course_id=course.id, title="Course syllabus", source_kind="pdf", status="ready",
                       storage_path="test/schedule", content_sha256="a"*64, byte_size=70)
        db.add(doc)
        db.flush()
        db.add_all([CanvasLink(course_id=course.id, external_course_id=175),
                    SourcePassage(material_id=doc.id, locator_kind="pdf_page", locator_index=1,
                                  text="Course schedule: Fridays 10:00am – 11:50am PST\n09/04 1 Intro\n09/18 3 Studio")])
        cid = course.id
        db.commit()
    rows = client.get(f"/class-schedule?course_id={cid}").json()["slots"]
    assert [row["number"] for row in rows] == [1, 3]
    assert all(row["canvas_url"] == "https://school.example.edu/courses/175" and "meeting" not in row
               for row in rows)


def test_reviewed_timetable_without_syllabus_and_class_update(client, monkeypatch):
    from app.services import class_plan
    from app.contracts.study_ai import ProposedSchedule
    course = client.post("/courses", json={"name": "Seminar", "term":"Fall 2026"}).json()["id"]
    other = client.post("/courses", json={"name": "Other"}).json()["id"]
    base = f"/courses/{course}"
    quote = "Studio meets on 9 October at 9am until 11am"
    doc = client.post(base+"/materials/text",json={"title":"Handout", "text":"Long handout " * 330 + quote}).json()
    pid = client.get(base+f"/materials/{doc['id']}/passages").json()["items"][0]["id"]
    entry = dict(number=3, day="2026-10-09", start="09:00", end="11:00", passage=pid, quote=quote)
    def fixture(request, data):
        assert pid in data["passages"]
        return ProposedSchedule(classes=[entry])
    monkeypatch.setattr(class_plan, "propose_classes", fixture)
    request = {"provider":"codex_cli","permitted":True,"materials":[doc["id"]]}
    preview = client.post(base+"/class-plan/preview", json=request)
    assert preview.json() == {"classes":[entry]}
    schedule = f"/class-schedule?course_id={course}"
    assert client.get(schedule).json()["slots"] == []
    assert client.put(f"/courses/{other}/class-plan", json=preview.json()).status_code == 422
    assert client.put(base+"/class-plan", json={"classes":[dict(entry,quote="invented evidence")]}).status_code == 422
    assert client.put(base+"/class-plan", json=preview.json()).json()["saved"] == 1
    slot = client.get(schedule).json()["slots"][0]
    assert slot["source"]=="reviewed" and slot["canvas_url"] is None and slot["number"] == 3
    assert client.put(base+"/class-plan",json={"classes":[dict(entry,end=None)]}).status_code == 200
    assert client.get(schedule).json()["slots"][0]["end"] is None
    assert client.put(base+"/class-plan",json={"classes":[]}).json()["saved"]==0
    assert not client.get(schedule).json()["slots"]
