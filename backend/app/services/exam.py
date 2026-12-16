"""Manual exam settings and per-assessment topic decisions."""

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.contracts.exam import ExamCreate, ExamPage, ExamRead, ExamUpdate, TopicPage, TopicRead, TopicRevisionRead, TopicUpdate
from app.core.errors import UseCaseError
from app.persistence.models import AssessmentEvent, ExamTopic, ExamTopicRevision, KnowledgePoint, Material, SourcePassage
from app.services.courses import require_course


def require_exam(db: Session, assessment_id: int) -> AssessmentEvent:
    exam = db.get(AssessmentEvent, assessment_id)
    if exam is None or exam.kind != "exam":
        raise UseCaseError("not_found", "Exam not found")
    return exam


def _fields(values: dict) -> dict:
    if "title" in values:
        if not values["title"] or not values["title"].strip():
            raise UseCaseError("invalid", "Exam title must not be blank")
        values["title"] = values["title"].strip()
    if values.get("due_at") is not None and values["due_at"].tzinfo is None:
        raise UseCaseError("invalid", "Exam date must include a timezone")
    for key in ("format_note", "allowed_aids", "scope_note", "rules_source"):
        if key in values and values[key] is not None:
            values[key] = values[key].strip() or None
    return values


def list_exams(course_id: int, limit: int, offset: int, db: Session) -> ExamPage:
    require_course(db, course_id)
    condition = (AssessmentEvent.course_id == course_id, AssessmentEvent.kind == "exam")
    total = db.scalar(select(func.count(AssessmentEvent.id)).where(*condition)) or 0
    rows = db.scalars(select(AssessmentEvent).where(*condition).order_by(AssessmentEvent.due_at, AssessmentEvent.id).limit(limit).offset(offset)).all()
    return ExamPage(items=[ExamRead.model_validate(row) for row in rows], total=total, limit=limit, offset=offset)


def create_exam(course_id: int, payload: ExamCreate, db: Session) -> ExamRead:
    require_course(db, course_id)
    row = AssessmentEvent(course_id=course_id, kind="exam", external_id=None, **_fields(payload.model_dump()))
    db.add(row)
    db.commit()
    db.refresh(row)
    return ExamRead.model_validate(row)


def update_exam(course_id: int, assessment_id: int, payload: ExamUpdate, db: Session) -> ExamRead:
    exam = require_exam(db, assessment_id)
    if exam.course_id != course_id:
        raise UseCaseError("not_found", "Exam not found in this course")
    values = payload.model_dump(exclude_unset=True)
    if exam.origin != "manual" and any(key in values for key in ("title", "due_at")):
        raise UseCaseError("invalid", "Canvas title and date are read-only; edit course rules notes instead")
    for key, value in _fields(values).items():
        setattr(exam, key, value)
    db.commit()
    db.refresh(exam)
    return ExamRead.model_validate(exam)


def list_topics(assessment_id: int, limit: int, offset: int, db: Session) -> TopicPage:
    exam = require_exam(db, assessment_id)
    total = db.scalar(select(func.count(KnowledgePoint.id)).where(KnowledgePoint.course_id == exam.course_id)) or 0
    rows = db.execute(
        select(KnowledgePoint.id, KnowledgePoint.title, KnowledgePoint.evidence_level,
               ExamTopic.id, ExamTopic.scope, ExamTopic.importance, ExamTopic.rationale,
               ExamTopic.source_passage_id, ExamTopic.updated_at,
               KnowledgePoint.source_passage_id, Material.id, Material.title,
               SourcePassage.locator_kind, SourcePassage.locator_index, KnowledgePoint.provenance)
        .outerjoin(ExamTopic, (ExamTopic.assessment_id == assessment_id) & (ExamTopic.concept_id == KnowledgePoint.id))
        .join(SourcePassage, SourcePassage.id == KnowledgePoint.source_passage_id)
        .join(Material, Material.id == SourcePassage.material_id)
        .where(KnowledgePoint.course_id == exam.course_id)
        .order_by(KnowledgePoint.map_order.nulls_last(), KnowledgePoint.id)
        .limit(limit).offset(offset)
    ).all()
    items = [TopicRead(topic_id=row[3], concept_id=row[0], title=row[1], evidence_level=row[2],
                       concept_source_passage_id=row[9], material_id=row[10], source_title=row[11],
                       locator_kind=row[12], locator_index=row[13], provenance=row[14],
                       scope=row[4] or "unknown", importance=row[5] or "unknown",
                       rationale=row[6], source_passage_id=row[7], updated_at=row[8]) for row in rows]
    return TopicPage(items=items, total=total, limit=limit, offset=offset)


