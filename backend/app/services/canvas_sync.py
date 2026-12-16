"""Read-only Canvas metadata import, with set-based PostgreSQL upserts."""

from datetime import datetime, timezone

from sqlalchemy import case, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.integrations.canvas_client import CanvasClient, CanvasError
from app.services.canvas_submissions import submission_snapshot
from app.services.materials import PreparedMaterial, add_prepared_batch
from app.persistence.models import AssessmentEvent, CanvasResource, CourseModule, Material, ModuleItem, SyncRun


SOURCE_ENDPOINTS = {
    "files": "files",
    "pages": "pages",
    "assignments": "assignments",
    "announcements": "discussion_topics",
    "quizzes": "quizzes",
}
ITEM_RESOURCE_TYPES = {"File": "files", "Page": "pages", "Assignment": "assignments", "Quiz": "quizzes"}


def _assignment_rubric(item: dict) -> list[dict] | None:
    """Retain only student-visible Canvas rubric criteria and ratings."""
    raw = item.get("rubric")
    if not isinstance(raw, list):
        return None
    criteria = []
    for criterion in raw:
        if not isinstance(criterion, dict):
            continue
        ratings = criterion.get("ratings")
        criteria.append({
            "description": str(criterion.get("description") or ""),
            "long_description": str(criterion.get("long_description") or ""),
            "points": criterion.get("points") if isinstance(criterion.get("points"), (int, float)) else None,
            "ratings": [{"description": str(rating.get("description") or ""),
                         **({"long_description": str(rating["long_description"])} if rating.get("long_description") else {}),
                         "points": rating.get("points") if isinstance(rating.get("points"), (int, float)) else None}
                        for rating in ratings if isinstance(rating, dict)] if isinstance(ratings, list) else [],
        })
    return criteria or None


def collect_metadata(canvas: CanvasClient, external_course_id: int) -> tuple[list[dict], dict[str, list[dict]], list[str]]:
    errors: list[str] = []
    try:
        modules = canvas.preview_modules(external_course_id)
    except CanvasError as exc:
        modules = []
        errors.append(f"modules: {exc}")
    sources: dict[str, list[dict]] = {}
    prefix = f"/api/v1/courses/{external_course_id}"
    for name, path in SOURCE_ENDPOINTS.items():
        try:
            params = {"per_page": 100}
            if name == "assignments":
                sources[name] = canvas.assignments(external_course_id)
                continue
            if name == "pages":
                params["include[]"] = ["body"]
            if name == "announcements":
                params["only_announcements"] = "true"
            sources[name] = list(canvas.pages(f"{prefix}/{path}", **params))
        except CanvasError as exc:
            sources[name] = []
            errors.append(f"{name}: {exc}")
    # Some courses publish pages only through Modules. Use explicit, unlocked
    # Canvas module API links, once per page. Never follow arbitrary HTML URLs.
    seen = {p["url"] for p in sources["pages"] if p.get("body") and p.get("url")}
    for module in modules:
        for item in module.get("items", []):
            slug = item.get("page_url")
            if (item.get("type") != "Page" or not slug or slug in seen
                    or (item.get("content_details") or {}).get("locked_for_user") is not False
                    or "/" in slug or slug in (".", "..") or "?" in slug or "#" in slug
                    or item.get("url") != f"{canvas.origin}{prefix}/pages/{slug}"):
                continue
            seen.add(slug)
            try:
                page = canvas.get(item["url"])
                if isinstance(page, dict) and page.get("url") == slug and not page.get("locked_for_user"):
                    sources["pages"].append(page)
            except CanvasError as exc:
                errors.append(f"module page: {exc}")
                if exc.status_code in (401, 429):
                    return modules, sources, errors
    try:
        detail = canvas.course_detail(external_course_id)
        if detail.get("syllabus_body"):
            sources["syllabus"] = [{"id": "syllabus", "title": "Syllabus", "body": detail["syllabus_body"], "html_url": detail.get("html_url")}]
    except CanvasError as exc:
        errors.append(f"syllabus: {exc}")
    return modules, sources, errors


def resource_key(kind: str, source: dict) -> tuple[str, str] | None:
    external = source.get("url") if kind == "pages" else source.get("id")
    if external is None:
        return None
    return kind, str(external)


