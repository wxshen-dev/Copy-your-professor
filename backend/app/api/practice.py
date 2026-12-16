"""HTTP boundary for source-backed route practice."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.contracts.practice import ManualQuestionCreate, QuestionPage, QuestionPublish, QuestionRead, PracticeResult, PracticeReview, PracticeRouteRead, PracticeSubmit, ResultPage
from app.persistence.database import get_db
from app.services import practice as use_case

router = APIRouter()


@router.get("/courses/{course_id}/practice-routes", response_model=list[PracticeRouteRead])
def list_practice_routes(course_id: int, db: Session = Depends(get_db)) -> list[PracticeRouteRead]:
    return use_case.list_practice_routes(course_id, db)


@router.post("/courses/{course_id}/questions/generate", response_model=QuestionRead, status_code=201)
def publish_question(course_id: int, payload: QuestionPublish, db: Session = Depends(get_db)) -> QuestionRead:
    return use_case.publish_question(course_id, payload.route_id, db)


@router.post("/courses/{course_id}/questions", response_model=QuestionRead, status_code=201)
def create_question(course_id: int, payload: ManualQuestionCreate, db: Session = Depends(get_db)) -> QuestionRead:
    return use_case.create_manual_question(course_id, payload, db)


@router.get("/courses/{course_id}/questions", response_model=QuestionPage)
def list_questions(course_id: int, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), db: Session = Depends(get_db)) -> QuestionPage:
    return use_case.list_questions(course_id, limit, offset, db)


@router.post("/questions/{question_id}/attempts", response_model=PracticeResult, status_code=201)
def submit_answer(question_id: int, payload: PracticeSubmit, db: Session = Depends(get_db)) -> PracticeResult:
    return use_case.submit_answer(question_id, payload, db)


@router.get("/courses/{course_id}/practice-attempts", response_model=ResultPage)
def list_results(course_id: int, question_id: int | None = None, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), db: Session = Depends(get_db)) -> ResultPage:
    return use_case.list_results(course_id, question_id, limit, offset, db)


@router.get("/practice-attempts/{attempt_id}", response_model=PracticeResult)
def get_result(attempt_id: int, db: Session = Depends(get_db)) -> PracticeResult:
    return use_case.get_result(attempt_id, db)


@router.patch("/practice-attempts/{attempt_id}/review", response_model=PracticeResult)
def review_answer(attempt_id: int, payload: PracticeReview, db: Session = Depends(get_db)) -> PracticeResult:
    return use_case.review_answer(attempt_id, payload, db)
