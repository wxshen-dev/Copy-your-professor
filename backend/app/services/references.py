"""Prepare and revalidate references. Only an explicit POST can run Codex."""

import re
from itertools import pairwise
from pathlib import Path
from urllib.parse import urlsplit

from sqlalchemy import and_, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.contracts.references import Reference, ReferenceResults, ReferenceStatus
from app.core.config import settings
from app.core.errors import UseCaseError
from app.integrations import reference_inference
from app.integrations.llm import ProviderError
from app.persistence.models import CanvasResource, Material, ModuleItem, ReferencePack
from app.persistence.reference_queries import ASSIGNMENT, CANDIDATES, HEADINGS, PAGES


def _task(db, course, mid, *, allow_offline=False):
    row = db.execute(ASSIGNMENT, {"course": course, "mid": mid}).one_or_none()
    if not row or not row.body:
        raise UseCaseError("not_found", "No current assignment instructions in this course.")
    if (
        row.submission_locked
        or row.purpose_family == "exams"
        or row.activity_kind not in (None, "assignment")
        or (not allow_offline and row.ai_policy == "prohibited")
    ):
        raise UseCaseError("forbidden", "Reference discovery is unavailable for this task.")
    return row


def _clean(value):
    text = re.sub(r"https?://\S+|[\w.+-]+@[\w.-]+", "", value)
    return " ".join(text.split())


def _external_links(body):
    links = []
    for value in re.findall(r'https://[^\s<>"\\]+', body):
        value = value.rstrip(".,;")
        try:
            url = urlsplit(value)
        except ValueError:
            continue
        if (
            url.hostname
            and not url.username
            and not url.query
            and not url.fragment
            and not url.hostname.endswith(("instructure.com", "zoom.us"))
            and value not in links
        ):
            links.append(value)
    return links[:12]


def search_params(course, task):
    words = dict.fromkeys(re.findall(r"[^\W\d_]{4,}", _clean(task.title + " " + task.body).lower()))
    return {
        "course": course,
        "links": [str(x) for x in task.file_ids or []],
        "terms": " ".join(list(words)[:100]),
    }


def _model_input(rows):
    return [
        {
            "material_id": r.id,
            "title": _clean(r.title),
            "kind": r.resource_type,
            "attached": r.attached,
            "passages": [{"id": p["id"], "excerpt": _clean(p["excerpt"])} for p in r.passages or []],
        }
        for r in rows
    ]


def _current(db, course, ids):
    rows = db.scalars(
        select(Material)
        .outerjoin(CanvasResource, CanvasResource.material_id == Material.id)
        .where(
            Material.course_id == course,
            Material.id.in_(ids),
            Material.is_current,
            or_(
                Material.source_kind == "lecture_transcript",
                and_(
                    CanvasResource.course_id == course,
                    CanvasResource.status.in_(["ready", "saved", "needs_ocr"]),
                    ~select(ModuleItem.id)
                    .where(ModuleItem.canvas_resource_id == CanvasResource.id, ModuleItem.locked)
                    .exists(),
                ),
            ),
        )
    ).all()
    return {m.id: m for m in rows}


def _headings(db, course, task, candidates, matches):
    # Reuse phrases shared by a selected title and the instructions, plus proper
    # names repeated in both title and body. No course-specific keywords.
    body = task.body.lower()
    phrases = {w.lower() for w in re.findall(r"\b[A-Z]\w{5,}\b", task.title) if body.count(w.lower()) > 1}
    for mid in matches:
        words = re.findall(r"[^\W\d_]+", candidates[mid].title.lower())
        for a, b in pairwise(words):
            pair = a + " " + b.removesuffix("s")
            if min(len(a), len(b)) >= 4 and pair in body:
                phrases.add(pair)
    if not phrases:
        return {}
    pattern = r"\m(" + "|".join(sorted(phrases)[:24]) + r")s?\M"
    return {
        r.id: r for r in db.execute(HEADINGS, {"course": course, "ids": list(candidates), "pattern": pattern})
    }


def discover(db: Session, course: int, mid: int) -> ReferenceResults:
    task = _task(db, course, mid)
    if not settings.reference_search_enabled:
        raise UseCaseError("forbidden", "Codex reference search is off. Saved references remain available.")
    rows = db.execute(CANDIDATES, search_params(course, task)).all()
    db.rollback()
    body = _clean(task.body)
    if not rows:
        raise UseCaseError("not_found", "No synced course references yet. Check the assignment in Canvas.")
    try:
        selection = reference_inference.find_sources(
            {"title": _clean(task.title), "instructions": body},
            _model_input(rows[:150]),
        )
    except ProviderError as error:
        raise UseCaseError("unavailable", str(error)) from error

    return assemble(db, course, mid, task, rows, selection)


