"""Local excerpts for one class. No external calls, microphone access or persisted defaults."""
import re
from datetime import timedelta

from app.core.errors import UseCaseError
from app.persistence.class_context import modules_query, sources_query, sample_text_query
from app.services.courses import require_course


def match_module(modules, midnight, number):
    if midnight:
        dated = [row.id for row in modules if any(
            due and midnight <= due < midnight + timedelta(days=1) for due in row.dates)]
        if len(dated) == 1:
            return dated[0]
    numbered = [row.id for row in modules if (label := re.match(
        r"^(?:module|week|session|unit)\s*(\d+)\b", row.title.strip(), re.I)) and int(label[1]) == number]
    return numbered[0] if len(numbered) == 1 else None


def context(course_id, module_id, midnight, number, db):
    require_course(db, course_id)
    modules = db.execute(modules_query([course_id])).all()
    choices = {row.id: row.title for row in modules}
    if module_id and module_id not in choices:
        raise UseCaseError("invalid", "Choose a module from this course.")
    selected = match_module(modules, midnight, number) if module_id is None else module_id or None
    label = re.match(r"^(?:module|week|session|unit)\s*(\d+)\b", choices.get(selected, "").strip(), re.I)
    topic = int(label[1]) if label else None
    rows = db.execute(sources_query(course_id, selected, topic)).all()
    docs = {row.id: row.title for row in rows[:12]}
    samples = {key: [] for key in docs}
    if docs:
        for key, text in db.execute(sample_text_query(course_id, list(docs))):
            samples[key].append(re.sub(r"\S+@\S+", "[email]", text))
    heading = choices.get(selected, "")
    size = (3600 - len(heading)) // max(1, len(docs))
    blocks = [heading] if heading else []
    for key, title in docs.items():
        content = " ".join(samples[key])
        blocks.append((title + "\n" + " ".join(content.split()))[:size])
    return {"modules": [{"id": key, "title": value} for key, value in choices.items()],
            "module_id": selected, "background": "\n\n".join(blocks) if docs else "",
            "sources": [{"id": key, "title": value} for key, value in docs.items()],
            "more": len(rows) > 12}
