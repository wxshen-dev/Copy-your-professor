"""Deterministic, budget-bounded plans over assessment topics."""

from datetime import datetime, timezone

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.contracts.exam import PlanItemRead, PlanRead, TodayPlanItemRead
from app.core.errors import UseCaseError
from app.persistence.models import AssessmentEvent, Course, ExamTopic, KnowledgePoint, StudyPlan, StudyPlanItem
from app.services.exam import require_exam


def _plan_read(db: Session, plan: StudyPlan) -> PlanRead:
    rows = db.execute(
        select(StudyPlanItem, KnowledgePoint.title)
        .join(KnowledgePoint, KnowledgePoint.id == StudyPlanItem.concept_id)
        .where(StudyPlanItem.plan_id == plan.id)
        .order_by(StudyPlanItem.position)
    ).all()
    items = [PlanItemRead(id=item.id, concept_id=item.concept_id, title=title,
                          task_kind=item.task_kind, estimated_minutes=item.estimated_minutes,
                          reason=item.reason, status=item.status, position=item.position) for item, title in rows]
    return PlanRead(id=plan.id, assessment_id=plan.assessment_id, budget_minutes=plan.budget_minutes,
                    scheduled_minutes=sum(item.estimated_minutes for item in items),
                    remaining_minutes=sum(item.estimated_minutes for item in items if item.status == "pending"),
                    created_at=plan.created_at, items=items)


def active_plan(assessment_id: int, db: Session) -> PlanRead | None:
    require_exam(db, assessment_id)
    plan = db.scalar(select(StudyPlan).where(StudyPlan.assessment_id == assessment_id, StudyPlan.active.is_(True)))
    return _plan_read(db, plan) if plan else None


def generate_plan(assessment_id: int, budget_minutes: int, db: Session) -> PlanRead:
    exam = db.scalar(select(AssessmentEvent).where(AssessmentEvent.id == assessment_id,
                                                    AssessmentEvent.kind == "exam").with_for_update())
    if exam is None:
        raise UseCaseError("not_found", "Exam not found")
    rows = db.execute(
        select(KnowledgePoint.id, KnowledgePoint.evidence_level, ExamTopic.scope, ExamTopic.importance)
        .outerjoin(ExamTopic, (ExamTopic.assessment_id == assessment_id) & (ExamTopic.concept_id == KnowledgePoint.id))
        .where(KnowledgePoint.course_id == exam.course_id)
    ).all()
    completed = set(db.execute(
        select(StudyPlanItem.concept_id, StudyPlanItem.task_kind)
        .join(StudyPlan, StudyPlan.id == StudyPlanItem.plan_id)
        .where(StudyPlan.assessment_id == assessment_id, StudyPlanItem.status == "completed")
    ).all())
    choices = []
    for concept_id, evidence, scope, importance in rows:
        scope, importance = scope or "unknown", importance or "unknown"
        if scope == "out":
            continue
        kind = "confirm_scope" if scope == "unknown" else "diagnostic"
        if (concept_id, kind) in completed:
            continue
        duration = 10 if kind == "confirm_scope" else 20
        priority = (2 if scope == "in" else 1, {"high": 3, "medium": 2, "low": 1, "unknown": 0}[importance],
                    {"E3": 3, "E2": 2, "E1": 1, "E0": 0}[evidence])
        reason = ("Scope is unknown; check actual course instructions before assuming inclusion."
                  if kind == "confirm_scope" else
                  f"You marked this topic in scope ({importance} importance). Mastery is unassessed; do a diagnostic.")
        choices.append((priority, concept_id, kind, duration, reason))
    choices.sort(key=lambda row: (tuple(-value for value in row[0]), row[1]))
    db.execute(update(StudyPlan).where(StudyPlan.assessment_id == assessment_id,
                                      StudyPlan.active.is_(True)).values(active=False))
    plan = StudyPlan(assessment_id=assessment_id, budget_minutes=budget_minutes, active=True)
    db.add(plan)
    db.flush()
    remaining = budget_minutes
    position = 0
    scope_confirmations = 0
    for _, concept_id, kind, duration, reason in choices:
        if remaining < duration:
            continue
        if kind == "confirm_scope" and scope_confirmations >= 3:
            continue
        position += 1
        db.add(StudyPlanItem(plan_id=plan.id, concept_id=concept_id, position=position,
                             task_kind=kind, estimated_minutes=duration, reason=reason))
        remaining -= duration
        if kind == "confirm_scope":
            scope_confirmations += 1
    db.commit()
    db.refresh(plan)
    return _plan_read(db, plan)


def update_plan_item(item_id: int, status: str, db: Session) -> PlanItemRead:
    row = db.execute(
        select(StudyPlanItem, StudyPlan, KnowledgePoint.title)
        .join(StudyPlan, StudyPlan.id == StudyPlanItem.plan_id)
        .join(KnowledgePoint, KnowledgePoint.id == StudyPlanItem.concept_id)
        .where(StudyPlanItem.id == item_id)
    ).first()
    if row is None or not row[1].active:
        raise UseCaseError("not_found", "Active plan item not found")
    item, _, title = row
    item.status = status
    item.updated_at = datetime.now(timezone.utc)
    db.commit()
    return PlanItemRead(id=item.id, concept_id=item.concept_id, title=title,
                        task_kind=item.task_kind, estimated_minutes=item.estimated_minutes,
                        reason=item.reason, status=item.status, position=item.position)


def today_plan_items(limit: int, course_id: int | None, db: Session) -> tuple[list[TodayPlanItemRead], int]:
    condition = (StudyPlan.active.is_(True), StudyPlanItem.status == "pending")
    order = ([AssessmentEvent.course_id != course_id] if course_id is not None else [])
    order += [AssessmentEvent.due_at.asc().nulls_last(), StudyPlanItem.position, StudyPlanItem.id]
    rows = db.execute(
        select(StudyPlanItem, AssessmentEvent, Course, KnowledgePoint.title, func.count().over())
        .join(StudyPlan, StudyPlan.id == StudyPlanItem.plan_id)
        .join(AssessmentEvent, AssessmentEvent.id == StudyPlan.assessment_id)
        .join(Course, Course.id == AssessmentEvent.course_id)
        .join(KnowledgePoint, KnowledgePoint.id == StudyPlanItem.concept_id)
        .where(*condition)
        .order_by(*order)
        .limit(limit)
    ).all()
    return ([TodayPlanItemRead(id=item.id, concept_id=item.concept_id, title=title,
                               task_kind=item.task_kind, estimated_minutes=item.estimated_minutes,
                               reason=item.reason, status=item.status, position=item.position,
                               assessment_id=exam.id, exam_title=exam.title, due_at=exam.due_at,
                               course_id=course.id, course_name=course.name, course_code=course.code)
             for item, exam, course, title, _ in rows], rows[0][4] if rows else 0)
