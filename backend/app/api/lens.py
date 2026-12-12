"""Lens transport routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.persistence.database import get_db
from app.contracts.lens import EvidenceInput, EvidencePatch, EvidenceLevel, RelationEvidenceInput, SignalInput, SignalPatch, SignalWithEvidenceInput
from app.services import lens as use_case

router = APIRouter(prefix="/courses/{course_id}")


@router.get("/evidence")
def list_evidence(course_id: int, limit: int = Query(100, ge=1, le=100),
                  offset: int = Query(0, ge=0), db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.list_evidence(course_id, limit, offset, db)


@router.get("/relations/{relation_id}/evidence")
def list_relation_evidence(course_id: int, relation_id: int,
                           db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.list_relation_evidence(course_id, relation_id, db)


@router.post("/relations/{relation_id}/evidence", status_code=201)
def link_relation_evidence(course_id: int, relation_id: int, payload: RelationEvidenceInput,
                           db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.link_relation_evidence(course_id, relation_id, payload, db)


@router.delete("/relations/{relation_id}/evidence/{evidence_id}", status_code=204)
def unlink_relation_evidence(course_id: int, relation_id: int, evidence_id: int,
                             db: Session = Depends(get_db)) -> None:
    return use_case.unlink_relation_evidence(course_id, relation_id, evidence_id, db)


@router.get("/lens")
def get_lens(course_id: int, level: EvidenceLevel | None = None,
             limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
             db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.get_lens(course_id, level, limit, offset, db)


@router.post("/evidence", status_code=201)
def create_evidence(course_id: int, payload: EvidenceInput, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.create_evidence(course_id, payload, db)


@router.get("/evidence/{evidence_id}")
def get_evidence(course_id: int, evidence_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.get_evidence(course_id, evidence_id, db)


@router.patch("/evidence/{evidence_id}")
def update_evidence(course_id: int, evidence_id: int, payload: EvidencePatch, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.update_evidence(course_id, evidence_id, payload, db)


@router.post("/signals", status_code=201)
def create_signal(course_id: int, payload: SignalInput, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.create_signal(course_id, payload, db)


@router.post("/lens/signals", status_code=201)
def create_signal_with_evidence(course_id: int, payload: SignalWithEvidenceInput,
                                db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.create_signal_with_evidence(course_id, payload, db)


@router.patch("/signals/{signal_id}")
def update_signal(course_id: int, signal_id: int, payload: SignalPatch, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.update_signal(course_id, signal_id, payload, db)
