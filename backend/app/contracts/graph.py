"""Graph request and domain types."""

from typing import Literal
from pydantic import BaseModel, Field

RelationType = Literal["prerequisite", "supports", "contrasts", "leads_to", "applies_to", "reference_relation"]


class GroupInput(BaseModel):
    position: int = Field(ge=0)
    title: str = Field(min_length=1, max_length=240)
    subtitle: str | None = Field(default=None, max_length=240)


class GroupPatch(BaseModel):
    position: int | None = Field(default=None, ge=0)
    title: str | None = Field(default=None, min_length=1, max_length=240)
    subtitle: str | None = Field(default=None, max_length=240)


class RelationInput(BaseModel):
    source_id: int
    target_id: int
    relation_type: RelationType
    label: str = Field(default="", max_length=160)


class RelationPatch(BaseModel):
    relation_type: RelationType | None = None
    label: str | None = Field(default=None, max_length=160)


class StepInput(BaseModel):
    concept_id: int
    guidance: str = Field(default="", max_length=4000)


class RouteInput(BaseModel):
    position: int = Field(ge=0)
    title: str = Field(min_length=1, max_length=240)
    question: str | None = Field(default=None, max_length=2000)
    steps: list[StepInput] = Field(min_length=2, max_length=30)


class RoutePatch(BaseModel):
    position: int | None = Field(default=None, ge=0)
    title: str | None = Field(default=None, min_length=1, max_length=240)
    question: str | None = Field(default=None, max_length=2000)
    steps: list[StepInput] | None = Field(default=None, min_length=2, max_length=30)
