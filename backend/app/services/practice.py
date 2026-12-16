"""Publish existing course routes as immutable, source-linked self-check questions."""

from datetime import datetime, timezone
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.contracts.practice import PracticeResultSummary, PracticeRouteRead, QuestionPage, QuestionRead, PracticeResult, ResultPage
from app.core.errors import UseCaseError
from app.persistence.models import (
    Course, KnowledgePoint, PracticeAttempt, PracticeQuestion, ReasoningRoute, Material,
    RouteStep, SourcePassage, StudyTask,
)


def _question_read(row: PracticeQuestion) -> QuestionRead:
    return QuestionRead(id=row.id, course_id=row.course_id, route_id=row.route_id,
                        title=row.title, prompt=row.prompt, question_type=row.question_type,
                        provenance=row.provenance,
                        step_count=len(row.rubric))


def _result_read(row: PracticeAttempt) -> PracticeResult:
    return PracticeResult(id=row.id, question_id=row.question_id, course_id=row.course_id,
                          answer_text=row.answer_text, self_rating=row.self_rating,
                          rubric=row.rubric_snapshot or [], checked_steps=row.checked_steps,
                          mistake_note=row.mistake_note, reviewed_at=row.reviewed_at,
                          created_at=row.created_at)


def list_practice_routes(course_id: int, db: Session) -> list[PracticeRouteRead]:
    if db.scalar(select(Course.id).where(Course.id == course_id)) is None:
        raise UseCaseError("not_found", "Course not found")
    rows = db.execute(
        select(ReasoningRoute.id, ReasoningRoute.title, ReasoningRoute.provenance, PracticeQuestion.id)
        .join(RouteStep, RouteStep.route_id == ReasoningRoute.id)
        .outerjoin(PracticeQuestion, (PracticeQuestion.route_id == ReasoningRoute.id) &
                   (PracticeQuestion.course_id == course_id))
        .where(ReasoningRoute.course_id == course_id, ReasoningRoute.question.is_not(None),
               func.length(func.trim(ReasoningRoute.question)) > 0)
        .group_by(ReasoningRoute.id, PracticeQuestion.id)
        .having(func.count(RouteStep.id) >= 2)
        .having(func.bool_and(func.length(func.trim(RouteStep.guidance)) > 0))
        .order_by(ReasoningRoute.position, ReasoningRoute.id).limit(100)
    ).all()
    return [PracticeRouteRead(id=row[0], title=row[1], provenance=row[2], question_id=row[3]) for row in rows]


def publish_question(course_id: int, route_id: int, db: Session) -> QuestionRead:
    route = db.scalar(select(ReasoningRoute).where(ReasoningRoute.id == route_id, ReasoningRoute.course_id == course_id))
    if route is None:
        raise UseCaseError("not_found", "Route not found in this course")
    existing = db.scalar(select(PracticeQuestion).where(PracticeQuestion.course_id == course_id, PracticeQuestion.route_id == route_id))
    if existing:
        return _question_read(existing)
    if not route.question or not route.question.strip():
        raise UseCaseError("invalid", "Add a question to this route before publishing practice")
    rows = db.execute(
        select(RouteStep, KnowledgePoint, SourcePassage)
        .join(KnowledgePoint, KnowledgePoint.id == RouteStep.concept_id)
        .join(SourcePassage, SourcePassage.id == KnowledgePoint.source_passage_id)
        .where(RouteStep.route_id == route_id, KnowledgePoint.course_id == course_id)
        .order_by(RouteStep.position, RouteStep.id)
    ).all()
    if len(rows) < 2 or any(not step.guidance.strip() for step, _, _ in rows):
        raise UseCaseError("invalid", "At least two source-linked steps with guidance are required")
    rubric = [dict(concept_id=point.id, concept_title=point.title,
                   criterion=step.guidance.strip(), source_passage_id=passage.id,
                   material_id=passage.material_id, locator_kind=passage.locator_kind,
                   locator_index=passage.locator_index) for step, point, passage in rows]
    question = PracticeQuestion(course_id=course_id, route_id=route_id, title=route.title,
                                prompt=route.question.strip(), rubric=rubric, provenance=route.provenance,
                                question_type="route")
    db.add(question)
    db.commit()
    db.refresh(question)
    return _question_read(question)


def create_manual_question(course_id: int, payload, db: Session) -> QuestionRead:
    if db.scalar(select(Course.id).where(Course.id == course_id)) is None:
        raise UseCaseError("not_found", "Course not found")
    if not payload.title.strip() or not payload.prompt.strip():
        raise UseCaseError("invalid", "Question title and prompt must not be blank")
    minimum = 2 if payload.question_type == "comparison" else 1
    if len(payload.criteria) < minimum:
        raise UseCaseError("invalid", f"{payload.question_type} needs at least {minimum} source-linked criteria")
    concept_ids = [item.concept_id for item in payload.criteria]
    if len(set(concept_ids)) != len(concept_ids):
        raise UseCaseError("invalid", "Each criterion must use a different concept")
    rows = db.execute(
        select(KnowledgePoint.id, KnowledgePoint.title, SourcePassage.id,
               SourcePassage.material_id, SourcePassage.locator_kind, SourcePassage.locator_index)
        .join(SourcePassage, SourcePassage.id == KnowledgePoint.source_passage_id)
        .join(Material, Material.id == SourcePassage.material_id)
        .where(KnowledgePoint.course_id == course_id, Material.course_id == course_id,
               Material.status == "ready", Material.is_current.is_(True),
               KnowledgePoint.id.in_(concept_ids))
    ).all()
    by_id = {row[0]: row for row in rows}
    if len(by_id) != len(concept_ids):
        raise UseCaseError("invalid", "Every criterion needs a current source-linked concept in this course")
    rubric = [dict(concept_id=item.concept_id, concept_title=by_id[item.concept_id][1],
                   criterion=item.criterion.strip(), source_passage_id=by_id[item.concept_id][2],
                   material_id=by_id[item.concept_id][3], locator_kind=by_id[item.concept_id][4],
                   locator_index=by_id[item.concept_id][5]) for item in payload.criteria]
    if any(not item["criterion"] for item in rubric):
        raise UseCaseError("invalid", "Criterion must not be blank")
    question = PracticeQuestion(course_id=course_id, route_id=None, title=payload.title.strip(),
                                prompt=payload.prompt.strip(), question_type=payload.question_type,
                                rubric=rubric, provenance="student")
    db.add(question)
    db.commit()
    db.refresh(question)
    return _question_read(question)


