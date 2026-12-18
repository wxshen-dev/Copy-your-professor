"""Course-specific timetable suggestions. No inference during sync or navigation."""
from datetime import date, time
import re
from sqlalchemy import select
from sqlalchemy.orm import undefer

from app.core.errors import UseCaseError
from app.integrations.study_ai import propose_classes
from app.persistence.class_context import timetable_sources_query, timetable_excerpts_query
from app.persistence.models import Course, Material, SourcePassage



def suggestions(course_id, db):
    return [{"id": row.id, "title": row.title} for row in db.execute(timetable_sources_query(course_id))]


def redact(text):
    return re.sub(r"https?://\S+|\S+@\S+|\b(?:\+?1[-. ]?)?\(?\d{3}\)?[-. ]?\d{3,4}[-. ]?\d{3,4}\b|(?:passcode|password)\s*[:=]\s*\S+", "[private]", text, flags=re.I)


def checked(entries, passages):
    result, seen = [], set()
    for item in entries:
        try:
            key = (date.fromisoformat(item.day), time.fromisoformat(item.start))
            valid = item.end is None or key[1] < time.fromisoformat(item.end)
        except ValueError:
            valid = False
        source = passages.get(item.passage)
        if (not valid or not source or key in seen
                or " ".join(item.quote.split()) not in " ".join(source[1].split())):
            raise UseCaseError("invalid", "Check class times and sources. No changes saved.")
        seen.add(key)
        result.append(item.model_dump())
    return sorted(result, key=lambda x: (x["day"], x["start"]))


def preview(course_id, payload, db):
    if not payload.materials:
        raise UseCaseError("invalid", "Choose a source first.")
    sources = db.execute(timetable_excerpts_query(course_id, payload.materials)).all()
    if {row.doc for row in sources} != set(payload.materials):
        raise UseCaseError("invalid", "A selected source is unavailable in this course.")
    course = db.get(Course, course_id)
    term = course.term or " ".join(re.findall(r"(?:FA|SP|SU|WI)?20\d{2}", course.code or "", re.I))
    passages = {pid: [redact(title), redact(body)] for _, title, pid, body in sources}
    db.rollback()
    draft = propose_classes(payload, {"term": term, "passages": passages})
    return {"classes": checked(draft.classes, passages)}


def accept(course_id, payload, db):
    course = db.scalar(select(Course).options(undefer(Course.class_plan)).where(
        Course.id == course_id).with_for_update())
    if course is None:
        raise UseCaseError("not_found", "Course not found")
    ids = {item.passage for item in payload.classes}
    passages = {pid: (mid, redact(body)) for pid, mid, body in db.execute(
        select(SourcePassage.id, Material.id, SourcePassage.text).join(Material).where(
            Material.course_id == course_id, Material.is_current, Material.status == "ready",
            SourcePassage.id.in_(ids)))}
    entries = checked(payload.classes, passages)
    course.class_plan = [dict(day=e["day"], start=e["start"], end=e["end"], number=e["number"],
                              source_id=passages[e["passage"]][0], passage=e["passage"]) for e in entries]
    db.commit()
    return {"saved": len(entries)}
