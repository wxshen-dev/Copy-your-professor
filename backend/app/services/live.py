"""Live use cases and query behavior."""

from app.core.errors import UseCaseError


from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Literal

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from app.persistence.discussion import recent_turns, related_concepts
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.services.courses import require_course
from app.services.materials import DATA_ROOT
from app.contracts.candidates import SignalProposal
from app.services.candidates import read as candidate_read
from app.integrations.llm import ProviderError, answer_discussion
from app.core.config import settings
from app.persistence.models import CandidateChange, DiscussionQuestion, KnowledgePoint, LectureSession, Material, ProcessingRun, SourcePassage, TranscriptSegment


from app.contracts.live import SegmentInput

def get_lecture(db: Session, lecture_id: int) -> LectureSession:
    lecture = db.get(LectureSession, lecture_id)
    if lecture is None:
        raise UseCaseError("not_found", "Lecture not found")
    return lecture


def lecture_read(row: LectureSession) -> dict[str, object]:
    return {"id": row.id, "course_id": row.course_id, "status": row.status, "mode": row.mode,
            "origin": row.origin, "provider": row.provider, "permission_confirmed": row.permission_confirmed,
            "started_at": row.started_at, "paused_at": row.paused_at, "ended_at": row.ended_at,
            "paused_total_ms": row.paused_total_ms, "duration_ms": row.duration_ms}


def segment_read(row: TranscriptSegment) -> dict[str, object]:
    return {"id": row.id, "lecture_id": row.lecture_id, "sequence": row.sequence,
            "start_ms": row.start_ms, "end_ms": row.end_ms, "text": row.text,
            "speaker": row.speaker, "source_kind": row.source_kind, "created_at": row.created_at.isoformat()}


def question_read(row: DiscussionQuestion) -> dict[str, object]:
    return {"id": row.id, "lecture_id": row.lecture_id, "segment_id": row.segment_id,
            "question_text": row.question_text, "status": row.status, "answer_en": row.answer_en,
            "answer_zh": row.answer_zh, "explanation_en": row.explanation_en,
            "explanation_zh": row.explanation_zh, "evidence_status": row.evidence_status,
            "error": row.error, "pinned": row.pinned, "created_at": row.created_at.isoformat()}


def start_lecture(course_id, payload, db):
    require_course(db, course_id)
    if payload.origin == "manual" and payload.mode != "discussion_support":
        raise UseCaseError("invalid", "A question-only session requires discussion mode")
    if not payload.permission_confirmed:
        raise UseCaseError("invalid", "Confirm that this recording or transcript is permitted")
    if payload.mode == "captions_only" and payload.provider is not None:
        raise UseCaseError("invalid", "Captions-only sessions cannot request an answer provider")
    if payload.mode == "discussion_support" and payload.provider is None:
        raise UseCaseError("invalid", "Choose an answer provider for discussion support")
    row = LectureSession(course_id=course_id, status="running", mode=payload.mode,
                         provider=payload.provider, origin=payload.origin, permission_confirmed=True,
                         brief={"background": payload.background} if payload.background and payload.provider else None)
    db.add(row)
    db.commit()
    db.refresh(row)
    return lecture_read(row)


def list_lectures(course_id, limit, offset, db):
    require_course(db, course_id)
    total = db.scalar(select(func.count(LectureSession.id)).where(LectureSession.course_id == course_id)) or 0
    rows = db.scalars(select(LectureSession).where(LectureSession.course_id == course_id)
                      .order_by(LectureSession.started_at.desc(), LectureSession.id.desc())
                      .limit(limit).offset(offset)).all()
    return {"items": [lecture_read(row) for row in rows], "total": total}


def read_lecture(lecture_id, db):
    return lecture_read(get_lecture(db, lecture_id))


def pause_lecture(lecture_id, db):
    row = get_lecture(db, lecture_id)
    if row.status != "running":
        raise UseCaseError("conflict", "Only a running lecture can be paused")
    row.status = "paused"
    row.paused_at = datetime.now(timezone.utc)
    db.commit()
    return lecture_read(row)


