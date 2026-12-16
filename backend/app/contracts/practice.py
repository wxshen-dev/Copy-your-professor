"""Practice transport types. A question read never includes its rubric."""

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class QuestionPublish(BaseModel):
    route_id: int


class ManualCriterion(BaseModel):
    concept_id: int
    criterion: str = Field(min_length=1, max_length=4000)


class ManualQuestionCreate(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    prompt: str = Field(min_length=1, max_length=4000)
    question_type: Literal["recall", "comparison", "case"]
    criteria: list[ManualCriterion] = Field(min_length=1, max_length=10)


class PracticeRouteRead(BaseModel):
    id: int
    title: str
    provenance: str
    question_id: int | None


class QuestionRead(BaseModel):
    id: int
    course_id: int
    route_id: int | None
    question_type: Literal["recall", "comparison", "case", "route"]
    title: str
    prompt: str
    provenance: str
    step_count: int


class QuestionPage(BaseModel):
    items: list[QuestionRead]
    total: int
    limit: int
    offset: int


class PracticeSubmit(BaseModel):
    answer_text: str = Field(min_length=1, max_length=10000)
    self_rating: Literal["unsure", "partial", "confident"]


class RubricStep(BaseModel):
    concept_id: int
    concept_title: str
    criterion: str
    source_passage_id: int
    material_id: int
    locator_kind: str
    locator_index: int


class PracticeResult(BaseModel):
    id: int
    question_id: int
    course_id: int
    answer_text: str
    self_rating: str
    rubric: list[RubricStep]
    checked_steps: list[int] | None
    mistake_note: str | None
    reviewed_at: datetime | None
    created_at: datetime


class PracticeResultSummary(BaseModel):
    id: int
    question_id: int
    course_id: int
    self_rating: str
    checked_count: int
    reviewed_at: datetime | None
    created_at: datetime


class ResultPage(BaseModel):
    items: list[PracticeResultSummary]
    total: int
    limit: int
    offset: int


class PracticeReview(BaseModel):
    checked_steps: list[int] = Field(max_length=30)
    mistake_note: str | None = Field(default=None, max_length=4000)
