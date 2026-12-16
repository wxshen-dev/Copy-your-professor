"""Choose a visible source group and a bounded page for one course."""

from datetime import date, datetime, time, timedelta

from sqlalchemy.orm import Session

from app.contracts.categories import FAMILIES
from app.contracts.library import LibraryDetail, LibraryGroup, LibraryPage, LibraryQuery
from app.persistence.library import FOCUSED, GROUPS, PAGE
from app.services.canvas_submissions import ONLINE
from app.services.courses import require_course

_ACTIVITY_LABELS = {
    "auto:discussion": "Discussions",
    "auto:class": "Class sessions",
    "auto:appointment": "Appointments",
    "auto:preparation": "Preparation",
    "auto:activity": "Course activities",
    "auto:reading": "Assigned reading",
    "auto:assignment": "Coursework",
    "auto:assignments": "Canvas assignments",
    "auto:announcements": "Canvas notices",
    "auto:pages": "Course pages",
    "auto:files": "Course files",
    "auto:manual_text": "Notes",
    "auto:lecture_transcript": "Lecture transcripts",
    "auto:quiz": "Quizzes",
    "auto:quizzes": "Canvas quizzes",
    "auto:syllabus": "Course syllabus",
    "auto:externalurl": "External links",
    "auto:externaltool": "Course tools",
}


def _purpose_links(children: list[dict] | None) -> list[LibraryDetail]:
    """Label automatic navigation from the source itself, independently of pending AI suggestions."""
    if not children:
        return []
    named = {c["title"].casefold() for c in children if c["title"]}
    links = []
    for item in children:
        label = item["title"]
        if label is None:
            label = _ACTIVITY_LABELS[item["id"]]
            if label.casefold() in named:
                label += " (automatic)"
        links.append(LibraryDetail(id=item["id"], title=label, count=item["count"]))
    return links


def _week_bounds(today: date) -> tuple[datetime, datetime]:
    # Resolve each local midnight separately, including weeks with a clock change.
    monday = today - timedelta(days=today.weekday())
    return (
        datetime.combine(monday, time.min).astimezone(),
        datetime.combine(monday + timedelta(days=7), time.min).astimezone(),
    )


def browse_library(db: Session, course_id: int, query: LibraryQuery) -> LibraryPage:
    require_course(db, course_id)
    search = query.search.strip()
    escaped = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    start, end = _week_bounds(date.today() + timedelta(weeks=query.week_offset))
    params = {
        "week_start": start,
        "week_end": end,
        "online": sorted(ONLINE),
        "use_legacy": query.view == "type",
        **query.model_dump(),
        "course": course_id,
        "search": search,
        "pattern": f"%{escaped}%",
    }
    rows = db.execute(GROUPS, params).mappings().all()
    counts = rows[0]
    groups = [
        LibraryGroup(
            key=r.key,
            title=FAMILIES[r.key]
            if query.view == "category"
            else (
                "Grade without receipt" if query.view == "work" and r.key == "Grade recorded" else r.title
            ),
            count=r["count"],
            attention=r.group_attention,
            children=_purpose_links(r.children),
        )
        for r in rows
        if r.key is not None
    ]
    # Pin the syllabus above the regular groups without changing the starting work list.
    requested = query.group or ("assignments" if query.view == "category" else "")
    active = next((g for g in groups if g.key == requested and g.count), None)
    if not active:
        active = next((g for g in groups if g.count), None)
    detail = offset = 0
    items = []
    if active and active.count:
        if active.key == query.group:
            child = next((c for c in active.children if c.id == query.detail), None)
            detail = child.id if child else 0
            if detail == query.detail and query.offset < (child or active).count:
                offset = query.offset
        page = {**params, "active": active.key, "detail": detail, "offset": offset}
        items = db.execute(PAGE, page).mappings().all()
    focused = None
    if query.focus_id and not any(row.material_id == query.focus_id for row in items):
        target = LibraryQuery(view="all", focus_id=query.focus_id, include_page_assets=True)
        focused = db.execute(FOCUSED, {**params, **target.model_dump()}).mappings().first()
    return LibraryPage(
        week_start=start.date() if query.view == "week" else None,
        page_asset_count=counts.page_asset_count,
        review_count=counts.review_count,
        activities=counts.activities,
        canvas_types=counts.canvas_types,
        formats=counts.formats,
        category_count=counts.category_count,
        focused=focused,
        total=counts.total,
        ready=counts.ready,
        saved=counts.saved,
        methods=counts.methods,
        work_count=counts.work_count,
        work_checked_at=counts.work_checked_at,
        attention=counts.attention,
        discovered=counts.discovered,
        matched=counts.matched,
        module_count=counts.module_count,
        group_count=counts.group_count,
        groups=groups,
        active=active.key if active else "",
        detail=detail,
        items=items,
        offset=offset,
        limit=query.limit,
    )
