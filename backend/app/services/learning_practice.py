"""Learning Practice use cases."""

from datetime import datetime, timedelta, timezone
from sqlalchemy import func, select, update
from app.core.errors import UseCaseError
from app.contracts.schemas import AttemptPage, AttemptRead, TaskRead, TodayRead
from app.persistence.models import Course, KnowledgePoint, PracticeAttempt, StudyTask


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


def today(limit, db):
    total = db.scalar(select(func.count(StudyTask.id)).where(StudyTask.status == "pending")) or 0
    rows = db.execute(
        select(StudyTask, Course.name, Course.code, KnowledgePoint.title)
        .join(Course, Course.id == StudyTask.course_id)
        .join(KnowledgePoint, KnowledgePoint.id == StudyTask.concept_id)
        .where(StudyTask.status == "pending")
        .order_by(StudyTask.created_at, StudyTask.id)
        .limit(limit)
    ).all()
    completed_rows = db.execute(
        select(StudyTask, Course.name, Course.code, KnowledgePoint.title)
        .join(Course, Course.id == StudyTask.course_id)
        .join(KnowledgePoint, KnowledgePoint.id == StudyTask.concept_id)
        .where(StudyTask.status == "completed", StudyTask.completed_at >= datetime.now(timezone.utc) - timedelta(hours=24))
        .order_by(StudyTask.completed_at.desc(), StudyTask.id.desc())
        .limit(limit)
    ).all()
    def task_read(row) -> TaskRead:
        task, course_name, course_code, concept_title = row
        return TaskRead(id=task.id, course_id=task.course_id, course_name=course_name, course_code=course_code, concept_id=task.concept_id, concept_title=concept_title, created_at=task.created_at)
    return TodayRead(
        items=[task_read(row) for row in rows],
        completed_recently=[task_read(row) for row in completed_rows],
        total=total,
    )