def resume_lecture(lecture_id, db):
    row = get_lecture(db, lecture_id)
    if row.status != "paused" or row.paused_at is None:
        raise UseCaseError("conflict", "Only a paused lecture can resume")
    row.paused_total_ms += max(0, int((datetime.now(timezone.utc) - row.paused_at).total_seconds() * 1000))
    row.status = "running"
    row.paused_at = None
    db.commit()
    return lecture_read(row)


def end_lecture(lecture_id, db):
    row = get_lecture(db, lecture_id)
    if row.status == "ended":
        return lecture_read(row)
    now = datetime.now(timezone.utc)
    if row.paused_at is not None:
        row.paused_total_ms += max(0, int((now - row.paused_at).total_seconds() * 1000))
    row.status = "ended"
    row.speaker_profiles = []
    row.paused_at = None
    row.ended_at = now
    row.duration_ms = max(0, int((now - row.started_at).total_seconds() * 1000) - row.paused_total_ms)
    db.commit()
    return lecture_read(row)


def add_final_segment(db: Session, lecture: LectureSession, payload: SegmentInput,
                      source_kind: Literal["fixture", "local_asr"]) -> tuple[TranscriptSegment, DiscussionQuestion | None]:
    if lecture.status != "running":
        raise UseCaseError("conflict", "Lecture is not running")
    if payload.end_ms <= payload.start_ms or not payload.text.strip():
        raise UseCaseError("invalid", "Final segment needs nonempty text and a positive interval")
    existing = db.scalar(select(TranscriptSegment).where(TranscriptSegment.lecture_id == lecture.id,
                                                        TranscriptSegment.sequence == payload.sequence))
    if existing is not None:
        if (existing.start_ms, existing.end_ms, existing.text) != (payload.start_ms, payload.end_ms, payload.text.strip()):
            raise UseCaseError("conflict", "Sequence already has different final text")
        question = db.scalar(select(DiscussionQuestion).where(DiscussionQuestion.segment_id == existing.id))
        return existing, question
    last = db.scalar(select(TranscriptSegment).where(TranscriptSegment.lecture_id == lecture.id)
                     .order_by(TranscriptSegment.sequence.desc()).limit(1))
    if last is not None and (payload.sequence <= last.sequence or payload.start_ms < last.end_ms):
        raise UseCaseError("conflict", "Final segments must be ordered without overlap")
    row = TranscriptSegment(lecture_id=lecture.id, sequence=payload.sequence,
                            start_ms=payload.start_ms, end_ms=payload.end_ms,
                            text=payload.text.strip(), speaker=payload.speaker, source_kind=source_kind)
    db.add(row)
    db.flush()
    question = None
    if lecture.mode == "discussion_support" and row.text.rstrip().endswith(("?", "？")):
        question = DiscussionQuestion(lecture_id=lecture.id, segment_id=row.id,
                                      question_text=row.text, status="needs_answer")
        db.add(question)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise UseCaseError("conflict", "Concurrent final segment conflict") from error
    db.refresh(row)
    if question is not None:
        db.refresh(question)
    return row, question


def add_fixture_segment(lecture_id, payload, db):
    lecture = get_lecture(db, lecture_id)
    if lecture.origin != "fixture":
        raise UseCaseError("forbidden", "Text fixture input is restricted to labeled fixture sessions")
    row, question = add_final_segment(db, lecture, payload, "fixture")
    return {"segment": segment_read(row), "question": question_read(question) if question else None}


def list_segments(lecture_id, limit, offset, db, latest=False):
    get_lecture(db, lecture_id)
    total = db.scalar(select(func.count(TranscriptSegment.id)).where(TranscriptSegment.lecture_id == lecture_id)) or 0
    order = (TranscriptSegment.start_ms, TranscriptSegment.id)
    if latest:
        order = tuple(column.desc() for column in order)
    rows = db.scalars(select(TranscriptSegment).where(TranscriptSegment.lecture_id == lecture_id)
                      .order_by(*order)
                      .limit(limit).offset(offset)).all()
    if latest:
        rows.reverse()
    return {"items": [segment_read(row) for row in rows], "total": total}