def sync_metadata(db: Session, course_id: int, modules: list[dict], sources: dict[str, list[dict]], errors: list[str], prepared: dict[tuple[str, str], PreparedMaterial] | None = None, status_overrides: dict[tuple[str, str], tuple[str, str]] | None = None, superseded_ids: list[int] | None = None) -> SyncRun:
    prepared = prepared or {}
    status_overrides = status_overrides or {}
    if superseded_ids:
        db.execute(update(Material).where(Material.id.in_(superseded_ids), Material.course_id == course_id).values(is_current=False))
    materials = add_prepared_batch(db, course_id, prepared) if prepared else {}
    module_values = [
        {"course_id": course_id, "external_id": module["id"], "title": str(module["name"])[:240], "position": int(module["position"])}
        for module in modules if isinstance(module.get("id"), int)
    ]
    module_ids: dict[int, int] = {}
    if module_values:
        statement = insert(CourseModule).values(module_values)
        rows = db.execute(statement.on_conflict_do_update(constraint="uq_module_course_external", set_={"title": statement.excluded.title, "position": statement.excluded.position}).returning(CourseModule.id, CourseModule.external_id)).all()
        module_ids = {external: local for local, external in rows}

    resource_values: dict[tuple[str, str], dict] = {}
    for kind, items in sources.items():
        for source in items:
            key = resource_key(kind, source)
            if not key:
                continue
            title = source.get("display_name") or source.get("title") or source.get("name") or "Untitled source"
            resource_values[key] = {"course_id": course_id, "resource_type": key[0], "external_id": key[1], "title": str(title)[:240], "file_version": source.get("_version"), "file_ids": source.get("_file_ids"), "html_url": source.get("html_url"), "status": "discovered", "material_id": None, "content_hash": None, "error": None}
    for module in modules:
        for item in module.get("items", []):
            kind = str(item.get("type") or "unknown")
            external = item.get("content_id") or item.get("page_url") or item.get("id")
            if external is None:
                continue
            key = (ITEM_RESOURCE_TYPES.get(kind, kind), str(external))
            locked = bool(item.get("content_details", {}).get("locked_for_user")) or kind in ("ExternalTool", "ExternalUrl")
            resource_values.setdefault(key, {"course_id": course_id, "resource_type": key[0], "external_id": key[1], "file_version": None, "file_ids": None, "title": str(item.get("title") or "Untitled item")[:240], "html_url": item.get("html_url"), "status": "needs_access" if locked else "discovered", "material_id": None, "content_hash": None, "error": None})
            if locked:
                resource_values[key]["status"] = "needs_access"

    for key, material in materials.items():
        if key in resource_values:
            resource_values[key].update({"material_id": material.id, "content_hash": prepared[key].content_hash, "status": material.status})
    for key, (status, error) in status_overrides.items():
        if key in resource_values and key not in materials:
            resource_values[key].update({"status": status, "error": error})

    resource_ids: dict[tuple[str, str], int] = {}
    if resource_values:
        statement = insert(CanvasResource).values(list(resource_values.values()))
        rows = db.execute(statement.on_conflict_do_update(constraint="uq_canvas_resource_identity", set_={"file_version": func.coalesce(statement.excluded.file_version, CanvasResource.file_version), "file_ids": statement.excluded.file_ids, "title": statement.excluded.title, "html_url": statement.excluded.html_url, "material_id": case((statement.excluded.material_id.is_not(None), statement.excluded.material_id), else_=CanvasResource.material_id), "content_hash": case((statement.excluded.content_hash.is_not(None), statement.excluded.content_hash), else_=CanvasResource.content_hash), "status": case((statement.excluded.material_id.is_not(None), statement.excluded.status), (CanvasResource.material_id.is_not(None), CanvasResource.status), else_=statement.excluded.status), "error": statement.excluded.error}).returning(CanvasResource.id, CanvasResource.resource_type, CanvasResource.external_id)).all()
        resource_ids = {(kind, external): local for local, kind, external in rows}

    item_values = []
    for module in modules:
        local_module = module_ids.get(module.get("id"))
        if local_module is None:
            continue
        for item in module.get("items", []):
            if not isinstance(item.get("id"), int):
                continue
            kind = str(item.get("type") or "unknown")
            external = item.get("content_id") or item.get("page_url") or item.get("id")
            key = (ITEM_RESOURCE_TYPES.get(kind, kind), str(external))
            item_values.append({"module_id": local_module, "external_id": item["id"], "canvas_resource_id": resource_ids.get(key), "position": int(item.get("position") or 0), "title": str(item.get("title") or "Untitled item")[:240], "item_type": kind[:32], "html_url": item.get("html_url"), "locked": bool(item.get("content_details", {}).get("locked_for_user"))})
    if item_values:
        statement = insert(ModuleItem).values(item_values)
        db.execute(statement.on_conflict_do_update(constraint="uq_module_item_identity", set_={"canvas_resource_id": statement.excluded.canvas_resource_id, "position": statement.excluded.position, "title": statement.excluded.title, "html_url": statement.excluded.html_url, "locked": statement.excluded.locked}))

    sync_assessments(db, course_id, sources, errors)
    counts = dict(db.execute(select(CanvasResource.status, func.count(CanvasResource.id)).where(CanvasResource.course_id == course_id).group_by(CanvasResource.status)).all())
    attention = sum(counts.get(status, 0) for status in ("needs_access", "needs_ocr", "failed"))
    # Reused linked files are in the same course inventory as ready_count.
    run = SyncRun(course_id=course_id, status="partial" if errors or attention else "metadata_only" if counts.get("discovered", 0) else "completed", resource_count=sum(counts.values()), ready_count=counts.get("ready", 0), attention_count=attention, error="; ".join(errors) or None, finished_at=datetime.now(timezone.utc))
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def sync_assessments(db: Session, course_id: int, sources: dict[str, list[dict]], errors: list[str]) -> None:
    checked = datetime.now(timezone.utc)
    assessments = [
        {"course_id": course_id, "external_id": item["id"], "origin": "canvas_assignment", "kind": "assignment", "title": str(item.get("name") or "Untitled assignment")[:240], "due_at": datetime.fromisoformat(item["due_at"].replace("Z", "+00:00")) if item.get("due_at") else None, "html_url": item.get("html_url"), "points_possible": item.get("points_possible"), "canvas_rubric": _assignment_rubric(item), **submission_snapshot(item, checked)}
        for item in sources.get("assignments", []) if isinstance(item.get("id"), int)
    ]
    assessments += [
        {"course_id": course_id, "external_id": item["id"], "origin": "canvas_quiz", "kind": "exam",
         "title": str(item.get("title") or "Untitled Canvas quiz")[:240],
         "due_at": datetime.fromisoformat(item["due_at"].replace("Z", "+00:00")) if item.get("due_at") else None,
         "html_url": item.get("html_url"), "points_possible": item.get("points_possible"),
         "rules_source": "Canvas quiz metadata; format, aids and scope still need verification"}
        for item in sources.get("quizzes", []) if isinstance(item.get("id"), int)
    ]
    if assessments:
        for origin in ("canvas_assignment", "canvas_quiz"):
            values = [row for row in assessments if row["origin"] == origin]
            if not values:
                continue
            statement = insert(AssessmentEvent).values(values)
            updates = {"title": statement.excluded.title, "due_at": statement.excluded.due_at,
                       "html_url": statement.excluded.html_url, "points_possible": statement.excluded.points_possible}
            if origin == "canvas_assignment":
                for name in ("canvas_rubric", "submission_types", "submission_state", "submitted_at",
                             "checked_at", "submission_late", "submission_locked", "activity_kind",
                             "submission_rule", "grading_type", "grade_recorded", "grading_note",
                             "instruction_excerpt", "related_canvas_id"):
                    updates[name] = statement.excluded[name]
            db.execute(statement.on_conflict_do_update(constraint="uq_assessment_course_origin_external", set_=updates))

    # Retain old writing workspaces, but retire absent assignments from the monitor.
    if not any(error.startswith("assignments:") for error in errors):
        db.execute(update(AssessmentEvent).where(
            AssessmentEvent.course_id == course_id, AssessmentEvent.origin == "canvas_assignment",
            AssessmentEvent.checked_at < checked,
        ).values(checked_at=None))
