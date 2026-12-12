from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CourseCreate(BaseModel):
    code: str | None = Field(default=None, max_length=40)
    name: str = Field(min_length=1, max_length=200)
    instructor: str | None = Field(default=None, max_length=160)
    term: str | None = Field(default=None, max_length=80)


class CourseRead(CourseCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class CoursePage(BaseModel):
    items: list[CourseRead]
    total: int
    limit: int
    offset: int


class LocalSettingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    tutor_language: Literal["zh", "en"]
    practice_language: Literal["zh", "en"]
    daily_budget_minutes: int = Field(ge=15, le=1440)
    classroom_mode: Literal["off", "captions_only"]


class ProviderCheckRequest(BaseModel):
    provider: Literal["codex_cli", "claude_cli", "openai_compatible_api"]


class ProviderCheckResult(BaseModel):
    provider: str
    executable_found: bool
    inference_verified: bool = False
    detail: str


class MaterialTextCreate(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    text: str = Field(min_length=1)


class MaterialRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: int
    title: str
    original_name: str | None
    source_kind: Literal["manual_text", "uploaded_text", "pdf", "canvas_html"]
    status: Literal["ready", "needs_ocr", "failed"]
    is_current: bool
    byte_size: int
    processing_error: str | None
    origin: Literal["manual", "canvas"] = "manual"
    created_at: datetime


class MaterialPage(BaseModel):
    items: list[MaterialRead]
    total: int
    ready: int
    needs_attention: int
    limit: int
    offset: int


class MaterialDetail(MaterialRead):
    passage_count: int


class PassageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    material_id: int
    locator_kind: Literal["paragraph", "pdf_page", "html_block"]
    locator_index: int
    text: str


class PassagePage(BaseModel):
    items: list[PassageRead]
    total: int
    limit: int
    offset: int


class ExplanationPart(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    what: str = Field(default="", max_length=5000)
    why: str = Field(default="", max_length=5000)
    example: str = Field(default="", max_length=5000)
    english: str = Field(default="", max_length=5000)


class KnowledgeCreate(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    summary: str = Field(min_length=1, max_length=4000)
    source_passage_id: int
    what_text: str | None = Field(default=None, max_length=5000)
    why_text: str | None = Field(default=None, max_length=5000)
    example_text: str | None = Field(default=None, max_length=5000)
    english_text: str | None = Field(default=None, max_length=5000)
    traps_text: str | None = Field(default=None, max_length=5000)
    why_matters: str | None = Field(default=None, max_length=5000)
    explanation_parts: list[ExplanationPart] | None = Field(default=None, max_length=10)


class KnowledgeUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=240)
    summary: str | None = Field(default=None, min_length=1, max_length=4000)
    source_passage_id: int | None = None
    group_id: int | None = None
    map_order: int | None = None
    what_text: str | None = Field(default=None, max_length=5000)
    why_text: str | None = Field(default=None, max_length=5000)
    example_text: str | None = Field(default=None, max_length=5000)
    english_text: str | None = Field(default=None, max_length=5000)
    traps_text: str | None = Field(default=None, max_length=5000)
    why_matters: str | None = Field(default=None, max_length=5000)
    explanation_parts: list[ExplanationPart] | None = Field(default=None, max_length=10)


class KnowledgeRead(BaseModel):
    id: int
    course_id: int
    title: str
    summary: str
    what_text: str | None
    why_text: str | None
    example_text: str | None
    english_text: str | None
    traps_text: str | None
    why_matters: str | None
    explanation_parts: list[ExplanationPart] | None
    source_passage_id: int
    source_title: str
    material_id: int
    group_id: int | None
    map_order: int | None
    locator_kind: str
    locator_index: int
    source_text: str | None = None
    created_at: datetime


class KnowledgePage(BaseModel):
    items: list[KnowledgeRead]
    total: int
    limit: int
    offset: int


class AttemptCreate(BaseModel):
    concept_id: int
    answer_text: str = Field(min_length=1, max_length=10000)
    self_rating: Literal["unsure", "partial", "confident"]


class AttemptRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: int
    concept_id: int
    answer_text: str
    self_rating: Literal["unsure", "partial", "confident"]
    created_at: datetime


class AttemptPage(BaseModel):
    items: list[AttemptRead]
    total: int
    limit: int
    offset: int


class TaskRead(BaseModel):
    id: int
    course_id: int
    course_name: str
    course_code: str | None
    concept_id: int
    concept_title: str
    created_at: datetime


class TodayRead(BaseModel):
    items: list[TaskRead]
    completed_recently: list[TaskRead]
    total: int