def review_transcript_segment(lecture_id, segment_id, payload, db):
    lecture = get_lecture(db, lecture_id)
    if lecture.status != "ended":
        raise UseCaseError("conflict", "End the lecture before reviewing transcript evidence")
    segment = db.scalar(select(TranscriptSegment).where(TranscriptSegment.id == segment_id,
                                                       TranscriptSegment.lecture_id == lecture_id))
    if segment is None:
        raise UseCaseError("not_found", "Transcript segment not found in this lecture")
    if db.scalar(select(KnowledgePoint.id).where(KnowledgePoint.id == payload.concept_id,
                                                 KnowledgePoint.course_id == lecture.course_id)) is None:
        raise UseCaseError("invalid", "Concept must belong to this course")
    start = f"{segment.start_ms // 3600000:02}:{segment.start_ms // 60000 % 60:02}:{segment.start_ms // 1000 % 60:02}"
    end = f"{segment.end_ms // 3600000:02}:{segment.end_ms // 60000 % 60:02}:{segment.end_ms // 1000 % 60:02}"
    origin_label = "fixture text" if segment.source_kind == "fixture" else "local ASR, unverified transcription"
    source_note = f"Lecture {lecture_id}, {start}–{end}; {origin_label}"
    proposal = SignalProposal(concept_id=payload.concept_id, claim_text=segment.text,
                              claim_kind="student_note" if segment.source_kind == "fixture" else "source_excerpt",
                              speaker=None, source_note=source_note, signal_type=payload.signal_type,
                              title=payload.title.strip(), rationale=payload.rationale.strip(), evidence_level="E0").model_dump()
    if not proposal["title"] or not proposal["rationale"]:
        raise UseCaseError("invalid", "Title and rationale must not be blank")
    relative = Path(str(lecture.course_id)) / f"lecture-{lecture_id}-segment-{segment_id}.txt"
    existing = db.scalar(select(Material).where(Material.storage_path == relative.as_posix()))
    if existing is not None:
        passage = db.scalar(select(SourcePassage).where(SourcePassage.material_id == existing.id))
        previous = db.execute(select(CandidateChange, SourcePassage, Material)
                              .join(SourcePassage, SourcePassage.id == CandidateChange.passage_id)
                              .join(Material, Material.id == SourcePassage.material_id)
                              .where(CandidateChange.passage_id == passage.id, CandidateChange.kind == "signal")
                              .order_by(CandidateChange.id.desc()).limit(1)).first()
        if previous is not None:
            return candidate_read(*previous)
    content = f"{source_note}\n{segment.text}\n".encode("utf-8")
    destination = DATA_ROOT / relative
    if existing is None:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)
        existing = Material(course_id=lecture.course_id, title=f"Lecture {lecture_id} · {start}–{end}",
                            original_name=segment.source_kind, source_kind="lecture_transcript", status="ready",
                            storage_path=relative.as_posix(), content_sha256=sha256(content).hexdigest(),
                            byte_size=len(content))
        db.add(existing)
        db.flush()
        db.add(ProcessingRun(material_id=existing.id, status="ready", finished_at=datetime.now(timezone.utc)))
        passage = SourcePassage(material_id=existing.id, locator_kind="transcript_time",
                                locator_index=segment.sequence, text=segment.text)
        db.add(passage)
        db.flush()
    candidate = CandidateChange(course_id=lecture.course_id, passage_id=passage.id,
                                kind="signal", status="pending", proposal=proposal)
    db.add(candidate)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise UseCaseError("conflict", "Transcript source already exists; reload and retry") from error
    return candidate_read(candidate, passage, existing)


def list_questions(lecture_id, limit, offset, db, latest=False):
    get_lecture(db, lecture_id)
    total = db.scalar(select(func.count(DiscussionQuestion.id)).where(DiscussionQuestion.lecture_id == lecture_id)) or 0
    order = (DiscussionQuestion.created_at, DiscussionQuestion.id)
    if latest:
        order = tuple(column.desc() for column in order)
    rows = db.scalars(select(DiscussionQuestion).where(DiscussionQuestion.lecture_id == lecture_id)
                      .order_by(*order)
                      .limit(limit).offset(offset)).all()
    if latest:
        rows.reverse()
    return {"items": [question_read(row) for row in rows], "total": total}


