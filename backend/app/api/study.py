"""Study card transport route."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.contracts.study import StudyContext, StudyOption
from app.persistence.database import get_db
from app.services import study as use_case

router = APIRouter()


@router.get("/courses/{course_id}/study-options", response_model=list[StudyOption])
def study_options(course_id: int, db: Session = Depends(get_db)) -> list[StudyOption]:
    return use_case.list_study_options(course_id, db)


@router.get("/courses/{course_id}/concepts/{concept_id}/study", response_model=StudyContext)
def study_context(course_id: int, concept_id: int, db: Session = Depends(get_db)) -> StudyContext:
    return use_case.get_study_context(course_id, concept_id, db)
