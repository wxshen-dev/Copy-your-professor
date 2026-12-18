"""Explicit one-shot actions. A read or a lecture ending never starts a provider."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.persistence.database import get_db
from app.contracts.study_ai import AcceptMap, Selection
from app.services import map_generation, study_sources

router = APIRouter()


@router.get("/courses/{course_id}/study-sources")
def sources(course_id: int, offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    return study_sources.sources(course_id, offset, db)


@router.get("/courses/{course_id}/map-labels")
def labels(course_id: int, graph: bool = False, db: Session = Depends(get_db)) -> dict[str, dict[str, str]]:
    return map_generation.labels(course_id, graph, db)


@router.get("/courses/{course_id}/map-review")
def review(course_id: int, db: Session = Depends(get_db)):
    return map_generation.review(course_id, db)


@router.post("/courses/{course_id}/map-review")
def generate(course_id: int, payload: Selection, db: Session = Depends(get_db)):
    return map_generation.generate(course_id, payload, db)


@router.post("/courses/{course_id}/map-review/apply")
def apply(course_id: int, payload: AcceptMap, db: Session = Depends(get_db)):
    return map_generation.apply(course_id, payload, db)


@router.get("/courses/{course_id}/concepts/{concept_id}/references")
def references(course_id: int, concept_id: int, db: Session = Depends(get_db)):
    return map_generation.references(course_id, concept_id, db)
