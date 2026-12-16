"""Bounded, course-scoped context for one study card."""

from sqlalchemy import case, or_, select
from sqlalchemy.orm import Session
from app.contracts.study import RelatedConcept, StudyContext, StudyOption, StudySignal
from app.core.errors import UseCaseError
from app.persistence.models import Course, EvidenceRecord, KnowledgePoint, KnowledgeRelation, ProfessorSignal, ReasoningRoute, RouteStep
from app.services.learning_concepts import get_concept


def list_study_options(course_id: int, db: Session) -> list[StudyOption]:
    if db.scalar(select(Course.id).where(Course.id == course_id)) is None:
        raise UseCaseError("not_found", "Course not found")
    rows = db.execute(select(KnowledgePoint.id, KnowledgePoint.title)
                      .where(KnowledgePoint.course_id == course_id)
                      .order_by(KnowledgePoint.created_at.desc(), KnowledgePoint.id.desc()).limit(100)).all()
    return [StudyOption(id=row[0], title=row[1]) for row in rows]


def get_study_context(course_id: int, concept_id: int, db: Session) -> StudyContext:
    concept = get_concept(course_id, concept_id, db)
    evidence = db.execute(
        select(ProfessorSignal, EvidenceRecord)
        .join(EvidenceRecord, EvidenceRecord.id == ProfessorSignal.evidence_id)
        .where(ProfessorSignal.course_id == course_id, ProfessorSignal.concept_id == concept_id,
               EvidenceRecord.course_id == course_id)
        .order_by(ProfessorSignal.evidence_level.desc(), ProfessorSignal.id.desc()).limit(3)
    ).all()
    other_id = case((KnowledgeRelation.source_id == concept_id, KnowledgeRelation.target_id),
                    else_=KnowledgeRelation.source_id)
    related = db.execute(
        select(KnowledgeRelation, KnowledgePoint.id, KnowledgePoint.title)
        .join(KnowledgePoint, KnowledgePoint.id == other_id)
        .where(KnowledgeRelation.course_id == course_id, KnowledgePoint.course_id == course_id,
               or_(KnowledgeRelation.source_id == concept_id, KnowledgeRelation.target_id == concept_id))
        .order_by(KnowledgeRelation.id).limit(12)
    ).all()
    route_id = db.scalar(
        select(ReasoningRoute.id).join(RouteStep, RouteStep.route_id == ReasoningRoute.id)
        .where(ReasoningRoute.course_id == course_id, RouteStep.concept_id == concept_id,
               ReasoningRoute.question.is_not(None))
        .order_by(ReasoningRoute.position, ReasoningRoute.id).limit(1)
    )
    return StudyContext(
        concept=concept,
        signals=[StudySignal(id=signal.id, title=signal.title, rationale=signal.rationale,
                             evidence_level=signal.evidence_level, claim_kind=record.claim_kind,
                             claim_text=record.claim_text, verification=record.verification,
                             source_passage_id=record.passage_id) for signal, record in evidence],
        related=[RelatedConcept(id=point_id, title=title,
                                relation=relation.label or relation.relation_type,
                                direction="outgoing" if relation.source_id == concept_id else "incoming")
                 for relation, point_id, title in related],
        practice_route_id=route_id,
    )
