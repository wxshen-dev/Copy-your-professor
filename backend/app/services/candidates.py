"""Candidates use cases and query behavior."""

from app.core.errors import UseCaseError


from datetime import datetime, timezone

from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.services.courses import require_course
from app.services.lens import source_for
from app.integrations.llm import ProviderError, suggest_concepts
from app.core.config import settings
from app.persistence.models import CandidateChange, ConceptGroup, EvidenceRecord, KnowledgePoint, KnowledgeRelation, Material, ProfessorSignal, SourcePassage


from app.contracts.candidates import PROPOSAL_MODELS

def validated(kind: str, proposal: dict) -> dict:
    try:
        value = PROPOSAL_MODELS[kind].model_validate(proposal)
    except ValidationError as error:
        raise UseCaseError("invalid", error.errors()) from error
    data = value.model_dump()
    if any(not data[key].strip() for key in ("title", "summary") if key in data):
        raise UseCaseError("invalid", "Title and summary must not be blank")
    if kind == "signal" and any(not data[key].strip() for key in ("claim_text", "rationale")):
        raise UseCaseError("invalid", "Claim and rationale must not be blank")
    return data


def protect_transcript_candidate(kind: str, proposal: dict, material: Material, passage: SourcePassage) -> None:
    if kind != "signal" or material.source_kind != "lecture_transcript":
        return
    if proposal["evidence_level"] != "E0":
        raise UseCaseError("invalid", "Unverified transcript excerpts remain E0")
    required_kind = "student_note" if material.original_name == "fixture" else "source_excerpt"
    if proposal["claim_kind"] != required_kind or proposal["speaker"] is not None:
        raise UseCaseError("invalid", "Transcript provenance and unknown speaker cannot be changed")
    if proposal["claim_text"] != passage.text:
        raise UseCaseError("invalid", "Transcript excerpt must match the finalized segment")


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
        raise UseCaseError("not_found", "Candidate not found in this course")
    return result


def suggest_from_passage(course_id, material_id, passage_id, payload, db):
    if not settings.cloud_llm_enabled:
        raise UseCaseError("forbidden", "Cloud text inference is disabled in local configuration")
    result = db.execute(select(SourcePassage, Material).join(Material, Material.id == SourcePassage.material_id)
                        .where(SourcePassage.id == passage_id, Material.id == material_id,
                               Material.course_id == course_id)).first()
    if result is None:
        raise UseCaseError("not_found", "Passage not found in this course material")
    passage, material = result
    source_text = passage.text
    db.expunge_all()
    db.rollback()  # No database transaction remains open while the external CLI runs.
    try:
        suggestions = suggest_concepts(source_text, payload.provider)
    except ProviderError as error:
        raise UseCaseError("unavailable", str(error)) from error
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


def list_candidates(course_id, status, limit, offset, db):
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


def create_candidate(course_id, payload, db):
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


def edit_candidate(course_id, candidate_id, payload, db):
    row, passage, material = load(db, course_id, candidate_id)
    if row.status != "pending":
        raise UseCaseError("conflict", "Only pending candidates can be edited")
    proposal = validated(row.kind, payload.proposal)
    protect_transcript_candidate(row.kind, proposal, material, passage)
    row.proposal = proposal
    db.commit()
    return read(row, passage, material)


def concept_in_course(db: Session, course_id: int, concept_id: int) -> KnowledgePoint:
    concept = db.scalar(select(KnowledgePoint).where(KnowledgePoint.id == concept_id, KnowledgePoint.course_id == course_id))
    if concept is None:
        raise UseCaseError("invalid", "Concept must belong to this course")
    return concept


def accept_candidate(course_id, candidate_id, db):
    row, passage, material = load(db, course_id, candidate_id)
    if row.status != "pending":
        raise UseCaseError("conflict", "Candidate was already reviewed")
    proposal = validated(row.kind, row.proposal)
    protect_transcript_candidate(row.kind, proposal, material, passage)
    if row.kind == "concept":
        group_id = proposal["group_id"]
        if group_id is not None and db.scalar(select(ConceptGroup.id).where(ConceptGroup.id == group_id, ConceptGroup.course_id == course_id)) is None:
            raise UseCaseError("invalid", "Group must belong to this course")
        created = KnowledgePoint(course_id=course_id, source_passage_id=passage.id, title=proposal["title"],
                                 summary=proposal["summary"], group_id=group_id, provenance="accepted_candidate")
    elif row.kind == "relation":
        if proposal["source_id"] == proposal["target_id"]:
            raise UseCaseError("invalid", "A relation needs two distinct concepts")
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
        raise UseCaseError("conflict", "Candidate conflicts with existing course data") from error
    return read(row, passage, material)


def reject_candidate(course_id, candidate_id, db):
    row, passage, material = load(db, course_id, candidate_id)
    if row.status != "pending":
        raise UseCaseError("conflict", "Candidate was already reviewed")
    row.status = "rejected"
    row.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    return read(row, passage, material)
