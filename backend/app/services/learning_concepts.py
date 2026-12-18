"""Learning Concepts use cases."""

from sqlalchemy import func, select
from app.core.errors import UseCaseError
from app.contracts.schemas import KnowledgePage, KnowledgeRead
from app.persistence.models import ConceptGroup, KnowledgePoint, Material, SourcePassage, StudyTask
from app.services.courses import require_course


def knowledge_read(concept: KnowledgePoint, source_title: str, material_id: int, locator_kind: str, locator_index: int, source_text: str | None = None, translations: dict | None = None, guide: dict | None = None) -> KnowledgeRead:
    return KnowledgeRead(
        id=concept.id,
        translations=translations or {},
        study_guide=guide,
        course_id=concept.course_id,
        title=concept.title,
        summary=concept.summary,
        provenance=concept.provenance,
        evidence_level=concept.evidence_level,
        what_text=concept.what_text,
        why_text=concept.why_text,
        example_text=concept.example_text,
        english_text=concept.english_text,
        traps_text=concept.traps_text,
        why_matters=concept.why_matters,
        explanation_parts=concept.explanation_parts,
        source_passage_id=concept.source_passage_id,
        source_title=source_title,
        material_id=material_id,
        group_id=concept.group_id,
        map_order=concept.map_order,
        locator_kind=locator_kind,
        locator_index=locator_index,
        source_text=source_text,
        created_at=concept.created_at,
    )


def create_concept(course_id, payload, db):
    require_course(db, course_id)
    if not payload.title.strip() or not payload.summary.strip():
        raise UseCaseError("invalid", "Title and summary must not be blank")
    source_id = db.scalar(
        select(SourcePassage.id)
        .join(Material, Material.id == SourcePassage.material_id)
        .where(SourcePassage.id == payload.source_passage_id, Material.course_id == course_id, Material.status == "ready", Material.is_current.is_(True))
    )
    if source_id is None:
        raise UseCaseError("not_found", "Ready source passage not found in this course")
    concept = KnowledgePoint(course_id=course_id, title=payload.title.strip(), summary=payload.summary.strip(), source_passage_id=source_id,
                             **payload.model_dump(include={"what_text", "why_text", "example_text", "english_text", "traps_text", "why_matters", "explanation_parts"}))
    db.add(concept)
    db.flush()
    db.add(StudyTask(course_id=course_id, concept_id=concept.id, status="pending"))
    db.commit()
    return get_concept(course_id, concept.id, db)


def update_concept(course_id, concept_id, payload, db):
    concept = db.scalar(select(KnowledgePoint).where(KnowledgePoint.id == concept_id, KnowledgePoint.course_id == course_id))
    if concept is None:
        raise UseCaseError("not_found", "Concept not found in this course")
    changes = payload.model_dump(exclude_unset=True)
    if "group_id" in changes and changes["group_id"] is not None:
        group = db.scalar(select(ConceptGroup.id).where(ConceptGroup.id == changes["group_id"], ConceptGroup.course_id == course_id))
        if group is None:
            raise UseCaseError("not_found", "Group not found in this course")
    if "source_passage_id" in changes:
        source_id = changes["source_passage_id"]
        valid_source = db.scalar(
            select(SourcePassage.id).join(Material, Material.id == SourcePassage.material_id)
            .where(SourcePassage.id == source_id, Material.course_id == course_id, Material.status == "ready", Material.is_current.is_(True))
        )
        if valid_source is None:
            raise UseCaseError("not_found", "Ready source passage not found in this course")
    for key in ("title", "summary"):
        if key in changes:
            value = changes[key]
            if value is None or not value.strip():
                raise UseCaseError("invalid", f"{key} must not be blank")
            changes[key] = value.strip()
    for key, value in changes.items():
        setattr(concept, key, value)
    db.commit()
    return get_concept(course_id, concept_id, db)


def list_concepts(course_id, limit, offset, db):
    require_course(db, course_id)
    total = db.scalar(select(func.count(KnowledgePoint.id)).where(KnowledgePoint.course_id == course_id)) or 0
    rows = db.execute(
        select(KnowledgePoint, Material.title, Material.id, SourcePassage.locator_kind, SourcePassage.locator_index)
        .join(SourcePassage, SourcePassage.id == KnowledgePoint.source_passage_id)
        .join(Material, Material.id == SourcePassage.material_id)
        .where(KnowledgePoint.course_id == course_id)
        .order_by(KnowledgePoint.created_at.desc(), KnowledgePoint.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return KnowledgePage(items=[knowledge_read(*row) for row in rows], total=total, limit=limit, offset=offset)


def get_concept(course_id, concept_id, db):
    row = db.execute(
        select(KnowledgePoint, Material.title, Material.id, SourcePassage.locator_kind, SourcePassage.locator_index, SourcePassage.text,
               KnowledgePoint.study_translations, KnowledgePoint.study_guide)
        .join(SourcePassage, SourcePassage.id == KnowledgePoint.source_passage_id)
        .join(Material, Material.id == SourcePassage.material_id)
        .where(KnowledgePoint.course_id == course_id, KnowledgePoint.id == concept_id)
    ).one_or_none()
    if row is None:
        raise UseCaseError("not_found", "Concept not found in this course")
    return knowledge_read(*row)
