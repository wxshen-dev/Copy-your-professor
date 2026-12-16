"""Assessment settings and assessment-specific topic decisions."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ExamCreate(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    due_at: datetime | None = None
    format_note: str | None = Field(default=None, max_length=4000)
    allowed_aids: str | None = Field(default=None, max_length=4000)
    scope_note: str | None = Field(default=None, max_length=4000)
    rules_source: str | None = Field(default=None, max_length=4000)


class ExamUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=240)
    due_at: datetime | None = None
    format_note: str | None = Field(default=None, max_length=4000)
    allowed_aids: str | None = Field(default=None, max_length=4000)
    scope_note: str | None = Field(default=None, max_length=4000)
    rules_source: str | None = Field(default=None, max_length=4000)


class ExamRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: int
    title: str
    due_at: datetime | None
    format_note: str | None
    allowed_aids: str | None
    scope_note: str | None
    rules_source: str | None
    kind: Literal["exam"]
    origin: Literal["manual", "canvas_quiz"]
    html_url: str | None


class ExamPage(BaseModel):
    items: list[ExamRead]
    total: int
    limit: int
    offset: int


class TopicUpdate(BaseModel):
    scope: Literal["unknown", "in", "out"]
    importance: Literal["unknown", "low", "medium", "high"]
    reason: str = Field(min_length=1, max_length=4000)
    source_passage_id: int | None = None


class TopicRead(BaseModel):
    topic_id: int | None
    concept_id: int
    title: str
    concept_source_passage_id: int
    material_id: int
    source_title: str
    locator_kind: str
    locator_index: int
    provenance: str
    evidence_level: Literal["E0", "E1", "E2", "E3"]
    scope: Literal["unknown", "in", "out"]
    importance: Literal["unknown", "low", "medium", "high"]
    rationale: str | None
    source_passage_id: int | None
    updated_at: datetime | None


class TopicPage(BaseModel):
    items: list[TopicRead]
    total: int
    limit: int
    offset: int


class TopicRevisionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    topic_id: int
    old_scope: str
    new_scope: str
    old_importance: str
    new_importance: str
    reason: str
    source_passage_id: int | None
    created_at: datetime


class PlanRequest(BaseModel):
    budget_minutes: int = Field(ge=15, le=1440)


class PlanItemRead(BaseModel):
    id: int
    concept_id: int
    title: str
    task_kind: Literal["confirm_scope", "diagnostic", "review"]
    estimated_minutes: int
    reason: str
    status: Literal["pending", "completed", "skipped"]
    position: int


class PlanRead(BaseModel):
    id: int
    assessment_id: int
    budget_minutes: int
    scheduled_minutes: int
    remaining_minutes: int
    created_at: datetime
    items: list[PlanItemRead]


class PlanItemUpdate(BaseModel):
    status: Literal["pending", "completed", "skipped"]


class TodayPlanItemRead(PlanItemRead):
    assessment_id: int
    exam_title: str
    due_at: datetime | None
    course_id: int
    course_name: str
    course_code: str | None
