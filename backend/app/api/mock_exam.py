"""Mock-exam transport; exam rules and answer visibility live in the service."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.contracts.mock_exam import MockExamAnswer, MockExamCreate, MockExamPage, MockExamRead
from app.persistence.database import get_db
from app.services import mock_exam as use_case

router = APIRouter()


@router.post("/assessments/{assessment_id}/mock-exams", response_model=MockExamRead, status_code=201)
def create(assessment_id: int, payload: MockExamCreate, db: Session = Depends(get_db)) -> MockExamRead:
    return use_case.create(assessment_id, payload.question_count, db)


@router.get("/assessments/{assessment_id}/mock-exams", response_model=MockExamPage)
def list_runs(assessment_id: int, db: Session = Depends(get_db)) -> MockExamPage:
    return use_case.list_runs(assessment_id, db)


@router.get("/mock-exams/{run_id}", response_model=MockExamRead)
def get(run_id: int, db: Session = Depends(get_db)) -> MockExamRead:
    return use_case.get(run_id, db)


@router.put("/mock-exams/{run_id}/answers/{question_id}", response_model=MockExamRead)
def answer(run_id: int, question_id: int, payload: MockExamAnswer, db: Session = Depends(get_db)) -> MockExamRead:
    return use_case.answer(run_id, question_id, payload.answer_text, db)


@router.post("/mock-exams/{run_id}/submit", response_model=MockExamRead)
def submit(run_id: int, db: Session = Depends(get_db)) -> MockExamRead:
    return use_case.submit(run_id, db)
