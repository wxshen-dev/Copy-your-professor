from datetime import datetime
from typing import Literal

from app.contracts.study_ai import SavedGuide
from pydantic import BaseModel, ConfigDict, Field
from app.contracts.exam import TodayPlanItemRead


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


class DisplayPreference(BaseModel):
    display_language: Literal["en", "bilingual", "zh"]


class LocalSettingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    tutor_language: Literal["zh", "en"]
    display_language: Literal["en", "bilingual", "zh"] = "en"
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
    source_kind: Literal["manual_text", "uploaded_text", "pdf", "canvas_html", "lecture_transcript", "attachment"]
    status: Literal["ready", "needs_ocr", "failed", "saved"]
    is_current: bool
    byte_size: int
    processing_error: str | None
    origin: Literal["manual", "canvas"] = "manual"
    canvas_url: str | None = None
    canvas_modules: list[str] = Field(default_factory=list)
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


class CanvasImage(BaseModel):
    file_id: int
    alt: str
    available: bool
    unavailable_in_canvas: bool = False


class CanvasFile(BaseModel):
    extension: str = "pdf"
    file_id: int
    name: str
    material_id: int | None = None


class PassageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    material_id: int
    locator_kind: Literal["paragraph", "pdf_page", "html_block", "transcript_time"]
    locator_index: int
    text: str
    files: list[CanvasFile] = Field(default_factory=list)
    unavailable_after: list[int] = Field(default_factory=list)
    images: list[CanvasImage] = Field(default_factory=list)
    pdfs: list[CanvasFile] = Field(default_factory=list)


class PassagePage(BaseModel):
    items: list[PassageRead]
    unavailable_links: list[str] = Field(default_factory=list)
    images: list[CanvasImage] = Field(default_factory=list)
    attachments: list[CanvasFile] = Field(default_factory=list)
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
    study_guide: SavedGuide | None = None
    translations: dict[str, dict[str, str]] = Field(default_factory=dict)
    id: int
    course_id: int
    provenance: str
    evidence_level: str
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


class TodayExamRead(BaseModel):
    id: int
    title: str
    due_at: datetime | None
    rules_source: str | None


class TodaySignalRead(BaseModel):
    id: int
    title: str
    rationale: str
    evidence_level: Literal["E0", "E1", "E2", "E3"]
    verification: str


class TodayLectureRead(BaseModel):
    id: int
    status: Literal["running", "paused", "ended"]
    mode: str
    origin: str
    started_at: datetime
    duration_ms: int | None


class TodayRead(BaseModel):
    items: list[TaskRead]
    completed_recently: list[TaskRead]
    total: int
    planned_items: list[TodayPlanItemRead]
    planned_total: int
    focus_exam: TodayExamRead | None
    signals: list[TodaySignalRead]
    classroom: TodayLectureRead | None

