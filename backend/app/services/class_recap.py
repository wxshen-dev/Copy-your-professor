"""Review priority is not exam scope. The server resolves every timestamp."""
from uuid import uuid4
from sqlalchemy import select, func
from sqlalchemy.orm import undefer
from app.core.errors import UseCaseError
from app.integrations import study_ai
from app.persistence.models import DiscussionQuestion, LectureSession, TranscriptSegment as Turn
from app.services.live import get_lecture
from app.services.materials import add_prepared_material, prepare_material


def locked(db, lecture_id):
    return db.scalar(select(LectureSession).where(LectureSession.id == lecture_id)
                     .options(undefer(LectureSession.recap)).with_for_update()
                     .execution_options(populate_existing=True))


def transcript_query(lecture_id):
    return select(Turn.id, Turn.start_ms, Turn.text).where(
        Turn.lecture_id == lecture_id).order_by(Turn.sequence, Turn.id).limit(6001)


def full_lesson(db, lecture_id, extra=0):
    count, size = db.execute(select(func.count(Turn.id), func.sum(func.length(Turn.text))).where(
        Turn.lecture_id == lecture_id)).one()
    if count > 6000 or (size or 0) + extra > 240000:
        raise UseCaseError("invalid", "This full transcript exceeds one request. Use a shorter session or fewer slides.")
    return db.execute(transcript_query(lecture_id)).all() if count else []


def stamp(ms):
    sec = ms // 1000
    return f"{sec // 3600:02}:{sec // 60 % 60:02}:{sec % 60:02}"


def transcript_blocks(rows):
    # Keep adjacent speech together. Each published passage can be cited in Materials.
    block = []
    for _, ms, text in rows:
        block.append(f"[{stamp(ms)}] {' '.join(text.split())}")
        if len(block) == 12:
            yield "\n".join(block)
            block = []
    if block:
        yield "\n".join(block)


def slide_query(lecture_id, ids):
    return select(DiscussionQuestion.id, DiscussionQuestion.slide_text).where(
        DiscussionQuestion.lecture_id == lecture_id, DiscussionQuestion.id.in_(ids),
        DiscussionQuestion.slide_text.is_not(None)).order_by(DiscussionQuestion.id)


def generate(lecture_id, payload, db):
    row = get_lecture(db, lecture_id)
    if row.status != "ended" or (row.recap or {}).get("material_id"):
        raise UseCaseError("conflict", "Only ended classes without a published recap can be summarized.")
    slides = dict(db.execute(slide_query(lecture_id, payload.slide_ids)).all()) if payload.slide_ids else {}
    if len(slides) != len(payload.slide_ids):
        raise UseCaseError("invalid", "Select screenshots from this session only.")
    rows = full_lesson(db, lecture_id, sum(map(len, slides.values())))
    total = len(rows)
    if not total and not slides:
        raise UseCaseError("invalid", "No transcript or selected screenshot text to summarize.")
    selected = {key: body for key, _, body in rows}
    times = {key: ms for key, ms, _ in rows}
    timeline = {key: f"[{stamp(ms)}] {body}" for key, ms, body in rows}
    db.rollback()
    highlights = study_ai.recap(payload, timeline, slides).highlights
    resolved = []
    for point in sorted(highlights, key=lambda x: -x.stars):
        turn = point.segment_id
        slide = getattr(point, "slide_id", None)
        if ((turn is None and slide is None) or (turn is not None and turn not in selected)
                or (slide is not None and slide not in slides)):
            raise UseCaseError("invalid", "Could not match a highlight to its class source.")
        resolved.append(dict(point.model_dump(), start_ms=times.get(turn), excerpt=selected.get(turn),
                             slide_text=slides.get(slide)))
    if not resolved:
        raise UseCaseError("invalid", "No supported highlights returned. The previous review was kept.")
    result = {"token": uuid4().hex, "provider": payload.provider, "total": total,
              "sampled": False,
              "highlights": resolved}
    row = locked(db, lecture_id)
    if (row.recap or {}).get("material_id"):
        raise UseCaseError("conflict", "Already added to Knowledge.")
    row.recap = result
    db.commit()
    return result


def accept(lecture_id, payload, db):
    row = get_lecture(db, lecture_id)
    result = row.recap or {}
    if result.get("token") != payload.token or result.get("material_id"):
        raise UseCaseError("conflict", "This recap changed. Reopen the session.")
    if any(i < 0 or i >= len(result["highlights"]) for i in payload.selected):
        raise UseCaseError("invalid", "Check the selected highlights.")
    blocks = []
    for i in sorted(set(payload.selected)):
        p = result["highlights"][i]
        origin = f"AI review • lecture {lecture_id} • priority {p['stars']}/3"
        if p.get("slide_text"):
            text = " ".join(p["slide_text"].split())
            blocks.append(f"{origin}\nAI-read screenshot #{p['slide_id']} (unverified) • {p['title']}\n{text}")
        if p.get("segment_id") is not None:
            origin += f" • {stamp(p['start_ms'])}\nUnverified transcript #{p['segment_id']}: {p['excerpt']}"
        blocks.append(f"{origin}\n{p['title']} — {p['takeaway']}\n{p['reason']}")
    if payload.include_transcript:
        timeline = full_lesson(db, lecture_id)
        if not row.permission_confirmed or not timeline:
            raise UseCaseError("invalid", "No authorized transcript for this session.")
        blocks = [*transcript_blocks(timeline), *blocks]
    cid = row.course_id
    prefix = "TEST FIXTURE · " if row.origin == "fixture" else ""
    kind = "Transcript + review" if payload.include_transcript else "AI class review"
    title = f"{prefix}{kind} · {row.started_at:%Y-%m-%d} · #{lecture_id}"
    db.rollback()
    prepared = prepare_material(cid, title, "\n\n".join(blocks).encode(), "manual_text", None)
    from app.services.materials import DATA_ROOT
    try:
        row = locked(db, lecture_id)
        if row.recap != result:
            raise UseCaseError("conflict", "The review changed. Reload the session.")
        material = add_prepared_material(db, cid, prepared)
        material.source_kind = "lecture_transcript"
        row.recap = {**result, "material_id": material.id, "selected": payload.selected,
                     "includes_transcript": payload.include_transcript}
        db.commit()
    except Exception:
        db.rollback()
        (DATA_ROOT / prepared.relative).unlink(missing_ok=True)
        raise
    return row.recap
