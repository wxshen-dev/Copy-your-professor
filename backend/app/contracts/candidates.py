"""Candidates request and domain types."""

from typing import Literal
from pydantic import BaseModel, Field
from app.contracts.graph import RelationType
from app.contracts.lens import ClaimKind, EvidenceLevel, SignalType
from app.integrations.llm import Provider

CandidateKind = Literal["concept", "relation", "signal"]


CandidateStatus = Literal["pending", "accepted", "rejected"]


class ConceptProposal(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    summary: str = Field(min_length=1, max_length=5000)
    group_id: int | None = None


class RelationProposal(BaseModel):
    source_id: int
    target_id: int
    relation_type: RelationType
    label: str = Field(default="", max_length=160)


class SignalProposal(BaseModel):
    concept_id: int
    claim_text: str = Field(min_length=1, max_length=5000)
    claim_kind: ClaimKind
    speaker: str | None = Field(default=None, max_length=160)
    source_note: str | None = Field(default=None, max_length=400)
    signal_type: SignalType
    title: str = Field(min_length=1, max_length=240)
    rationale: str = Field(min_length=1, max_length=5000)
    evidence_level: EvidenceLevel


PROPOSAL_MODELS = {"concept": ConceptProposal, "relation": RelationProposal, "signal": SignalProposal}


class CandidateInput(BaseModel):
    passage_id: int
    kind: CandidateKind
    proposal: dict


class CandidatePatch(BaseModel):
    proposal: dict


class SuggestRequest(BaseModel):
    provider: Provider
