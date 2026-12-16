"""Own course-scoped edits, decisions and undo. Canvas records are never modified."""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.contracts.categories import (
    Catalog,
    CategoryInput,
    ManualChoice,
    ReviewAction,
    ReviewPage,
)
from app.core.errors import UseCaseError
from app.persistence import categories as store
from app.persistence.category_models import Category, Suggestion
from app.persistence.models import Course, CourseModule
from app.services.courses import inference_status, require_course


def lock_course(db: Session, course: int):
    if not db.scalar(select(Course.id).where(Course.id == course).with_for_update()):
        raise UseCaseError("not_found", "Course not found")


def catalog_rows(db: Session, course: int):
    return (
        db.execute(
            select(Category.id, Category.name, Category.definition, Category.origin, Category.family)
            .where(Category.course_id == course)
            .order_by(Category.id)
        )
        .mappings()
        .all()
    )


def catalog(db: Session, course: int) -> Catalog:
    require_course(db, course)
    stats = db.execute(store.STATS, store.params(course)).mappings().one()
    modules = (
        db.execute(
            select(CourseModule.id, CourseModule.title)
            .where(CourseModule.course_id == course)
            .order_by(CourseModule.position, CourseModule.id)
            .limit(500)
        )
        .mappings()
        .all()
    )
    status = inference_status()
    providers = [
        p for p in ("codex_cli", "claude_cli") if status["cloud_llm_enabled"] and status[p + "_found"]
    ]
    return Catalog(categories=catalog_rows(db, course), modules=modules, providers=providers, **stats)


def clean_name(name: str):
    label = " ".join(name.split())
    if not label or label.casefold() == "uncategorized":
        raise UseCaseError("invalid", "Choose a distinct category name.")
    return label


def save_category(db: Session, course: int, data: CategoryInput, category_id: int | None = None):
    lock_course(db, course)
    rows = catalog_rows(db, course)
    name = clean_name(data.name)
    family = data.family
    if any(r.id != category_id and r.name.casefold() == name.casefold() for r in rows):
        raise UseCaseError("conflict", "That category already exists in this course.")
    if category_id is None:
        if len(rows) >= 100:
            raise UseCaseError(
                "conflict", "This course already has 100 categories. Use an existing category."
            )
        cat = Category(
            course_id=course, name=name, definition=data.definition, family=family, origin="user"
        )
        db.add(cat)
        db.flush()
        category_id = cat.id
    else:
        current = next((r for r in rows if r.id == category_id), None)
        if current is None:
            raise UseCaseError("not_found", "Category not found")
        if "family" not in data.model_fields_set:
            family = current.family
        previous_name = current.name
        # A draft may be accepted across multiple review pages. Keep its remaining
        # suggestions attached to the same ID if the user renames it in between.
        if previous_name != name:
            db.execute(
                update(Suggestion)
                .where(
                    Suggestion.course_id == course,
                    Suggestion.state == "pending",
                    Suggestion.category_id.is_(None),
                    func.lower(Suggestion.proposed_name) == previous_name.lower(),
                )
                .values(category_id=category_id)
            )
        db.execute(
            update(Category)
            .where(Category.course_id == course, Category.id == category_id)
            .values(name=name, definition=data.definition, family=family, origin="user")
        )
    db.commit()
    return {
        "id": category_id,
        "name": name,
        "definition": data.definition,
        "family": family,
        "origin": "user",
    }


def previous(source):
    return {
        "source_key": source.source_key,
        "fingerprint": source.fingerprint,
        "title": source.title,
        "previous_id": source.purpose_id,
        "previous_family": source.family_only,
        "previous_origin": source.purpose_origin,
        "previous_lock": source.purpose_locked,
    }


def supersede(db: Session, course: int, keys: list[str]):
    db.execute(
        update(Suggestion)
        .where(
            Suggestion.course_id == course, Suggestion.source_key.in_(keys), Suggestion.state == "pending"
        )
        .values(state="superseded")
    )


