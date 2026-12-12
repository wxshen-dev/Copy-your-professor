"""Source-backed professor signals. Imported analysis never becomes a verified quote."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.learning import require_course
from app.models import EvidenceRecord, KnowledgePoint, KnowledgeRelation, Material, ProfessorSignal, RelationEvidence, SourcePassage


router = APIRouter(prefix="/courses/{course_id}")
ClaimKind = Literal["rubric", "instructor_statement", "source_excerpt", "reference_analysis", "student_note"]
Verification = Literal["unverified", "verified", "conflicted"]
SignalType = Literal["exam_related", "lecture_emphasis", "reading_based", "reasoning_pattern", "answer_expectation"]
EvidenceLevel = Literal["E0", "E1", "E2", "E3"]


class EvidenceInput(BaseModel):
    passage_id: int
    claim_text: str = Field(min_length=1, max_length=5000)
    claim_kind: ClaimKind
    speaker: str | None = Field(default=None, max_length=160)
    source_note: str | None = Field(default=None, max_length=400)


class EvidencePatch(BaseModel):
    claim_text: str | None = Field(default=None, min_length=1, max_length=5000)
    claim_kind: ClaimKind | None = None
    speaker: str | None = Field(default=None, max_length=160)
    source_note: str | None = Field(default=None, max_length=400)
    verification: Verification | None = None


class SignalInput(BaseModel):
    concept_id: int
    evidence_id: int
    signal_type: SignalType
    title: str = Field(min_length=1, max_length=240)
    rationale: str = Field(min_length=1, max_length=5000)
    evidence_level: EvidenceLevel


class SignalPatch(BaseModel):
    signal_type: SignalType | None = None
    title: str | None = Field(default=None, min_length=1, max_length=240)
    rationale: str | None = Field(default=None, min_length=1, max_length=5000)
    evidence_level: EvidenceLevel | None = None


class SignalWithEvidenceInput(BaseModel):
    concept_id: int
    claim_text: str = Field(min_length=1, max_length=5000)
    claim_kind: ClaimKind
    speaker: str | None = Field(default=None, max_length=160)
    source_note: str | None = Field(default=None, max_length=400)
    signal_type: SignalType
    title: str = Field(min_length=1, max_length=240)
    rationale: str = Field(min_length=1, max_length=5000)
    evidence_level: EvidenceLevel


class RelationEvidenceInput(BaseModel):
    evidence_id: int


def source_for(db: Session, course_id: int, passage_id: int):
    result = db.execute(select(SourcePassage, Material).join(Material, Material.id == SourcePassage.material_id)
                        .where(SourcePassage.id == passage_id, Material.course_id == course_id)).first()
    if result is None:
        raise HTTPException(422, "Source passage must belong to this course")
    return result


def evidence_read(row: EvidenceRecord, passage: SourcePassage, material: Material) -> dict[str, object]:
    return {"id": row.id, "course_id": row.course_id, "passage_id": row.passage_id,
            "claim_text": row.claim_text, "claim_kind": row.claim_kind, "speaker": row.speaker,
            "verification": row.verification, "source_note": row.source_note,
            "material_id": material.id, "material_title": material.title,
            "locator_kind": passage.locator_kind, "locator_index": passage.locator_index,
            "source_text": passage.text, "source_current": material.is_current}


def signal_read(row: ProfessorSignal, concept: KnowledgePoint, evidence: EvidenceRecord,
                passage: SourcePassage, material: Material) -> dict[str, object]:
    return {"id": row.id, "concept_id": row.concept_id, "concept_title": concept.title,
            "evidence_id": row.evidence_id, "signal_type": row.signal_type, "title": row.title,
            "rationale": row.rationale, "evidence_level": row.evidence_level,
            "evidence": evidence_read(evidence, passage, material)}


def signal_query(course_id: int):
    return (select(ProfessorSignal, KnowledgePoint, EvidenceRecord, SourcePassage, Material)
            .join(KnowledgePoint, KnowledgePoint.id == ProfessorSignal.concept_id)
            .join(EvidenceRecord, EvidenceRecord.id == ProfessorSignal.evidence_id)
            .join(SourcePassage, SourcePassage.id == EvidenceRecord.passage_id)
            .join(Material, Material.id == SourcePassage.material_id)
            .where(ProfessorSignal.course_id == course_id))


@router.get("/evidence")
def list_evidence(course_id: int, limit: int = Query(100, ge=1, le=100),
                  offset: int = Query(0, ge=0), db: Session = Depends(get_db)) -> dict[str, object]:
    require_course(db, course_id)
    total = db.scalar(select(func.count(EvidenceRecord.id)).where(EvidenceRecord.course_id == course_id)) or 0
    rows = db.execute(select(EvidenceRecord, SourcePassage, Material)
                      .join(SourcePassage, SourcePassage.id == EvidenceRecord.passage_id)
                      .join(Material, Material.id == SourcePassage.material_id)
                      .where(EvidenceRecord.course_id == course_id)
                      .order_by(EvidenceRecord.id).limit(limit).offset(offset)).all()
    return {"items": [evidence_read(*row) for row in rows], "total": total, "limit": limit, "offset": offset}


def require_relation(db: Session, course_id: int, relation_id: int) -> KnowledgeRelation:
    row = db.scalar(select(KnowledgeRelation).where(KnowledgeRelation.id == relation_id,
                                                    KnowledgeRelation.course_id == course_id))
    if row is None:
        raise HTTPException(404, "Relation not found in this course")
    return row


@router.get("/relations/{relation_id}/evidence")
def list_relation_evidence(course_id: int, relation_id: int,
                           db: Session = Depends(get_db)) -> dict[str, object]:
    require_relation(db, course_id, relation_id)
    rows = db.execute(select(EvidenceRecord, SourcePassage, Material)
                      .join(RelationEvidence, RelationEvidence.evidence_id == EvidenceRecord.id)
                      .join(SourcePassage, SourcePassage.id == EvidenceRecord.passage_id)
                      .join(Material, Material.id == SourcePassage.material_id)
                      .where(RelationEvidence.course_id == course_id, RelationEvidence.relation_id == relation_id)
                      .order_by(EvidenceRecord.id)).all()
    return {"items": [evidence_read(*row) for row in rows]}


@router.post("/relations/{relation_id}/evidence", status_code=201)
def link_relation_evidence(course_id: int, relation_id: int, payload: RelationEvidenceInput,
                           db: Session = Depends(get_db)) -> dict[str, object]:
    require_relation(db, course_id, relation_id)
    result = db.execute(select(EvidenceRecord, SourcePassage, Material)
                        .join(SourcePassage, SourcePassage.id == EvidenceRecord.passage_id)
                        .join(Material, Material.id == SourcePassage.material_id)
                        .where(EvidenceRecord.course_id == course_id, EvidenceRecord.id == payload.evidence_id)).first()
    if result is None:
        raise HTTPException(422, "Evidence must belong to this course")
    db.add(RelationEvidence(course_id=course_id, relation_id=relation_id, evidence_id=payload.evidence_id))
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(409, "Evidence is already attached to this relation") from error
    return evidence_read(*result)


@router.delete("/relations/{relation_id}/evidence/{evidence_id}", status_code=204)
def unlink_relation_evidence(course_id: int, relation_id: int, evidence_id: int,
                             db: Session = Depends(get_db)) -> None:
    require_relation(db, course_id, relation_id)
    deleted = db.execute(delete(RelationEvidence).where(RelationEvidence.course_id == course_id,
                         RelationEvidence.relation_id == relation_id,
                         RelationEvidence.evidence_id == evidence_id)).rowcount
    if not deleted:
        raise HTTPException(404, "Relation evidence link not found")
    db.commit()


@router.get("/lens")
def get_lens(course_id: int, level: EvidenceLevel | None = None,
             limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
             db: Session = Depends(get_db)) -> dict[str, object]:
    require_course(db, course_id)
    counts = dict(db.execute(select(ProfessorSignal.evidence_level, func.count(ProfessorSignal.id))
                             .where(ProfessorSignal.course_id == course_id)
                             .group_by(ProfessorSignal.evidence_level)).all())
    total_query = select(func.count(ProfessorSignal.id)).where(ProfessorSignal.course_id == course_id)
    if level:
        total_query = total_query.where(ProfessorSignal.evidence_level == level)
    total = db.scalar(total_query) or 0
    query = signal_query(course_id)
    if level:
        query = query.where(ProfessorSignal.evidence_level == level)
    rows = db.execute(query.order_by(ProfessorSignal.evidence_level.desc(), ProfessorSignal.id)
                      .limit(limit).offset(offset)).all()
    return {"items": [signal_read(*row) for row in rows], "counts": {key: counts.get(key, 0) for key in ("E0", "E1", "E2", "E3")},
            "total": total, "limit": limit, "offset": offset}


@router.post("/evidence", status_code=201)
def create_evidence(course_id: int, payload: EvidenceInput, db: Session = Depends(get_db)) -> dict[str, object]:
    require_course(db, course_id)
    if not payload.claim_text.strip():
        raise HTTPException(422, "Evidence claim must not be blank")
    passage, material = source_for(db, course_id, payload.passage_id)
    row = EvidenceRecord(course_id=course_id, **payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return evidence_read(row, passage, material)


@router.get("/evidence/{evidence_id}")
def get_evidence(course_id: int, evidence_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    result = db.execute(select(EvidenceRecord, SourcePassage, Material)
                        .join(SourcePassage, SourcePassage.id == EvidenceRecord.passage_id)
                        .join(Material, Material.id == SourcePassage.material_id)
                        .where(EvidenceRecord.course_id == course_id, EvidenceRecord.id == evidence_id)).first()
    if result is None:
        raise HTTPException(404, "Evidence not found in this course")
    return evidence_read(*result)


@router.patch("/evidence/{evidence_id}")
def update_evidence(course_id: int, evidence_id: int, payload: EvidencePatch, db: Session = Depends(get_db)) -> dict[str, object]:
    result = db.execute(select(EvidenceRecord, SourcePassage, Material)
                        .join(SourcePassage, SourcePassage.id == EvidenceRecord.passage_id)
                        .join(Material, Material.id == SourcePassage.material_id)
                        .where(EvidenceRecord.course_id == course_id, EvidenceRecord.id == evidence_id)).first()
    if result is None:
        raise HTTPException(404, "Evidence not found in this course")
    row, passage, material = result
    changes = payload.model_dump(exclude_unset=True)
    kind = changes.get("claim_kind", row.claim_kind)
    speaker = changes.get("speaker", row.speaker)
    if not changes.get("claim_text", row.claim_text).strip():
        raise HTTPException(422, "Evidence claim must not be blank")
    if changes.get("verification", row.verification) == "verified" and (material.title.startswith("REFERENCE FIXTURE") or
        (kind == "instructor_statement" and not speaker)):
        raise HTTPException(422, "Reference analysis and unattributed instructor claims cannot be verified")
    for key, value in changes.items():
        setattr(row, key, value)
    db.commit()
    return evidence_read(row, passage, material)


@router.post("/signals", status_code=201)
def create_signal(course_id: int, payload: SignalInput, db: Session = Depends(get_db)) -> dict[str, object]:
    require_course(db, course_id)
    if not payload.title.strip() or not payload.rationale.strip():
        raise HTTPException(422, "Signal title and rationale must not be blank")
    concept = db.scalar(select(KnowledgePoint).where(KnowledgePoint.id == payload.concept_id, KnowledgePoint.course_id == course_id))
    evidence = db.scalar(select(EvidenceRecord).where(EvidenceRecord.id == payload.evidence_id, EvidenceRecord.course_id == course_id))
    if concept is None or evidence is None:
        raise HTTPException(422, "Concept and evidence must belong to this course")
    passage, material = source_for(db, course_id, evidence.passage_id)
    row = ProfessorSignal(course_id=course_id, **payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return signal_read(row, concept, evidence, passage, material)


@router.post("/lens/signals", status_code=201)
def create_signal_with_evidence(course_id: int, payload: SignalWithEvidenceInput,
                                db: Session = Depends(get_db)) -> dict[str, object]:
    require_course(db, course_id)
    concept = db.scalar(select(KnowledgePoint).where(KnowledgePoint.id == payload.concept_id,
                                                    KnowledgePoint.course_id == course_id))
    if concept is None:
        raise HTTPException(422, "Concept must belong to this course")
    if not payload.claim_text.strip() or not payload.title.strip() or not payload.rationale.strip():
        raise HTTPException(422, "Claim, title and rationale must not be blank")
    passage, material = source_for(db, course_id, concept.source_passage_id)
    evidence = EvidenceRecord(course_id=course_id, passage_id=passage.id,
                              claim_text=payload.claim_text.strip(), claim_kind=payload.claim_kind,
                              speaker=payload.speaker, source_note=payload.source_note,
                              verification="unverified")
    db.add(evidence)
    db.flush()
    signal = ProfessorSignal(course_id=course_id, concept_id=concept.id, evidence_id=evidence.id,
                             signal_type=payload.signal_type, title=payload.title.strip(),
                             rationale=payload.rationale.strip(), evidence_level=payload.evidence_level)
    db.add(signal)
    db.commit()
    db.refresh(signal)
    return signal_read(signal, concept, evidence, passage, material)


@router.patch("/signals/{signal_id}")
def update_signal(course_id: int, signal_id: int, payload: SignalPatch, db: Session = Depends(get_db)) -> dict[str, object]:
    result = db.execute(signal_query(course_id).where(ProfessorSignal.id == signal_id)).first()
    if result is None:
        raise HTTPException(404, "Signal not found in this course")
    row, concept, evidence, passage, material = result
    changes = payload.model_dump(exclude_unset=True)
    if not changes.get("title", row.title).strip() or not changes.get("rationale", row.rationale).strip():
        raise HTTPException(422, "Signal title and rationale must not be blank")
    for key, value in changes.items():
        setattr(row, key, value)
    db.commit()
    return signal_read(row, concept, evidence, passage, material)
