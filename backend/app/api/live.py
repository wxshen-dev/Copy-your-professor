"""Live transport routes."""

from pydantic import AwareDatetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.persistence.database import get_db
from app.contracts.live import DiscussionConsent, LectureStart, SegmentInput, QuestionPin, TranscriptCandidateInput
from app.contracts.live import ClassContext, ClassSchedule
from app.services import live as use_case, class_schedule, class_context

router = APIRouter()


@router.post("/courses/{course_id}/lectures", status_code=201)
def start_lecture(course_id: int, payload: LectureStart, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.start_lecture(course_id, payload, db)


@router.get("/courses/{course_id}/lectures")
def list_lectures(course_id: int, limit: int = Query(20, ge=1, le=100),
                  offset: int = Query(0, ge=0), db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.list_lectures(course_id, limit, offset, db)


@router.get("/lectures/{lecture_id}")
def read_lecture(lecture_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.read_lecture(lecture_id, db)


@router.post("/lectures/{lecture_id}/pause")
def pause_lecture(lecture_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.pause_lecture(lecture_id, db)


@router.post("/lectures/{lecture_id}/resume")
def resume_lecture(lecture_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.resume_lecture(lecture_id, db)


@router.post("/lectures/{lecture_id}/end")
def end_lecture(lecture_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.end_lecture(lecture_id, db)


@router.post("/lectures/{lecture_id}/segments", status_code=201)
def add_fixture_segment(lecture_id: int, payload: SegmentInput, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.add_fixture_segment(lecture_id, payload, db)


@router.get("/lectures/{lecture_id}/segments")
def list_segments(lecture_id: int, limit: int = Query(100, ge=1, le=100),
                  offset: int = Query(0, ge=0), latest: bool = False, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.list_segments(lecture_id, limit, offset, db, latest)


@router.post("/lectures/{lecture_id}/segments/{segment_id}/candidate", status_code=201)
def review_transcript_segment(lecture_id: int, segment_id: int, payload: TranscriptCandidateInput,
                              db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.review_transcript_segment(lecture_id, segment_id, payload, db)


@router.get("/lectures/{lecture_id}/questions")
def list_questions(lecture_id: int, limit: int = Query(100, ge=1, le=100),
                   offset: int = Query(0, ge=0), latest: bool = False, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.list_questions(lecture_id, limit, offset, db, latest)


@router.post("/lectures/{lecture_id}/segments/{segment_id}/question")
def select_discussion(lecture_id: int, segment_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.question_from_segment(lecture_id, segment_id, db)


@router.patch("/lectures/{lecture_id}/questions/{question_id}")
def pin_question(lecture_id: int, question_id: int, payload: QuestionPin,
                 db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.pin_question(lecture_id, question_id, payload, db)


@router.post("/lectures/{lecture_id}/questions/{question_id}/answer")
def answer_question(lecture_id: int, question_id: int, payload: DiscussionConsent,
                    db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.answer_question(lecture_id, question_id, payload, db)


@router.get("/class-schedule")
def schedule(course_id: list[int] = Query(min_length=1, max_length=100),
             db: Session = Depends(get_db)) -> ClassSchedule:
    return class_schedule.schedule(course_id, db)


@router.get("/courses/{course_id}/class-context")
def context(course_id: int, module_id: int | None = Query(None, ge=0),
            midnight: AwareDatetime | None = None, number: int | None = Query(None, ge=1),
            db: Session = Depends(get_db)) -> ClassContext:
    return class_context.context(course_id, module_id, midnight, number, db)
