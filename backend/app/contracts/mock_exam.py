"""Mock-exam contracts; rubric is absent until the run is submitted."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class MockExamCreate(BaseModel):
    question_count: int = Field(default=5, ge=1, le=10)


class MockExamAnswer(BaseModel):
    answer_text: str = Field(max_length=10000)


class MockQuestion(BaseModel):
    id: int
    title: str
    prompt: str
    question_type: str
    provenance: str
    rubric: list[dict] | None = None


class MockExamRead(BaseModel):
    id: int
    course_id: int
    assessment_id: int
    status: Literal["in_progress", "submitted"]
    rules_note: str
    questions: list[MockQuestion]
    answers: dict[str, str]
    created_at: datetime
    submitted_at: datetime | None


class MockExamSummary(BaseModel):
    id: int
    status: str
    question_count: int
    answered_count: int
    created_at: datetime
    submitted_at: datetime | None


class MockExamPage(BaseModel):
    items: list[MockExamSummary]
    total: int