def pin_question(lecture_id, question_id, payload, db):
    get_lecture(db, lecture_id)
    row = db.scalar(select(DiscussionQuestion).where(DiscussionQuestion.id == question_id,
                                                     DiscussionQuestion.lecture_id == lecture_id))
    if row is None:
        raise UseCaseError("not_found", "Question not found in this lecture")
    row.pinned = payload.pinned
    db.commit()
    return question_read(row)


def question_from_segment(lecture_id, segment_id, db):
    lecture = get_lecture(db, lecture_id)
    if lecture.mode != "discussion_support":
        raise UseCaseError("conflict", "Discussion support is off for this session")
    segment = db.scalar(select(TranscriptSegment).where(
        TranscriptSegment.lecture_id == lecture_id, TranscriptSegment.id == segment_id))
    if segment is None:
        raise UseCaseError("not_found", "Excerpt not found in this session")
    db.execute(insert(DiscussionQuestion).values(
        lecture_id=lecture_id, segment_id=segment_id, question_text=segment.text, status="needs_answer"
    ).on_conflict_do_nothing(index_elements=["segment_id"]))
    row = db.scalar(select(DiscussionQuestion).where(
        DiscussionQuestion.lecture_id == lecture_id, DiscussionQuestion.segment_id == segment_id))
    db.commit()
    return question_read(row)


def discussion_context(db, lecture, question):
    sequence = db.scalar(select(TranscriptSegment.sequence).where(
        TranscriptSegment.lecture_id == lecture.id, TranscriptSegment.id == question.segment_id))
    turns = recent_turns(db, lecture.id, sequence)
    stmt = related_concepts(lecture.course_id, question.question_text)
    lines = ["Prior speech: " + text for text in turns]
    if stmt is not None:
        lines.extend(f"Study note: {title}. {summary}" for title, summary in db.execute(stmt))
    return "\n".join(lines)[:6000]


def answer_question(lecture_id, question_id, payload, db):
    if not payload.permitted_discussion:
        raise UseCaseError("forbidden", "Confirm this is a permitted discussion before sending")
    if not settings.cloud_llm_enabled:
        raise UseCaseError("forbidden", "Cloud text inference is disabled in local configuration")
    lecture = get_lecture(db, lecture_id)
    if lecture.mode != "discussion_support" or lecture.provider is None:
        raise UseCaseError("conflict", "This lecture does not allow answer suggestions")
    question = db.scalar(select(DiscussionQuestion).where(DiscussionQuestion.id == question_id,
                                                         DiscussionQuestion.lecture_id == lecture_id))
    if question is None:
        raise UseCaseError("not_found", "Question not found in this lecture")
    if question.status not in ("needs_answer", "failed"):
        raise UseCaseError("conflict", "This question is already answered or being answered")
    claimed = db.execute(update(DiscussionQuestion).where(
        DiscussionQuestion.id == question_id, DiscussionQuestion.lecture_id == lecture_id,
        DiscussionQuestion.status.in_(("needs_answer", "failed"))
    ).values(status="answering", error=None))
    if not claimed.rowcount:
        raise UseCaseError("conflict", "A response is already in progress")
    context = discussion_context(db, lecture, question) if payload.share_context else ""
    question_text, provider = question.question_text, lecture.provider
    db.commit()
    try:
        result = answer_discussion(question_text, context, provider)
    except ProviderError as error:
        failed = db.get(DiscussionQuestion, question_id)
        if failed is not None and failed.status == "answering":
            failed.status = "failed"
            failed.error = str(error)
            db.commit()
        raise UseCaseError("unavailable", str(error)) from error
    saved = db.get(DiscussionQuestion, question_id)
    if saved is None or saved.status != "answering":
        raise UseCaseError("conflict", "Question state changed while answering")
    saved.answer_en = result.answer_en
    saved.answer_zh = result.answer_zh
    saved.explanation_en = result.explanation_en
    saved.explanation_zh = result.explanation_zh
    saved.evidence_status = result.evidence_status
    saved.status = "answered"
    db.commit()
    return question_read(saved)
