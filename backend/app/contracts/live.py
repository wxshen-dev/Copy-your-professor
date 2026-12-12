"""Live request and domain types."""

from typing import Literal
from pydantic import BaseModel, Field

LectureMode = Literal["captions_only", "discussion_support"]


LectureOrigin = Literal["microphone", "fixture"]


class LectureStart(BaseModel):
    mode: LectureMode
    origin: LectureOrigin
    permission_confirmed: bool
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
