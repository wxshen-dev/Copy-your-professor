"""Candidates transport routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.persistence.database import get_db
from app.contracts.candidates import CandidateInput, CandidatePatch, CandidateStatus, SuggestRequest
from app.services import candidates as use_case

router = APIRouter(prefix="/courses/{course_id}")


@router.post("/materials/{material_id}/passages/{passage_id}/suggest-concepts")
def suggest_from_passage(course_id: int, material_id: int, passage_id: int, payload: SuggestRequest,
                         db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.suggest_from_passage(course_id, material_id, passage_id, payload, db)


@router.get("/candidates")
def list_candidates(course_id: int, status: CandidateStatus | None = None,
                    limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
                    db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.list_candidates(course_id, status, limit, offset, db)


@router.post("/candidates", status_code=201)
def create_candidate(course_id: int, payload: CandidateInput, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.create_candidate(course_id, payload, db)


@router.patch("/candidates/{candidate_id}")
def edit_candidate(course_id: int, candidate_id: int, payload: CandidatePatch,
                   db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.edit_candidate(course_id, candidate_id, payload, db)


@router.post("/candidates/{candidate_id}/accept")
def accept_candidate(course_id: int, candidate_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.accept_candidate(course_id, candidate_id, db)


@router.post("/candidates/{candidate_id}/reject")
def reject_candidate(course_id: int, candidate_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.reject_candidate(course_id, candidate_id, db)
