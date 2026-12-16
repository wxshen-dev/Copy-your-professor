"""Snapshot, release the DB, classify in batches, then validate again before recording suggestions."""

from itertools import batched

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.contracts.categories import FAMILIES, RunRequest, RunResult
from app.core.config import settings
from app.core.errors import UseCaseError
from app.integrations import category_inference
from app.integrations.llm import ProviderError
from app.persistence import categories as store
from app.persistence.category_models import Suggestion
from app.persistence.models import Course
from app.services.categories import (
    catalog_rows,
    clean_name,
    lock_course,
    previous,
    supersede,
)
from app.services.courses import require_course


def _context(db: Session, course: int, sources, categories):
    info = db.execute(store.CONTEXT, store.params(course)).mappings().one()
    ids = {s.material_id for s in sources if s.material_id}
    if info.syllabus:
        ids.add(info.syllabus)
    excerpts = {}
    if ids:
        excerpts = {
            r.material_id: r.excerpt
            for r in db.execute(
                store.EXCERPTS, {"course": course, "ids": list(ids), "syllabus": info.syllabus or 0}
            )
        }
    examples = db.execute(store.EXAMPLES, store.params(course)).mappings()
    samples = {r.purpose_id: r.titles for r in examples}
    context = {
        "course": db.scalar(select(Course.name).where(Course.id == course)),
        "modules": info.modules,
        "families": FAMILIES,
        "syllabus": excerpts.get(info.syllabus),
        "categories": [
            {
                "id": c.id,
                "name": c.name,
                "definition": c.definition,
                "family": c.family,
                "examples": samples.get(c.id, []),
            }
            for c in categories
        ],
        "drafts": [],
    }
    if info.outline:
        context["outline"] = info.outline
    return context, excerpts


def _propose(request, context, excerpts, sources):
    names = {c["name"].casefold(): c["id"] for c in context["categories"]}
    ids = set(names.values())
    drafts = {}
    results = []
    for batch in batched(sources, 32):
        by_key = {r.source_key: r for r in batch}
        items = [
            {
                "source_key": r.source_key,
                "title": r.title,
                "modules": r.modules,
                "canvas_type": r.resource_type,
                "format": r.file_format,
                "current_id": r.purpose_id,
                "browse_family": r.family,
                "excerpt": excerpts.get(r.material_id),
            }
            for r in batch
        ]
        context["drafts"] = list(drafts.values())
        try:
            options = category_inference.suggest(request, context, items)
        except ProviderError as exc:
            raise UseCaseError("unavailable", str(exc)) from exc
        if len(options) != len(items) or {o.source_key for o in options} != set(by_key):
            raise UseCaseError("invalid", "Missing or duplicate model results. No changes were saved.")
        for option in options:
            source = by_key[option.source_key]
            target = option.category_id
            if target is not None and target not in ids:
                raise UseCaseError("invalid", "The model referenced a category outside this course.")
            draft = None
            if option.new_category:
                name = clean_name(option.new_category.name)
                key = name.casefold()
                target = names.get(key)
                if target is None:
                    draft = drafts.setdefault(key, {**option.new_category.model_dump(), "name": name})
                    if draft["family"] != option.new_category.family:
                        raise UseCaseError(
                            "invalid", "Conflicting groups for a new category. Nothing saved."
                        )
            if len(drafts) > 32:
                raise UseCaseError("invalid", "Too many proposed categories. No changes were saved.")
            broad_move = option.family_only is not None and option.family_only != source.family
            changed = (
                broad_move or draft is not None or (target is not None and target != source.purpose_id)
            )
            family = draft["family"] if draft else option.family_only
            results.append(
                dict(
                    **previous(source),
                    category_id=target if changed else source.purpose_id,
                    proposed_name=draft["name"] if draft else None,
                    proposed_family=family if changed else source.family_only,
                    definition=draft["definition"] if draft else None,
                    provider=request.provider,
                    model=request.model or "CLI default (unreported)",
                    prompt_version=category_inference.PROMPT_VERSION,
                    state="pending" if changed else "unchanged",
                    reason=option.reason,
                )
            )
    return results


def analyze(db: Session, course: int, request: RunRequest):
    require_course(db, course)
    if not settings.cloud_llm_enabled:
        raise UseCaseError(
            "forbidden", "Cloud inference is disabled. Manual organization remains available."
        )
    sources = (
        db.execute(store.SNAPSHOT, {**store.params(course), "full": request.mode == "all"}).mappings().all()
    )
    if not sources:
        return RunResult(checked=0, proposed=0)
    if len(sources) > 500:
        raise UseCaseError("too_large", "More than 500 eligible sources. No data was sent.")
    categories = catalog_rows(db, course)
    context, excerpts = _context(db, course, sources, categories)
    db.rollback()
    proposals = _propose(request, context, excerpts, sources)

    lock_course(db, course)
    keys = [s.source_key for s in sources]
    fresh = store.targets(db, course, keys)
    if categories != catalog_rows(db, course) or any(
        s.source_key not in fresh
        or not fresh[s.source_key].eligible
        or (s.fingerprint, s.last_id, s.purpose_id)
        != (fresh[s.source_key].fingerprint, fresh[s.source_key].last_id, fresh[s.source_key].purpose_id)
        for s in sources
    ):
        raise UseCaseError(
            "conflict", "Materials or categories changed during analysis. Run again to refresh."
        )
    supersede(db, course, keys)
    db.execute(Suggestion.__table__.insert(), [dict(course_id=course, **p) for p in proposals])
    db.commit()
    return RunResult(checked=len(proposals), proposed=sum(p["state"] == "pending" for p in proposals))