def assemble(db, course, mid, task, rows, selection):
    candidates = {r.id: r for r in rows[:150]}
    attached = [r.id for r in candidates.values() if r.attached]
    body = _clean(task.body)
    matches = {x.material_id: x for x in selection.matches}
    if len(matches) != len(selection.matches) or not matches.keys() <= candidates.keys():
        raise UseCaseError("invalid", "Codex returned unknown or duplicate references.")
    headings = _headings(db, course, task, candidates, matches)
    extras = [i for i in headings if i not in matches and i not in attached][:3]
    ids = list(dict.fromkeys(attached + list(matches) + extras))
    chosen = [x.passage_id for x in matches.values() if x.passage_id is not None]
    if any(
        x.passage_id is not None
        and x.passage_id not in [p["id"] for p in candidates[x.material_id].passages or []]
        for x in matches.values()
    ):
        raise UseCaseError("invalid", "Codex returned an unverified passage.")
    current = _task(db, course, mid)
    materials = _current(db, course, ids)
    if current != task or any(
        i not in materials or materials[i].content_sha256 != (candidates.get(i) or headings[i]).content_sha256
        for i in ids
    ):
        raise UseCaseError(
            "conflict", "Course materials changed during discovery. Check the assignment again."
        )
    pages = db.execute(PAGES, {"ids": chosen, "course": course}).all() if chosen else []
    verified = {(p.material_id, p.id): p for p in pages}
    items = _items(ids, materials, headings, extras, matches, verified, attached)
    result = ReferenceResults(
        items=items,
        links=_external_links(task.body),
        limited=len(rows) > 150,
        unmatched_titles=[s for s in selection.unmatched_titles if 4 <= len(s) <= 220 and s in body],
    )
    data = {
        "pack": result.model_dump(),
        "hashes": {str(i.material_id): materials[i.material_id].content_sha256 for i in items},
        "task": task.content_sha256,
    }
    stmt = insert(ReferencePack).values(material_id=mid, result=data)
    db.execute(
        stmt.on_conflict_do_update(index_elements=["material_id"], set_={"result": stmt.excluded.result})
    )
    db.commit()
    return result


def _items(ids, materials, headings, extras, matches, verified, attached):
    items = []
    seen = set()
    for i in ids:
        material = materials[i]
        if material.content_sha256 in seen:
            continue
        seen.add(material.content_sha256)
        match = matches.get(i)
        pid = match.passage_id if match else None
        locator = verified.get((i, pid))
        if pid and not locator:
            raise UseCaseError("conflict", "The matched passage is no longer available.")
        kind = material.source_kind
        hit = headings.get(i)
        page = locator.locator_index if locator and locator.locator_kind == "pdf_page" else None
        reason = match.reason if match else "Linked in the assignment instructions."
        if i in extras:
            reason = f"Contains “{hit.phrase}” from the assignment."
            pid = hit.pid
            page = hit.pages[0] if kind == "pdf" else None
        if kind == "attachment":
            kind = Path(material.original_name or "").suffix.lower().lstrip(".") or "file"
        items.append(
            Reference(
                material_id=i,
                title=material.title,
                attached=i in attached,
                kind=kind,
                passage_id=pid,
                page=page,
                local_match=i in extras,
                related_pages=[n for n in hit.pages if n != page] if hit and kind == "pdf" else [],
                reason=reason,
            )
        )
    return items


def status(db, course, mid):
    task = _task(db, course, mid, allow_offline=True)
    restricted = task.ai_policy == "prohibited"
    pack, _ = stored(db, course, mid, task)
    note = re.search(
        r"[^.?!\n]{0,80}\b(?:no AI tools|do not use AI|AI tools may only)\b[^.?!\n]{0,130}[.?!]?",
        task.body,
        re.IGNORECASE,
    )
    return ReferenceStatus(
        pack=pack,
        enabled=settings.reference_search_enabled and not restricted,
        restricted=restricted,
        policy_excerpt=note[0].strip() if note else None,
    )


def stored(db, course, mid, task):
    if task.ai_policy == "prohibited":
        return None, {}
    saved = db.scalar(
        select(ReferencePack.result)
        .join(Material, Material.id == ReferencePack.material_id)
        .where(Material.course_id == course, Material.id == mid, Material.is_current)
    )
    if not saved:
        return None, {}
    if saved["task"] != task.content_sha256:
        return None, {}
    result = ReferenceResults.model_validate(saved["pack"])
    materials = _current(db, course, [r.material_id for r in result.items])
    valid = [
        r
        for r in result.items
        if r.material_id in materials
        and materials[r.material_id].content_sha256 == saved["hashes"][str(r.material_id)]
    ]
    result.outdated = len(valid) != len(result.items)
    result.items = valid
    return result, materials
