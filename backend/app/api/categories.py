"""Local material organization. No Canvas writes or implicit provider calls."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.contracts.categories import (
    Catalog,
    CategoryInfo,
    CategoryInput,
    ManualChoice,
    ReviewAction,
    ReviewPage,
    RunRequest,
    RunResult,
)
from app.persistence.database import get_db
from app.services import categories, category_analysis

Database = Annotated[Session, Depends(get_db)]
router = APIRouter(prefix="/courses/{course_id}/categories")


@router.get("")
def catalog(course_id: int, db: Database) -> Catalog:
    return categories.catalog(db, course_id)


@router.post("", status_code=201)
def create(course_id: int, data: CategoryInput, db: Database) -> CategoryInfo:
    return categories.save_category(db, course_id, data)


@router.patch("/{category_id}")
def edit(course_id: int, category_id: int, data: CategoryInput, db: Database) -> CategoryInfo:
    return categories.save_category(db, course_id, data, category_id)


@router.put("/assignment", status_code=204)
def assign(course_id: int, data: ManualChoice, db: Database) -> None:
    categories.assign(db, course_id, data)


@router.post("/analyze")
def analyze(course_id: int, data: RunRequest, db: Database) -> RunResult:
    return category_analysis.analyze(db, course_id, data)


@router.get("/review")
def review(
    course_id: int,
    db: Database,
    pending: bool = True,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
) -> ReviewPage:
    return categories.review(db, course_id, pending, offset, limit)


@router.post("/review")
def decide(course_id: int, data: ReviewAction, db: Database) -> dict[str, int]:
    return categories.decide(db, course_id, data)
