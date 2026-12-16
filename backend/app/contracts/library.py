"""Course library filters and compact, content-free inventory results."""

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, computed_field

from app.contracts.categories import FAMILIES, Family

# Numeric IDs name saved course categories. Automatic links only filter the library.
DetailKey = Annotated[int, Field(ge=-1)] | Annotated[str, Field(pattern=r"^auto:[a-z_]{1,32}$")]


class LibraryQuery(BaseModel):
    include_page_assets: bool = False
    week_offset: int = Field(default=0, ge=-5200, le=5200)
    view: Literal["week", "category", "source", "type", "module", "all", "work"] = "type"
    purpose: int = Field(default=0, ge=-1)
    detail: DetailKey = 0
    review: Literal["all", "pending"] = "all"
    module: int = Field(default=0, ge=0)
    canvas_type: str = Field(default="", max_length=32)
    format: str = Field(default="", max_length=12)
    attached: Literal["any", "yes", "no"] = "any"
    submission: Literal[
        "all",
        "work",
        "activities",
        "online",
        "submitted",
        "unsubmitted",
        "graded_only",
        "missing",
        "optional",
        "excused",
        "check",
    ] = "all"
    requirement: Literal["all", "required", "optional", "no_upload", "review"] = "all"
    activity: Literal[
        "", "assignment", "discussion", "quiz", "reading", "preparation", "class", "appointment", "activity"
    ] = ""
    grading: Literal["all", "points", "not_scored", "excluded", "recorded"] = "all"
    group: str = Field(default="", max_length=50)
    origin: Literal["all", "canvas", "manual", "classroom"] = "all"
    method: Literal[
        "all",
        "basic_lti_launch",
        "online_upload",
        "online_text_entry",
        "online_url",
        "media_recording",
        "discussion_topic",
        "online_quiz",
        "external_tool",
        "on_paper",
        "student_annotation",
    ] = "all"
    deadline: Literal["all", "past", "week", "upcoming", "undated"] = "all"
    status: Literal[
        "all",
        "activities",
        "work",
        "saved",
        "files",
        "linked",
        "ready",
        "attention",
        "failed",
        "needs_access",
        "needs_ocr",
        "discovered",
    ] = "all"
    search: str = Field(default="", max_length=200)
    sort: Literal["course", "title", "recent", "due"] = "course"
    focus_id: int | None = Field(default=None, gt=0)
    limit: int = Field(default=12, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
    group_offset: int = Field(default=0, ge=0)


class LibraryDetail(BaseModel):
    id: DetailKey
    title: str
    count: int


class LibraryGroup(BaseModel):
    key: str
    title: str
    count: int
    attention: int
    children: list[LibraryDetail]


class LibraryItem(BaseModel):
    source_key: str
    resource_type: str | None
    file_format: str | None
    purpose_id: int | None
    purpose: str | None
    purpose_origin: str | None
    purpose_locked: bool
    family_only: Family | None
    family: Family
    pending_review: bool

    material_id: int | None
    resource_id: int | None
    item_id: int | None
    title: str
    category: str
    origin: str
    status: str
    source_kind: str | None
    modules: list[str]
    html_url: str | None
    byte_size: int | None
    error: str | None
    locked: bool
    file_count: int
    activity_kind: str | None
    submission_rule: str | None
    grading_type: str | None
    grading_note: str | None
    grade_recorded: bool | None
    instruction_excerpt: str | None
    points_possible: float | None
    related_url: str | None
    related_locked: bool
    due_at: datetime | None
    submission_types: list[str] | None
    submission_state: str | None
    submitted_at: datetime | None
    checked_at: datetime | None
    submission_late: bool | None
    submission_locked: bool | None

    @computed_field
    @property
    def family_label(self) -> str:
        return FAMILIES[self.family]


class LibraryPage(BaseModel):
    week_start: date | None
    page_asset_count: int
    review_count: int
    activities: list[str]
    canvas_types: list[str]
    formats: list[str]
    category_count: int
    total: int
    ready: int
    saved: int
    methods: list[str]
    work_count: int
    work_checked_at: datetime | None
    discovered: int
    attention: int
    matched: int
    module_count: int
    group_count: int
    groups: list[LibraryGroup]
    active: str
    detail: DetailKey
    focused: LibraryItem | None
    items: list[LibraryItem]
    offset: int
    limit: int
