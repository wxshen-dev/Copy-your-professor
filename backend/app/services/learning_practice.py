"""Learning Practice use cases."""

from datetime import datetime, timedelta, timezone
from sqlalchemy import func, select, update
from app.core.errors import UseCaseError
from app.contracts.schemas import AttemptPage, AttemptRead, TaskRead, TodayExamRead, TodayLectureRead, TodayRead, TodaySignalRead
from app.persistence.models import AssessmentEvent, Course, EvidenceRecord, KnowledgePoint, LectureSession, PracticeAttempt, ProfessorSignal, StudyTask
from app.services.study_plans import today_plan_items


def create_attempt(course_id, payload, db):
    concept = db.scalar(select(KnowledgePoint.id).where(KnowledgePoint.id == payload.concept_id, KnowledgePoint.course_id == course_id))
    if concept is None:
        raise UseCaseError("not_found", "Concept not found in this course")
    if not payload.answer_text.strip():
        raise UseCaseError("invalid", "Write an answer before saving")
    attempt = PracticeAttempt(course_id=course_id, concept_id=concept, answer_text=payload.answer_text.strip(), self_rating=payload.self_rating)
    db.add(attempt)
    db.execute(
        update(StudyTask)
        .where(StudyTask.course_id == course_id, StudyTask.concept_id == concept, StudyTask.status == "pending")
        .values(status="completed", completed_at=datetime.now(timezone.utc))
    )
    db.commit()
    db.refresh(attempt)
    return attempt


def list_attempts(course_id, concept_id, limit, offset, db):
    if db.scalar(select(KnowledgePoint.id).where(KnowledgePoint.id == concept_id, KnowledgePoint.course_id == course_id)) is None:
        raise UseCaseError("not_found", "Concept not found in this course")
    condition = (PracticeAttempt.course_id == course_id, PracticeAttempt.concept_id == concept_id)
    total = db.scalar(select(func.count(PracticeAttempt.id)).where(*condition)) or 0
    rows = db.scalars(
        select(PracticeAttempt).where(*condition).order_by(PracticeAttempt.created_at.desc(), PracticeAttempt.id.desc()).limit(limit).offset(offset)
    ).all()
    return AttemptPage(items=[AttemptRead.model_validate(row) for row in rows], total=total, limit=limit, offset=offset)


def today(course_id, limit, db):
    planned_items, planned_total = today_plan_items(limit, course_id, db)
    focus_exam = None
    signals = []
    classroom = None
    if course_id is not None:
        exam = db.scalar(select(AssessmentEvent)
                         .where(AssessmentEvent.course_id == course_id, AssessmentEvent.kind == "exam",
                                (AssessmentEvent.due_at >= datetime.now(timezone.utc)) | AssessmentEvent.due_at.is_(None))
                         .order_by(AssessmentEvent.due_at.asc().nulls_last(), AssessmentEvent.id).limit(1))
        if exam:
            focus_exam = TodayExamRead(id=exam.id, title=exam.title, due_at=exam.due_at,
                                       rules_source=exam.rules_source)
        signal_rows = db.execute(
            select(ProfessorSignal.id, ProfessorSignal.title, ProfessorSignal.rationale,
                   ProfessorSignal.evidence_level, EvidenceRecord.verification)
            .join(EvidenceRecord, EvidenceRecord.id == ProfessorSignal.evidence_id)
            .where(ProfessorSignal.course_id == course_id)
            .order_by(ProfessorSignal.evidence_level.desc(), ProfessorSignal.id)
            .limit(3)
        ).all()
        signals = [TodaySignalRead(id=row[0], title=row[1], rationale=row[2],
                                   evidence_level=row[3], verification=row[4]) for row in signal_rows]
        lecture = db.scalar(select(LectureSession)
                            .where(LectureSession.course_id == course_id)
                            .order_by(LectureSession.started_at.desc(), LectureSession.id.desc()).limit(1))
        if lecture:
            classroom = TodayLectureRead(id=lecture.id, status=lecture.status, mode=lecture.mode,
                                         origin=lecture.origin, started_at=lecture.started_at,
                                         duration_ms=lecture.duration_ms)
    rows = db.execute(
        select(StudyTask, Course.name, Course.code, KnowledgePoint.title, func.count().over())
        .join(Course, Course.id == StudyTask.course_id)
        .join(KnowledgePoint, KnowledgePoint.id == StudyTask.concept_id)
        .where(StudyTask.status == "pending")
        .order_by(StudyTask.created_at, StudyTask.id)
        .limit(limit)
    ).all()
    total = rows[0][4] if rows else 0
    completed_rows = db.execute(
        select(StudyTask, Course.name, Course.code, KnowledgePoint.title)
        .join(Course, Course.id == StudyTask.course_id)
        .join(KnowledgePoint, KnowledgePoint.id == StudyTask.concept_id)
        .where(StudyTask.status == "completed", StudyTask.completed_at >= datetime.now(timezone.utc) - timedelta(hours=24))
        .order_by(StudyTask.completed_at.desc(), StudyTask.id.desc())
        .limit(limit)
    ).all()
    def task_read(row) -> TaskRead:
        task, course_name, course_code, concept_title = row[:4]
        return TaskRead(id=task.id, course_id=task.course_id, course_name=course_name, course_code=course_code, concept_id=task.concept_id, concept_title=concept_title, created_at=task.created_at)
    return TodayRead(
        items=[task_read(row) for row in rows],
        completed_recently=[task_read(row) for row in completed_rows],
        total=total,
        planned_items=planned_items,
        planned_total=planned_total,
        focus_exam=focus_exam,
        signals=signals,
        classroom=classroom,
    )
