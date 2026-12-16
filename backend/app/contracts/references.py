from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SearchConsent(BaseModel):
    consent: Literal[True]


class Match(BaseModel):
    model_config = ConfigDict(extra="forbid")
    material_id: int
    passage_id: int | None
    reason: str = Field(min_length=1, max_length=220)


class Selection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    matches: list[Match] = Field(max_length=12)
    unmatched_titles: list[str] = Field(max_length=5)


class Reference(Match):
    title: str
    kind: str
    attached: bool
    page: int | None
    related_pages: list[int] = Field(default_factory=list)
    local_match: bool = False
    requirement: str | None = None
    evidence: str | None = None


class ReferenceResults(BaseModel):
    items: list[Reference]
    links: list[str]
    unmatched_titles: list[str]
    limited: bool
    outdated: bool = False


class ReferenceStatus(BaseModel):
    pack: ReferenceResults | None
    enabled: bool
    restricted: bool = False
    policy_excerpt: str | None = None
