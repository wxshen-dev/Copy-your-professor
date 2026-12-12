"""Local classroom session state and finalized transcript persistence."""

from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import re
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.learning import DATA_ROOT, require_course
from app.candidates import SignalProposal, read as candidate_read
from app.llm import ProviderError, answer_discussion
from app.config import settings
from app.models import CandidateChange, DiscussionQuestion, KnowledgePoint, LectureSession, Material, ProcessingRun, SourcePassage, TranscriptSegment


router = APIRouter()
LectureMode = Literal["captions_only", "discussion_support"]
LectureOrigin = Literal["microphone", "fixture"]


class LectureStart(BaseModel):
    mode: LectureMode
    origin: LectureOrigin
    permission_confirmed: bool
    provider: Literal["codex_cli", "claude_cli"] | None = None


class SegmentInput(BaseModel):
    sequence: int = Field(ge=1)
    start_ms: int = Field(ge=0)
    end_ms: int = Field(gt=0)
    text: str = Field(min_length=1, max_length=5000)
    speaker: str | None = Field(default=None, max_length=160)


class QuestionPin(BaseModel):
    pinned: bool


class TranscriptCandidateInput(BaseModel):
    concept_id: int
    signal_type: Literal["exam_related", "lecture_emphasis", "reading_based", "reasoning_pattern", "answer_expectation"]
    title: str = Field(min_length=1, max_length=240)
    rationale: str = Field(min_length=1, max_length=5000)


def get_lecture(db: Session, lecture_id: int) -> LectureSession:
    lecture = db.get(LectureSession, lecture_id)
    if lecture is None:
        raise HTTPException(404, "Lecture not found")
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
            "explanation_zh": row.explanation_zh, "evidence_status": row.evidence_status,
            "error": row.error, "pinned": row.pinned, "created_at": row.created_at.isoformat()}


@router.post("/courses/{course_id}/lectures", status_code=201)
def start_lecture(course_id: int, payload: LectureStart, db: Session = Depends(get_db)) -> dict[str, object]:
    require_course(db, course_id)
    if not payload.permission_confirmed:
        raise HTTPException(422, "Confirm that this recording or transcript is permitted")
    if payload.mode == "captions_only" and payload.provider is not None:
        raise HTTPException(422, "Captions-only sessions cannot request an answer provider")
    if payload.mode == "discussion_support" and payload.provider is None:
        raise HTTPException(422, "Choose an answer provider for discussion support")
    row = LectureSession(course_id=course_id, status="running", mode=payload.mode,
                         provider=payload.provider, origin=payload.origin, permission_confirmed=True)
    db.add(row)
    db.commit()
    db.refresh(row)
    return lecture_read(row)


@router.get("/courses/{course_id}/lectures")
def list_lectures(course_id: int, limit: int = Query(20, ge=1, le=100),
                  offset: int = Query(0, ge=0), db: Session = Depends(get_db)) -> dict[str, object]:
    require_course(db, course_id)
    total = db.scalar(select(func.count(LectureSession.id)).where(LectureSession.course_id == course_id)) or 0
    rows = db.scalars(select(LectureSession).where(LectureSession.course_id == course_id)
                      .order_by(LectureSession.started_at.desc(), LectureSession.id.desc())
                      .limit(limit).offset(offset)).all()
    return {"items": [lecture_read(row) for row in rows], "total": total}


