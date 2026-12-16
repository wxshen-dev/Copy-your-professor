"""Exam settings and topic decision routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.contracts.exam import ExamCreate, ExamPage, ExamRead, ExamUpdate, PlanItemRead, PlanItemUpdate, PlanRead, PlanRequest, TopicPage, TopicRead, TopicRevisionRead, TopicUpdate
from app.persistence.database import get_db
from app.services import exam as use_case
from app.services import study_plans


router = APIRouter()


@router.get("/courses/{course_id}/assessments", response_model=ExamPage)
def list_exams(course_id: int, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), db: Session = Depends(get_db)) -> ExamPage:
    return use_case.list_exams(course_id, limit, offset, db)


@router.post("/courses/{course_id}/assessments", response_model=ExamRead, status_code=201)
def create_exam(course_id: int, payload: ExamCreate, db: Session = Depends(get_db)) -> ExamRead:
    return use_case.create_exam(course_id, payload, db)


@router.patch("/courses/{course_id}/assessments/{assessment_id}", response_model=ExamRead)
def update_exam(course_id: int, assessment_id: int, payload: ExamUpdate, db: Session = Depends(get_db)) -> ExamRead:
    return use_case.update_exam(course_id, assessment_id, payload, db)


@router.get("/assessments/{assessment_id}/topics", response_model=TopicPage)
def list_topics(assessment_id: int, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), db: Session = Depends(get_db)) -> TopicPage:
    return use_case.list_topics(assessment_id, limit, offset, db)


@router.patch("/assessments/{assessment_id}/topics/{concept_id}", response_model=TopicRead)
def update_topic(assessment_id: int, concept_id: int, payload: TopicUpdate, db: Session = Depends(get_db)) -> TopicRead:
    return use_case.update_topic(assessment_id, concept_id, payload, db)


@router.get("/assessments/{assessment_id}/topics/{concept_id}/revisions", response_model=list[TopicRevisionRead])
def topic_revisions(assessment_id: int, concept_id: int, db: Session = Depends(get_db)) -> list[TopicRevisionRead]:
    return use_case.topic_revisions(assessment_id, concept_id, db)


@router.get("/assessments/{assessment_id}/plan", response_model=PlanRead | None)
def active_plan(assessment_id: int, db: Session = Depends(get_db)) -> PlanRead | None:
    return study_plans.active_plan(assessment_id, db)


@router.post("/assessments/{assessment_id}/plan", response_model=PlanRead, status_code=201)
def generate_plan(assessment_id: int, payload: PlanRequest, db: Session = Depends(get_db)) -> PlanRead:
    return study_plans.generate_plan(assessment_id, payload.budget_minutes, db)


@router.patch("/plan-items/{item_id}", response_model=PlanItemRead)
def update_plan_item(item_id: int, payload: PlanItemUpdate, db: Session = Depends(get_db)) -> PlanItemRead:
    return study_plans.update_plan_item(item_id, payload.status, db)