def update_topic(assessment_id: int, concept_id: int, payload: TopicUpdate, db: Session) -> TopicRead:
    exam = require_exam(db, assessment_id)
    concept = db.scalar(select(KnowledgePoint).where(KnowledgePoint.id == concept_id, KnowledgePoint.course_id == exam.course_id))
    if concept is None:
        raise UseCaseError("not_found", "Concept not found in this exam's course")
    if not payload.reason.strip():
        raise UseCaseError("invalid", "A reason is required for a scope or importance decision")
    if payload.source_passage_id is not None:
        source = db.scalar(select(SourcePassage.id).join(Material, Material.id == SourcePassage.material_id)
                           .where(SourcePassage.id == payload.source_passage_id, Material.course_id == exam.course_id))
        if source is None:
            raise UseCaseError("invalid", "Source passage does not belong to this course")
    topic = db.scalar(select(ExamTopic).where(ExamTopic.assessment_id == assessment_id, ExamTopic.concept_id == concept_id))
    old_scope = topic.scope if topic else "unknown"
    old_importance = topic.importance if topic else "unknown"
    if topic is None:
        topic = ExamTopic(assessment_id=assessment_id, concept_id=concept_id)
        db.add(topic)
        db.flush()
    topic.scope = payload.scope
    topic.importance = payload.importance
    topic.rationale = payload.reason.strip()
    topic.source_passage_id = payload.source_passage_id
    topic.updated_at = datetime.now(timezone.utc)
    db.add(ExamTopicRevision(topic_id=topic.id, old_scope=old_scope, new_scope=topic.scope,
                             old_importance=old_importance, new_importance=topic.importance,
                             reason=topic.rationale, source_passage_id=topic.source_passage_id))
    db.commit()
    material_id, source_title, locator_kind, locator_index = db.execute(
        select(Material.id, Material.title, SourcePassage.locator_kind, SourcePassage.locator_index)
        .join(Material, Material.id == SourcePassage.material_id)
        .where(SourcePassage.id == concept.source_passage_id)
    ).one()
    return TopicRead(topic_id=topic.id, concept_id=concept.id, title=concept.title,
                     concept_source_passage_id=concept.source_passage_id, material_id=material_id, source_title=source_title,
                     locator_kind=locator_kind, locator_index=locator_index, provenance=concept.provenance,
                     evidence_level=concept.evidence_level, scope=topic.scope, importance=topic.importance,
                     rationale=topic.rationale, source_passage_id=topic.source_passage_id, updated_at=topic.updated_at)


def topic_revisions(assessment_id: int, concept_id: int, db: Session) -> list[TopicRevisionRead]:
    exam = require_exam(db, assessment_id)
    topic = db.scalar(select(ExamTopic).join(KnowledgePoint, KnowledgePoint.id == ExamTopic.concept_id)
                      .where(ExamTopic.assessment_id == exam.id, ExamTopic.concept_id == concept_id,
                             KnowledgePoint.course_id == exam.course_id))
    if topic is None:
        return []
    rows = db.scalars(select(ExamTopicRevision).where(ExamTopicRevision.topic_id == topic.id)
                      .order_by(ExamTopicRevision.created_at.desc(), ExamTopicRevision.id.desc()).limit(50)).all()
    return [TopicRevisionRead.model_validate(row) for row in rows]