def assign(db: Session, course: int, data: ManualChoice):
    lock_course(db, course)
    source = store.targets(db, course, [data.source_key]).get(data.source_key)
    if not source or (
        data.category_id and not any(c.id == data.category_id for c in catalog_rows(db, course))
    ):
        raise UseCaseError("not_found", "Material or category not found in this course.")
    supersede(db, course, [data.source_key])
    store.save_choices(
        db,
        [
            {
                "course_id": course,
                "source_key": data.source_key,
                "category_id": data.category_id,
                "family_only": data.family_only,
                "locked": data.locked,
                "origin": "user",
            }
        ],
    )
    db.add(
        Suggestion(
            course_id=course,
            **previous(source),
            category_id=data.category_id,
            proposed_family=data.family_only,
            provider="user",
            reason="Manual assignment" if data.locked else "Manual assignment, unlocked",
            state="accepted",
            batch=str(uuid4()),
            decided_at=datetime.now(UTC),
        )
    )
    db.commit()


def review(db: Session, course: int, pending: bool, offset: int, limit: int):
    require_course(db, course)
    rows = (
        db.execute(
            store.REVIEW, {**store.params(course), "pending": pending, "offset": offset, "limit": limit}
        )
        .mappings()
        .all()
    )
    return ReviewPage(total=rows[0].total, items=[r for r in rows if r.id is not None])


def decide(db: Session, course: int, data: ReviewAction):
    lock_course(db, course)
    rows = db.scalars(
        select(Suggestion)
        .where(Suggestion.course_id == course, Suggestion.id.in_(data.ids))
        .order_by(Suggestion.id)
    ).all()
    if len(rows) != len(data.ids):
        raise UseCaseError("not_found", "Review items not found.")
    sources = store.targets(db, course, [r.source_key for r in rows])
    undo = data.action == "undo"
    for row in rows:
        source = sources.get(row.source_key)
        if (
            not source
            or source.last_id != row.id
            or (undo and (row.state != "accepted" or source.purpose_id != row.category_id))
            or (
                not undo
                and (
                    row.state != "pending"
                    or source.fingerprint != row.fingerprint
                    or not source.reviewable
                    or source.purpose_id != row.previous_id
                    or source.family_only != row.previous_family
                )
            )
        ):
            raise UseCaseError(
                "conflict", "This selection has changed. Reopen the review to see current items."
            )

    if data.action == "accept":
        names = {c.name.casefold(): c.id for c in catalog_rows(db, course)}
        new = {}
        for row in rows:
            if row.category_id is None and row.proposed_name:
                key = row.proposed_name.casefold()
                if key not in names and key not in new:
                    new[key] = Category(
                        course_id=course,
                        name=row.proposed_name,
                        definition=row.definition,
                        family=row.proposed_family,
                        origin="ai",
                    )
        if len(names) + len(new) > 100:
            raise UseCaseError("conflict", "Use an existing category or select fewer new categories.")
        db.add_all(new.values())
        db.flush()
        names.update({k: c.id for k, c in new.items()})
        for row in rows:
            if row.category_id is None and row.proposed_name:
                row.category_id = names[row.proposed_name.casefold()]

    batch = str(uuid4())
    choices = []
    for row in rows:
        if data.action != "dismiss":
            choices.append(
                {
                    "course_id": course,
                    "source_key": row.source_key,
                    "category_id": row.previous_id if undo else row.category_id,
                    "family_only": row.previous_family
                    if undo
                    else (row.proposed_family if row.category_id is None else None),
                    "origin": (row.previous_origin or "user") if undo else "ai",
                    "locked": row.previous_lock if undo else False,
                }
            )
        row.state = {"accept": "accepted", "dismiss": "dismissed", "undo": "undone"}[data.action]
        row.batch = batch
        row.decided_at = datetime.now(UTC)
    store.save_choices(db, choices)
    db.commit()
    return {"changed": len(rows)}
