"""Human-reviewed source-based candidates. Creation alone never changes the course model."""

from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.graph import RelationType
from app.learning import require_course
from app.lens import ClaimKind, EvidenceLevel, SignalType, source_for
from app.llm import Provider, ProviderError, suggest_concepts
from app.config import settings
from app.models import CandidateChange, ConceptGroup, EvidenceRecord, KnowledgePoint, KnowledgeRelation, Material, ProfessorSignal, SourcePassage


router = APIRouter(prefix="/courses/{course_id}")
CandidateKind = Literal["concept", "relation", "signal"]
CandidateStatus = Literal["pending", "accepted", "rejected"]


class ConceptProposal(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    summary: str = Field(min_length=1, max_length=5000)
    group_id: int | None = None


class RelationProposal(BaseModel):
    source_id: int
    target_id: int
    relation_type: RelationType
    label: str = Field(default="", max_length=160)


class SignalProposal(BaseModel):
    concept_id: int
    claim_text: str = Field(min_length=1, max_length=5000)
    claim_kind: ClaimKind
    speaker: str | None = Field(default=None, max_length=160)
    source_note: str | None = Field(default=None, max_length=400)
    signal_type: SignalType
    title: str = Field(min_length=1, max_length=240)
    rationale: str = Field(min_length=1, max_length=5000)
    evidence_level: EvidenceLevel


PROPOSAL_MODELS = {"concept": ConceptProposal, "relation": RelationProposal, "signal": SignalProposal}


class CandidateInput(BaseModel):
    passage_id: int
    kind: CandidateKind
    proposal: dict


class CandidatePatch(BaseModel):
    proposal: dict


class SuggestRequest(BaseModel):
    provider: Provider


def validated(kind: str, proposal: dict) -> dict:
    try:
        value = PROPOSAL_MODELS[kind].model_validate(proposal)
    except ValidationError as error:
        raise HTTPException(422, error.errors()) from error
    data = value.model_dump()
    if any(not data[key].strip() for key in ("title", "summary") if key in data):
        raise HTTPException(422, "Title and summary must not be blank")
    if kind == "signal" and any(not data[key].strip() for key in ("claim_text", "rationale")):
        raise HTTPException(422, "Claim and rationale must not be blank")
    return data


def protect_transcript_candidate(kind: str, proposal: dict, material: Material, passage: SourcePassage) -> None:
    if kind != "signal" or material.source_kind != "lecture_transcript":
        return
    if proposal["evidence_level"] != "E0":
        raise HTTPException(422, "Unverified transcript excerpts remain E0")
    required_kind = "student_note" if material.original_name == "fixture" else "source_excerpt"
    if proposal["claim_kind"] != required_kind or proposal["speaker"] is not None:
        raise HTTPException(422, "Transcript provenance and unknown speaker cannot be changed")
    if proposal["claim_text"] != passage.text:
        raise HTTPException(422, "Transcript excerpt must match the finalized segment")


def read(row: CandidateChange, passage: SourcePassage, material: Material) -> dict[str, object]:
    return {"id": row.id, "course_id": row.course_id, "passage_id": row.passage_id,
            "kind": row.kind, "status": row.status, "proposal": row.proposal,
            "accepted_id": row.accepted_id, "created_at": row.created_at,
            "reviewed_at": row.reviewed_at, "material_id": material.id, "material_title": material.title,
            "locator_kind": passage.locator_kind, "locator_index": passage.locator_index,
            "source_text": passage.text, "source_current": material.is_current}


def candidate_query(course_id: int):
    return (select(CandidateChange, SourcePassage, Material)
            .join(SourcePassage, SourcePassage.id == CandidateChange.passage_id)
            .join(Material, Material.id == SourcePassage.material_id)
            .where(CandidateChange.course_id == course_id))


def load(db: Session, course_id: int, candidate_id: int):
    result = db.execute(candidate_query(course_id).where(CandidateChange.id == candidate_id)).first()
    if result is None:
        raise HTTPException(404, "Candidate not found in this course")
    return result


@router.post("/materials/{material_id}/passages/{passage_id}/suggest-concepts")
def suggest_from_passage(course_id: int, material_id: int, passage_id: int, payload: SuggestRequest,
                         db: Session = Depends(get_db)) -> dict[str, object]:
    if not settings.cloud_llm_enabled:
        raise HTTPException(403, "Cloud text inference is disabled in local configuration")
    result = db.execute(select(SourcePassage, Material).join(Material, Material.id == SourcePassage.material_id)
                        .where(SourcePassage.id == passage_id, Material.id == material_id,
                               Material.course_id == course_id)).first()
    if result is None:
        raise HTTPException(404, "Passage not found in this course material")
    passage, material = result
    source_text = passage.text
    db.expunge_all()
    db.rollback()  # No database transaction remains open while the external CLI runs.
    try:
        suggestions = suggest_concepts(source_text, payload.provider)
    except ProviderError as error:
        raise HTTPException(503, str(error)) from error
    created: list[CandidateChange] = []
    for suggestion in suggestions.concepts:
        row = CandidateChange(course_id=course_id, passage_id=passage_id, kind="concept", status="pending",
                              proposal={"title": suggestion.title, "summary": suggestion.summary, "group_id": None})
        db.add(row)
        created.append(row)
    db.flush()
    items = [read(row, passage, material) for row in created]
    db.commit()
    return {"items": items, "provider": payload.provider,
            "source_passage_id": passage_id, "review_required": True}


@router.get("/candidates")
def list_candidates(course_id: int, status: CandidateStatus | None = None,
                    limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
                    db: Session = Depends(get_db)) -> dict[str, object]:
    require_course(db, course_id)
    count_query = select(func.count(CandidateChange.id)).where(CandidateChange.course_id == course_id)
    query = candidate_query(course_id)
    if status:
        count_query = count_query.where(CandidateChange.status == status)
        query = query.where(CandidateChange.status == status)
    total = db.scalar(count_query) or 0
    rows = db.execute(query.order_by(CandidateChange.created_at, CandidateChange.id)
                      .limit(limit).offset(offset)).all()
    return {"items": [read(*row) for row in rows], "total": total, "limit": limit, "offset": offset}


@router.post("/candidates", status_code=201)
def create_candidate(course_id: int, payload: CandidateInput, db: Session = Depends(get_db)) -> dict[str, object]:
    require_course(db, course_id)
    passage, material = source_for(db, course_id, payload.passage_id)
    proposal = validated(payload.kind, payload.proposal)
    protect_transcript_candidate(payload.kind, proposal, material, passage)
    row = CandidateChange(course_id=course_id, passage_id=payload.passage_id,
                          kind=payload.kind, proposal=proposal, status="pending")
    db.add(row)
    db.commit()
    db.refresh(row)
    return read(row, passage, material)


@router.patch("/candidates/{candidate_id}")
def edit_candidate(course_id: int, candidate_id: int, payload: CandidatePatch,
                   db: Session = Depends(get_db)) -> dict[str, object]:
    row, passage, material = load(db, course_id, candidate_id)
    if row.status != "pending":
        raise HTTPException(409, "Only pending candidates can be edited")
    proposal = validated(row.kind, payload.proposal)
    protect_transcript_candidate(row.kind, proposal, material, passage)
    row.proposal = proposal
    db.commit()
    return read(row, passage, material)


def concept_in_course(db: Session, course_id: int, concept_id: int) -> KnowledgePoint:
    concept = db.scalar(select(KnowledgePoint).where(KnowledgePoint.id == concept_id, KnowledgePoint.course_id == course_id))
    if concept is None:
        raise HTTPException(422, "Concept must belong to this course")
    return concept


@router.post("/candidates/{candidate_id}/accept")
def accept_candidate(course_id: int, candidate_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    row, passage, material = load(db, course_id, candidate_id)
    if row.status != "pending":
        raise HTTPException(409, "Candidate was already reviewed")
    proposal = validated(row.kind, row.proposal)
    protect_transcript_candidate(row.kind, proposal, material, passage)
    if row.kind == "concept":
        group_id = proposal["group_id"]
        if group_id is not None and db.scalar(select(ConceptGroup.id).where(ConceptGroup.id == group_id, ConceptGroup.course_id == course_id)) is None:
            raise HTTPException(422, "Group must belong to this course")
        created = KnowledgePoint(course_id=course_id, source_passage_id=passage.id, title=proposal["title"],
                                 summary=proposal["summary"], group_id=group_id, provenance="accepted_candidate")
    elif row.kind == "relation":
        if proposal["source_id"] == proposal["target_id"]:
            raise HTTPException(422, "A relation needs two distinct concepts")
        concept_in_course(db, course_id, proposal["source_id"])
        concept_in_course(db, course_id, proposal["target_id"])
        created = KnowledgeRelation(course_id=course_id, provenance="accepted_candidate", **proposal)
    else:
        concept_in_course(db, course_id, proposal["concept_id"])
        evidence = EvidenceRecord(course_id=course_id, passage_id=passage.id,
                                  claim_text=proposal["claim_text"], claim_kind=proposal["claim_kind"],
                                  speaker=proposal["speaker"], source_note=proposal["source_note"],
                                  verification="unverified")
        db.add(evidence)
        db.flush()
        created = ProfessorSignal(course_id=course_id, concept_id=proposal["concept_id"], evidence_id=evidence.id,
                                  signal_type=proposal["signal_type"], title=proposal["title"],
                                  rationale=proposal["rationale"], evidence_level=proposal["evidence_level"])
    db.add(created)
    try:
        db.flush()
        row.status = "accepted"
        row.accepted_id = created.id
        row.reviewed_at = datetime.now(timezone.utc)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(409, "Candidate conflicts with existing course data") from error
    return read(row, passage, material)


@router.post("/candidates/{candidate_id}/reject")
def reject_candidate(course_id: int, candidate_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    row, passage, material = load(db, course_id, candidate_id)
    if row.status != "pending":
        raise HTTPException(409, "Candidate was already reviewed")
    row.status = "rejected"
    row.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    return read(row, passage, material)
