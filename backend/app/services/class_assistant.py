"""One class brief per session. User-pasted text and slides never become transcript turns."""
import base64
from sqlalchemy import select

from app.core.errors import UseCaseError
from app.integrations import study_ai
from app.persistence.models import DiscussionQuestion, TranscriptSegment
from app.services.live import get_lecture, question_read
from app.services.study_sources import excerpts


def notes(lecture_id, db):
    row = get_lecture(db, lecture_id)
    slides = []
    if row.status == "ended" and row.mode == "discussion_support":
        slides = db.execute(select(DiscussionQuestion.id, DiscussionQuestion.slide_text).where(
            DiscussionQuestion.lecture_id == lecture_id, DiscussionQuestion.slide_text.is_not(None)
        ).order_by(DiscussionQuestion.created_at.desc(), DiscussionQuestion.id.desc()).limit(51)).all()
    return {"brief": row.brief, "recap": row.recap, "more_slides": len(slides) > 50,
            "slides": [{"id": key, "text": text} for key, text in reversed(slides[:50])]}


def prepare(course_id, payload, db, lecture_id=None):
    if lecture_id:
        row = get_lecture(db, lecture_id)
        if row.course_id != course_id or row.status == "ended" or row.provider != payload.provider:
            raise UseCaseError("conflict", "Check the active lecture and provider.")
    if not payload.materials and not payload.notes:
        raise UseCaseError("invalid", "Select a source or add class notes.")
    passages = excerpts(db, course_id, payload.materials)
    db.rollback()
    result = study_ai.prepare(payload, passages).model_dump()
    if lecture_id:
        row = get_lecture(db, lecture_id)
        if row.status == "ended":
            raise UseCaseError("conflict", "Class ended before preparation finished.")
        row.brief = result
        db.commit()
    return result


def slide_bytes(data):
    if not data:
        return None
    header, _, raw = data.partition(",")
    signature = {"data:image/png;base64": b"\x89PNG\r\n\x1a\n", "data:image/jpeg;base64": b"\xff\xd8\xff"}
    try:
        image = base64.b64decode(raw, validate=True)
    except ValueError:
        image = b""
    if header not in signature or not image.startswith(signature[header]) or len(image) > 4 * 1024 * 1024:
        raise UseCaseError("invalid", "Choose a PNG or JPEG up to 4 MB.")
    return image


def ask(lecture_id, payload, db):
    row = get_lecture(db, lecture_id)
    if row.mode != "discussion_support" or row.provider != payload.provider or row.status == "ended":
        raise UseCaseError("conflict", "Start a discussion session with this provider.")
    image = slide_bytes(payload.image)
    if not payload.question and not image:
        raise UseCaseError("invalid", "Paste a question or a slide.")
    context = {}
    if payload.share_brief and row.brief:
        context["background"] = row.brief["background"]
    if payload.previous_ids:
        turns = db.scalars(select(TranscriptSegment.text).where(
            TranscriptSegment.lecture_id == lecture_id, TranscriptSegment.id.in_(payload.previous_ids))
            .order_by(TranscriptSegment.sequence)).all()
        if len(turns) != len(payload.previous_ids):
            raise UseCaseError("invalid", "These excerpts are not from this session.")
        context["prior_turns"] = turns
    db.rollback()
    result = study_ai.discuss(payload, context, image)
    fields = result.model_dump(exclude={"evidence_status"})
    slide_text = fields.pop("slide_text", None)
    saved = DiscussionQuestion(slide_text=slide_text or None, lecture_id=lecture_id, question_text=payload.question or "Slide question",
                               status="answered", **fields,
                               evidence_status="course_context_unverified" if context or image else "general_knowledge_only")
    db.add(saved)
    db.commit()
    return question_read(saved)