def list_questions(course_id: int, limit: int, offset: int, db: Session) -> QuestionPage:
    if db.scalar(select(Course.id).where(Course.id == course_id)) is None:
        raise UseCaseError("not_found", "Course not found")
    condition = PracticeQuestion.course_id == course_id
    total = db.scalar(select(func.count(PracticeQuestion.id)).where(condition)) or 0
    rows = db.execute(
        select(PracticeQuestion.id, PracticeQuestion.course_id, PracticeQuestion.route_id,
               PracticeQuestion.question_type, PracticeQuestion.title, PracticeQuestion.prompt,
               PracticeQuestion.provenance, func.jsonb_array_length(PracticeQuestion.rubric))
        .where(condition).order_by(PracticeQuestion.created_at.desc(), PracticeQuestion.id.desc())
        .limit(limit).offset(offset)
    ).all()
    return QuestionPage(items=[QuestionRead(id=row[0], course_id=row[1], route_id=row[2],
                                            question_type=row[3], title=row[4], prompt=row[5],
                                            provenance=row[6], step_count=row[7]) for row in rows],
                        total=total, limit=limit, offset=offset)


def submit_answer(question_id: int, payload, db: Session) -> PracticeResult:
    question = db.scalar(select(PracticeQuestion).where(PracticeQuestion.id == question_id))
    if question is None:
        raise UseCaseError("not_found", "Question not found")
    if not payload.answer_text.strip():
        raise UseCaseError("invalid", "Write an answer before revealing the rubric")
    attempt = PracticeAttempt(course_id=question.course_id, concept_id=question.rubric[0]["concept_id"],
                              question_id=question.id, answer_text=payload.answer_text.strip(),
                              self_rating=payload.self_rating, rubric_snapshot=question.rubric)
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return _result_read(attempt)


def list_results(course_id: int, question_id: int | None, limit: int, offset: int, db: Session) -> ResultPage:
    if db.scalar(select(Course.id).where(Course.id == course_id)) is None:
        raise UseCaseError("not_found", "Course not found")
    filters = [PracticeAttempt.course_id == course_id, PracticeAttempt.question_id.is_not(None)]
    if question_id is not None:
        filters.append(PracticeAttempt.question_id == question_id)
    total = db.scalar(select(func.count(PracticeAttempt.id)).where(*filters)) or 0
    rows = db.execute(select(PracticeAttempt.id, PracticeAttempt.question_id, PracticeAttempt.course_id,
                             PracticeAttempt.self_rating, PracticeAttempt.reviewed_at, PracticeAttempt.created_at,
                             func.coalesce(func.jsonb_array_length(PracticeAttempt.checked_steps), 0))
                      .where(*filters).order_by(PracticeAttempt.created_at.desc(), PracticeAttempt.id.desc())
                      .limit(limit).offset(offset)).all()
    return ResultPage(items=[PracticeResultSummary(id=row[0], question_id=row[1], course_id=row[2],
                                                   self_rating=row[3], reviewed_at=row[4],
                                                   created_at=row[5], checked_count=row[6]) for row in rows],
                      total=total, limit=limit, offset=offset)


def get_result(attempt_id: int, db: Session) -> PracticeResult:
    row = db.scalar(select(PracticeAttempt).where(PracticeAttempt.id == attempt_id,
                                                   PracticeAttempt.question_id.is_not(None)))
    if row is None:
        raise UseCaseError("not_found", "Practice attempt not found")
    return _result_read(row)


def review_answer(attempt_id: int, payload, db: Session) -> PracticeResult:
    attempt = db.scalar(select(PracticeAttempt).where(PracticeAttempt.id == attempt_id, PracticeAttempt.question_id.is_not(None)))
    if attempt is None:
        raise UseCaseError("not_found", "Practice attempt not found")
    max_steps = len(attempt.rubric_snapshot or [])
    indices = payload.checked_steps
    if len(indices) != len(set(indices)) or any(index < 0 or index >= max_steps for index in indices):
        raise UseCaseError("invalid", "Checked steps must be unique valid rubric positions")
    attempt.checked_steps = sorted(indices)
    attempt.mistake_note = payload.mistake_note.strip() if payload.mistake_note else None
    attempt.reviewed_at = datetime.now(timezone.utc)
    missing_ids = {step["concept_id"] for index, step in enumerate(attempt.rubric_snapshot or []) if index not in indices}
    if missing_ids:
        existing = {row.concept_id: row for row in db.scalars(select(StudyTask).where(
            StudyTask.course_id == attempt.course_id, StudyTask.concept_id.in_(missing_ids))).all()}
        for concept_id in missing_ids:
            task = existing.get(concept_id)
            if task is None:
                db.add(StudyTask(course_id=attempt.course_id, concept_id=concept_id, status="pending"))
            else:
                task.status = "pending"
                task.completed_at = None
    db.commit()
    db.refresh(attempt)
    return _result_read(attempt)
