"""Commands and review data for one course's material categories."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Definition = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=400)]
SourceKey = Annotated[str, StringConstraints(pattern=r"^[rm][0-9]{1,20}$")]
Provider = Literal["codex_cli", "claude_cli"]
Family = Literal["syllabus", "assignments", "exams", "reading", "class", "updates", "info"]
FAMILIES: dict[Family, str] = {
    "syllabus": "Syllabus",
    "assignments": "Assignments",
    "exams": "Exams & quizzes",
    "reading": "Readings & resources",
    "class": "Class & discussion",
    "updates": "Announcements",
    "info": "Course info",
}


class CategoryInput(BaseModel):
    name: Name
    definition: Definition
    family: Family | None = None


class CategoryInfo(CategoryInput):
    id: int
    origin: str


class ModuleInfo(BaseModel):
    id: int
    title: str


class Catalog(BaseModel):
    families: dict[Family, str] = FAMILIES
    categories: list[CategoryInfo]
    modules: list[ModuleInfo]
    pending: int
    eligible: int
    unlocked: int
    providers: list[Provider]


class ManualChoice(BaseModel):
    source_key: SourceKey
    category_id: int | None = Field(gt=0)
    family_only: Family | None = None
    locked: bool = True

    @model_validator(mode="after")
    def check_target(self):
        if self.family_only and self.category_id:
            raise ValueError("Select either a broad group or a course category")
        return self


class RunRequest(BaseModel):
    provider: Provider
    consent: Literal[True]
    model: str = Field(default="", max_length=100, pattern=r"^([a-zA-Z0-9][a-zA-Z0-9._:/-]*)?$")
    mode: Literal["changes", "all"] = "changes"


class RunResult(BaseModel):
    checked: int
    proposed: int


class ReviewRow(BaseModel):
    id: int
    source_key: str
    title: str
    before: str | None
    before_family: Family | None
    after: str | None
    after_family: Family | None
    definition: str | None
    reason: str
    state: str
    provider: str
    model: str | None
    prompt_version: str | None
    created_at: datetime
    batch: str | None
    can_undo: bool


class ReviewPage(BaseModel):
    items: list[ReviewRow]
    total: int


class ReviewAction(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=100)
    action: Literal["accept", "dismiss", "undo"]


class NewPurpose(CategoryInput):
    model_config = ConfigDict(extra="forbid")
    family: Family = Field(...)


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    source_key: SourceKey
    category_id: int | None
    new_category: NewPurpose | None
    family_only: Family | None
    reason: str = Field(min_length=1, max_length=320)

    @model_validator(mode="after")
    def check_target(self):
        if sum(t is not None for t in (self.category_id, self.new_category, self.family_only)) > 1:
            raise ValueError("Only one target allowed")
        return self


class ProposalBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[Proposal] = Field(max_length=32)
