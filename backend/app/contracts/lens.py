"""Lens request and domain types."""

from typing import Literal
from pydantic import BaseModel, Field

ClaimKind = Literal["rubric", "instructor_statement", "source_excerpt", "reference_analysis", "student_note"]


Verification = Literal["unverified", "verified", "conflicted"]


SignalType = Literal["exam_related", "lecture_emphasis", "reading_based", "reasoning_pattern", "answer_expectation"]


EvidenceLevel = Literal["E0", "E1", "E2", "E3"]


class EvidenceInput(BaseModel):
    passage_id: int
    claim_text: str = Field(min_length=1, max_length=5000)
    claim_kind: ClaimKind
    speaker: str | None = Field(default=None, max_length=160)
    source_note: str | None = Field(default=None, max_length=400)


class EvidencePatch(BaseModel):
    claim_text: str | None = Field(default=None, min_length=1, max_length=5000)
    claim_kind: ClaimKind | None = None
    speaker: str | None = Field(default=None, max_length=160)
    source_note: str | None = Field(default=None, max_length=400)
    verification: Verification | None = None


class SignalInput(BaseModel):
    concept_id: int
    evidence_id: int
    signal_type: SignalType
    title: str = Field(min_length=1, max_length=240)
    rationale: str = Field(min_length=1, max_length=5000)
    evidence_level: EvidenceLevel


class SignalPatch(BaseModel):
    signal_type: SignalType | None = None
    title: str | None = Field(default=None, min_length=1, max_length=240)
    rationale: str | None = Field(default=None, min_length=1, max_length=5000)
    evidence_level: EvidenceLevel | None = None


class SignalWithEvidenceInput(BaseModel):
    concept_id: int
    claim_text: str = Field(min_length=1, max_length=5000)
    claim_kind: ClaimKind
    speaker: str | None = Field(default=None, max_length=160)
    source_note: str | None = Field(default=None, max_length=400)
    signal_type: SignalType
    title: str = Field(min_length=1, max_length=240)
    rationale: str = Field(min_length=1, max_length=5000)
    evidence_level: EvidenceLevel


class RelationEvidenceInput(BaseModel):
    evidence_id: int