@router.get("/lectures/{lecture_id}")
def read_lecture(lecture_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    return lecture_read(get_lecture(db, lecture_id))


@router.post("/lectures/{lecture_id}/pause")
def pause_lecture(lecture_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    row = get_lecture(db, lecture_id)
    if row.status != "running":
        raise HTTPException(409, "Only a running lecture can be paused")
    row.status = "paused"
    row.paused_at = datetime.now(timezone.utc)
    db.commit()
    return lecture_read(row)


@router.post("/lectures/{lecture_id}/resume")
def resume_lecture(lecture_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    row = get_lecture(db, lecture_id)
    if row.status != "paused" or row.paused_at is None:
        raise HTTPException(409, "Only a paused lecture can resume")
    row.paused_total_ms += max(0, int((datetime.now(timezone.utc) - row.paused_at).total_seconds() * 1000))
    row.status = "running"
    row.paused_at = None
    db.commit()
    return lecture_read(row)


@router.post("/lectures/{lecture_id}/end")
def end_lecture(lecture_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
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
        raise HTTPException(409, "Lecture is not running")
    if payload.end_ms <= payload.start_ms or not payload.text.strip():
        raise HTTPException(422, "Final segment needs nonempty text and a positive interval")
    existing = db.scalar(select(TranscriptSegment).where(TranscriptSegment.lecture_id == lecture.id,
                                                        TranscriptSegment.sequence == payload.sequence))
    if existing is not None:
        if (existing.start_ms, existing.end_ms, existing.text) != (payload.start_ms, payload.end_ms, payload.text.strip()):
            raise HTTPException(409, "Sequence already has different final text")
        question = db.scalar(select(DiscussionQuestion).where(DiscussionQuestion.segment_id == existing.id))
        return existing, question
    last = db.scalar(select(TranscriptSegment).where(TranscriptSegment.lecture_id == lecture.id)
                     .order_by(TranscriptSegment.sequence.desc()).limit(1))
    if last is not None and (payload.sequence <= last.sequence or payload.start_ms < last.end_ms):
        raise HTTPException(409, "Final segments must be ordered without overlap")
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
        raise HTTPException(409, "Concurrent final segment conflict") from error
    db.refresh(row)
    if question is not None:
        db.refresh(question)
    return row, question


@router.post("/lectures/{lecture_id}/segments", status_code=201)
def add_fixture_segment(lecture_id: int, payload: SegmentInput, db: Session = Depends(get_db)) -> dict[str, object]:
    lecture = get_lecture(db, lecture_id)
    if lecture.origin != "fixture":
        raise HTTPException(403, "Text fixture input is restricted to labeled fixture sessions")
    row, question = add_final_segment(db, lecture, payload, "fixture")
    return {"segment": segment_read(row), "question": question_read(question) if question else None}


@router.get("/lectures/{lecture_id}/segments")
def list_segments(lecture_id: int, limit: int = Query(100, ge=1, le=100),
                  offset: int = Query(0, ge=0), db: Session = Depends(get_db)) -> dict[str, object]:
    get_lecture(db, lecture_id)
    total = db.scalar(select(func.count(TranscriptSegment.id)).where(TranscriptSegment.lecture_id == lecture_id)) or 0
    rows = db.scalars(select(TranscriptSegment).where(TranscriptSegment.lecture_id == lecture_id)
                      .order_by(TranscriptSegment.start_ms, TranscriptSegment.id)
                      .limit(limit).offset(offset)).all()
    return {"items": [segment_read(row) for row in rows], "total": total}


@router.post("/lectures/{lecture_id}/segments/{segment_id}/candidate", status_code=201)
def review_transcript_segment(lecture_id: int, segment_id: int, payload: TranscriptCandidateInput,
                              db: Session = Depends(get_db)) -> dict[str, object]:
    lecture = get_lecture(db, lecture_id)
    if lecture.status != "ended":
        raise HTTPException(409, "End the lecture before reviewing transcript evidence")
    segment = db.scalar(select(TranscriptSegment).where(TranscriptSegment.id == segment_id,
                                                       TranscriptSegment.lecture_id == lecture_id))
    if segment is None:
        raise HTTPException(404, "Transcript segment not found in this lecture")
    if db.scalar(select(KnowledgePoint.id).where(KnowledgePoint.id == payload.concept_id,
                                                 KnowledgePoint.course_id == lecture.course_id)) is None:
        raise HTTPException(422, "Concept must belong to this course")
    start = f"{segment.start_ms // 3600000:02}:{segment.start_ms // 60000 % 60:02}:{segment.start_ms // 1000 % 60:02}"
    end = f"{segment.end_ms // 3600000:02}:{segment.end_ms // 60000 % 60:02}:{segment.end_ms // 1000 % 60:02}"
    origin_label = "fixture text" if segment.source_kind == "fixture" else "local ASR, unverified transcription"
    source_note = f"Lecture {lecture_id}, {start}–{end}; {origin_label}"
    proposal = SignalProposal(concept_id=payload.concept_id, claim_text=segment.text,
                              claim_kind="student_note" if segment.source_kind == "fixture" else "source_excerpt",
                              speaker=None, source_note=source_note, signal_type=payload.signal_type,
                              title=payload.title.strip(), rationale=payload.rationale.strip(), evidence_level="E0").model_dump()
    if not proposal["title"] or not proposal["rationale"]:
        raise HTTPException(422, "Title and rationale must not be blank")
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
        raise HTTPException(409, "Transcript source already exists; reload and retry") from error
    return candidate_read(candidate, passage, existing)


@router.get("/lectures/{lecture_id}/questions")
def list_questions(lecture_id: int, limit: int = Query(100, ge=1, le=100),
                   offset: int = Query(0, ge=0), db: Session = Depends(get_db)) -> dict[str, object]:
    get_lecture(db, lecture_id)
    total = db.scalar(select(func.count(DiscussionQuestion.id)).where(DiscussionQuestion.lecture_id == lecture_id)) or 0
    rows = db.scalars(select(DiscussionQuestion).where(DiscussionQuestion.lecture_id == lecture_id)
                      .order_by(DiscussionQuestion.created_at, DiscussionQuestion.id)
                      .limit(limit).offset(offset)).all()
    return {"items": [question_read(row) for row in rows], "total": total}


@router.patch("/lectures/{lecture_id}/questions/{question_id}")
def pin_question(lecture_id: int, question_id: int, payload: QuestionPin,
                 db: Session = Depends(get_db)) -> dict[str, object]:
    get_lecture(db, lecture_id)
    row = db.scalar(select(DiscussionQuestion).where(DiscussionQuestion.id == question_id,
                                                     DiscussionQuestion.lecture_id == lecture_id))
    if row is None:
        raise HTTPException(404, "Question not found in this lecture")
    row.pinned = payload.pinned
    db.commit()
    return question_read(row)


@router.post("/lectures/{lecture_id}/questions/{question_id}/answer")
def answer_question(lecture_id: int, question_id: int,
                    db: Session = Depends(get_db)) -> dict[str, object]:
    if not settings.cloud_llm_enabled:
        raise HTTPException(403, "Cloud text inference is disabled in local configuration")
    lecture = get_lecture(db, lecture_id)
    if lecture.mode != "discussion_support" or lecture.provider is None:
        raise HTTPException(409, "This lecture does not allow answer suggestions")
    question = db.scalar(select(DiscussionQuestion).where(DiscussionQuestion.id == question_id,
                                                         DiscussionQuestion.lecture_id == lecture_id))
    if question is None:
        raise HTTPException(404, "Question not found in this lecture")
    if question.status not in ("needs_answer", "failed"):
        raise HTTPException(409, "This question is already answered or being answered")
    if len(question.question_text) > 3000:
        raise HTTPException(422, "Finalized question is too long for a bounded answer")
    concepts = db.scalars(select(KnowledgePoint).where(KnowledgePoint.course_id == lecture.course_id)
                          .order_by(KnowledgePoint.id).limit(250)).all()
    terms = set(re.findall(r"[a-z]{3,}", question.question_text.lower()))
    ranked = sorted(((sum(term in f"{node.title} {node.summary}".lower() for term in terms), node)
                     for node in concepts), key=lambda item: item[0], reverse=True)
    context = "\n".join(f"Unverified course concept: {node.title}. {node.summary[:700]}"
                        for score, node in ranked[:4] if score > 0)
    question_text, provider = question.question_text, lecture.provider
    question.status = "answering"
    question.error = None
    db.commit()
    db.rollback()  # External CLI must not hold a PostgreSQL transaction.
    try:
        result = answer_discussion(question_text, context, provider)
    except ProviderError as error:
        failed = db.get(DiscussionQuestion, question_id)
        if failed is not None and failed.status == "answering":
            failed.status = "failed"
            failed.error = str(error)
            db.commit()
        raise HTTPException(503, str(error)) from error
    saved = db.get(DiscussionQuestion, question_id)
    if saved is None or saved.status != "answering":
        raise HTTPException(409, "Question state changed while answering")
    saved.answer_en = result.answer_en
    saved.explanation_zh = result.explanation_zh
    saved.evidence_status = result.evidence_status
    saved.status = "answered"
    db.commit()
    return question_read(saved)
