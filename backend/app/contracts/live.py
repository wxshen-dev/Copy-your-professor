"""Live request and domain types."""

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

LectureMode = Literal["captions_only", "discussion_support"]


LectureOrigin = Literal["microphone", "fixture", "manual"]


class LectureStart(BaseModel):
    mode: LectureMode
    origin: LectureOrigin
    permission_confirmed: bool
    background: str = Field(default="", max_length=5000)
    provider: Literal["codex_cli", "claude_cli"] | None = None


class SegmentInput(BaseModel):
    sequence: int = Field(ge=1)
    start_ms: int = Field(ge=0)
    end_ms: int = Field(gt=0)
    text: str = Field(min_length=1, max_length=5000)
    speaker: str | None = Field(default=None, max_length=160)


class QuestionPin(BaseModel):
    pinned: bool


class TranscriptCandidateInput(BaseModel):
    concept_id: int
    signal_type: Literal["exam_related", "lecture_emphasis", "reading_based", "reasoning_pattern", "answer_expectation"]
    title: str = Field(min_length=1, max_length=240)
    rationale: str = Field(min_length=1, max_length=5000)


class DiscussionConsent(BaseModel):
    permitted_discussion: bool
    share_context: bool = False


class ClassSlot(BaseModel):
    course_id: int
    start: datetime
    end: datetime | None
    module_id: int | None
    module_title: str | None
    number: int
    source_id: int
    source: Literal["syllabus", "announcement", "course_material", "reviewed"]
    canvas_url: str | None = None


class ClassItem(BaseModel):
    id: int
    title: str


class ClassContext(BaseModel):
    modules: list[ClassItem]
    module_id: int | None
    sources: list[ClassItem]
    background: str
    more: bool


class ClassSchedule(BaseModel):
    slots: list[ClassSlot]
