"""Read-only Canvas connection and preview endpoints."""

from collections.abc import Generator

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.canvas_client import CanvasClient, CanvasError
from app.canvas_sync import collect_metadata, resource_key, sync_metadata
from app.config import settings
from app.db import get_db
from app.learning import DATA_ROOT, prepare_material
from app.models import CanvasLink, CanvasResource, Course, CourseModule, ModuleItem, SyncRun
from hashlib import sha256
from pathlib import Path


router = APIRouter(prefix="/canvas", tags=["canvas"])


@router.get("/status")
def status() -> dict[str, object]:
    return {"configured": bool(settings.canvas_base_url and settings.canvas_token), "base_url": settings.canvas_base_url, "real_connection_verified": False}


def get_canvas() -> Generator[CanvasClient, None, None]:
    if not settings.canvas_base_url or not settings.canvas_token:
        raise HTTPException(503, "Canvas is not configured on this local device")
    try:
        with CanvasClient(settings.canvas_base_url, settings.canvas_token) as canvas:
            yield canvas
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


def canvas_error(exc: CanvasError) -> HTTPException:
    if exc.status_code in (401, 403, 404, 429):
        return HTTPException(exc.status_code, str(exc))
    return HTTPException(502, str(exc))


@router.post("/test")
def test_connection(canvas: CanvasClient = Depends(get_canvas)) -> dict[str, object]:
    try:
        courses = canvas.courses()
    except CanvasError as exc:
        raise canvas_error(exc) from exc
    return {"connected": True, "accessible_course_count": len(courses), "scope": "student_read_only", "items": [{"id": item.get("id"), "name": item.get("name"), "course_code": item.get("course_code")} for item in courses if isinstance(item.get("id"), int)]}


@router.get("/courses")
def courses(canvas: CanvasClient = Depends(get_canvas)) -> dict[str, object]:
    try:
        items = canvas.courses()
    except CanvasError as exc:
        raise canvas_error(exc) from exc
    return {"items": [{"id": item.get("id"), "name": item.get("name"), "course_code": item.get("course_code")} for item in items if isinstance(item.get("id"), int)]}


@router.get("/courses/{external_id}/preview")
def preview(external_id: int, canvas: CanvasClient = Depends(get_canvas)) -> dict[str, object]:
    try:
        modules = canvas.preview_modules(external_id)
    except CanvasError as exc:
        raise canvas_error(exc) from exc
    return {"external_course_id": external_id, "modules": modules}


@router.post("/courses/{external_id}/import")
def import_course(external_id: int, canvas: CanvasClient = Depends(get_canvas), db: Session = Depends(get_db)) -> dict[str, object]:
    try:
        matches = [item for item in canvas.courses() if item.get("id") == external_id]
    except CanvasError as exc:
        raise canvas_error(exc) from exc
    if not matches:
        raise HTTPException(404, "Canvas course is not accessible to this student")
    existing = db.scalar(select(CanvasLink).where(CanvasLink.external_course_id == external_id))
    if existing:
        return {"course_id": existing.course_id, "created": False}
    source = matches[0]
    course = Course(name=str(source.get("name") or "Canvas course")[:200], code=str(source.get("course_code") or "")[:40] or None)
    try:
        db.add(course)
        db.flush()
        db.add(CanvasLink(course_id=course.id, external_course_id=external_id))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Canvas course is already linked") from exc
    return {"course_id": course.id, "created": True}


@router.post("/courses/{course_id}/sync")
def sync_course(course_id: int, canvas: CanvasClient = Depends(get_canvas), db: Session = Depends(get_db)) -> dict[str, object]:
    external_id = db.scalar(select(CanvasLink.external_course_id).where(CanvasLink.course_id == course_id))
    if external_id is None:
        raise HTTPException(404, "Course has no Canvas link")
    db.rollback()  # Close the read transaction before waiting on Canvas.
    modules, sources, errors = collect_metadata(canvas, external_id)
    existing = {(kind, external): (digest, material_id) for kind, external, digest, material_id in db.execute(select(CanvasResource.resource_type, CanvasResource.external_id, CanvasResource.content_hash, CanvasResource.material_id).where(CanvasResource.course_id == course_id)).all()}
    db.rollback()
    prepared = {}
    status_overrides = {}
    for kind in ("pages", "syllabus", "assignments", "announcements", "quizzes"):
        for source in sources.get(kind, []):
            body = source.get("body") if kind in ("pages", "syllabus") else source.get("message") if kind == "announcements" else source.get("description")
            key = resource_key(kind, source)
            if not key or not isinstance(body, str) or not body.strip():
                continue
            raw = body.encode("utf-8")
            previous_hash, previous_material_id = existing.get(key, (None, None))
            if previous_hash == sha256(raw).hexdigest() and previous_material_id:
                continue
            try:
                prepared[key] = prepare_material(course_id, str(source.get("title") or source.get("name") or "Canvas content")[:240], raw, "canvas_html", f"canvas_{kind}_{key[1]}.html"[:255])
            except HTTPException as exc:
                errors.append(f"{kind} {key[1]}: {exc.detail}")
    for source in sources.get("files", []):
        key = resource_key("files", source)
        if not key:
            continue
        filename = str(source.get("display_name") or source.get("filename") or "")
        suffix = Path(filename).suffix.lower()
        if suffix not in (".pdf", ".txt"):
            continue  # Media and unsupported formats remain discovered for manual access.
        try:
            raw = canvas.download_file(source)
            previous_hash, previous_material_id = existing.get(key, (None, None))
            if previous_hash == sha256(raw).hexdigest() and previous_material_id:
                continue
            prepared[key] = prepare_material(course_id, Path(filename).stem[:240], raw, "pdf" if suffix == ".pdf" else "uploaded_text", filename[:255])
        except CanvasError as exc:
            status_overrides[key] = ("needs_access" if exc.status_code in (401, 403, 404) else "failed", str(exc))
            errors.append(f"file {key[1]}: {exc}")
        except HTTPException as exc:
            status_overrides[key] = ("failed", str(exc.detail))
            errors.append(f"file {key[1]}: {exc.detail}")
    superseded_ids = [existing[key][1] for key in prepared if existing.get(key, (None, None))[1]]
    try:
        run = sync_metadata(db, course_id, modules, sources, errors, prepared, status_overrides, superseded_ids)
    except Exception:
        db.rollback()
        for item in prepared.values():
            (DATA_ROOT / item.relative).unlink(missing_ok=True)
        raise
    return {"run_id": run.id, "status": run.status, "resource_count": run.resource_count, "ready_count": run.ready_count, "attention_count": run.attention_count, "errors": errors, "scope": "authorized_sources"}


@router.get("/courses/{course_id}/sync/{run_id}")
def read_sync(course_id: int, run_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    run = db.scalar(select(SyncRun).where(SyncRun.id == run_id, SyncRun.course_id == course_id))
    if run is None:
        raise HTTPException(404, "Sync run not found in this course")
    return {"run_id": run.id, "status": run.status, "resource_count": run.resource_count, "ready_count": run.ready_count, "attention_count": run.attention_count, "error": run.error, "created_at": run.created_at, "finished_at": run.finished_at}


@router.post("/courses/{course_id}/sync/{run_id}/retry")
def retry_sync(course_id: int, run_id: int, canvas: CanvasClient = Depends(get_canvas), db: Session = Depends(get_db)) -> dict[str, object]:
    if db.scalar(select(SyncRun.id).where(SyncRun.id == run_id, SyncRun.course_id == course_id)) is None:
        raise HTTPException(404, "Sync run not found in this course")
    db.rollback()
    return sync_course(course_id, canvas, db)


@router.get("/courses/{course_id}/resources")
def list_resources(course_id: int, limit: int = 50, offset: int = 0, db: Session = Depends(get_db)) -> dict[str, object]:
    if limit < 1 or limit > 100 or offset < 0:
        raise HTTPException(422, "limit must be 1–100 and offset must be nonnegative")
    if db.get(Course, course_id) is None:
        raise HTTPException(404, "Course not found")
    total = db.scalar(select(func.count(CanvasResource.id)).where(CanvasResource.course_id == course_id)) or 0
    rows = db.execute(
        select(CanvasResource.id, CanvasResource.resource_type, CanvasResource.title,
               CanvasResource.status, CanvasResource.html_url, CanvasResource.error, CanvasResource.material_id)
        .where(CanvasResource.course_id == course_id)
        .order_by(CanvasResource.id.desc())
        .limit(limit).offset(offset)
    ).all()
    modules_by_resource: dict[int, set[str]] = {row.id: set() for row in rows}
    if rows:
        for resource_id, title in db.execute(
            select(ModuleItem.canvas_resource_id, CourseModule.title)
            .join(CourseModule, CourseModule.id == ModuleItem.module_id)
            .where(ModuleItem.canvas_resource_id.in_(modules_by_resource))
        ):
            modules_by_resource[resource_id].add(title)
    return {"items": [{"id": row.id, "resource_type": row.resource_type, "title": row.title,
                       "status": row.status, "html_url": row.html_url, "error": row.error,
                       "material_id": row.material_id, "modules": sorted(modules_by_resource[row.id])}
                      for row in rows], "total": total, "limit": limit, "offset": offset}


@router.get("/courses/{course_id}/summary")
def course_canvas_summary(course_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    if db.get(Course, course_id) is None:
        raise HTTPException(404, "Course not found")
    external_id = db.scalar(select(CanvasLink.external_course_id).where(CanvasLink.course_id == course_id))
    recent = db.scalar(select(SyncRun).where(SyncRun.course_id == course_id).order_by(SyncRun.created_at.desc(), SyncRun.id.desc()).limit(1))
    return {"linked": external_id is not None, "external_course_id": external_id, "last_sync": {"status": recent.status, "created_at": recent.created_at, "resource_count": recent.resource_count, "attention_count": recent.attention_count} if recent else None}


@router.get("/courses/{course_id}/modules")
def list_modules(course_id: int, limit: int = 50, offset: int = 0, db: Session = Depends(get_db)) -> dict[str, object]:
    if limit < 1 or limit > 100 or offset < 0:
        raise HTTPException(422, "limit must be 1–100 and offset must be nonnegative")
    if db.get(Course, course_id) is None:
        raise HTTPException(404, "Course not found")
    total = db.scalar(select(func.count(CourseModule.id)).where(CourseModule.course_id == course_id)) or 0
    rows = db.execute(select(CourseModule.id, CourseModule.title, CourseModule.position).where(CourseModule.course_id == course_id).order_by(CourseModule.position, CourseModule.id).limit(limit).offset(offset)).all()
    return {"items": [{"id": id, "title": title, "position": position} for id, title, position in rows], "total": total, "limit": limit, "offset": offset}


@router.get("/courses/{course_id}/modules/{module_id}/items")
def list_module_items(course_id: int, module_id: int, limit: int = 100, offset: int = 0, db: Session = Depends(get_db)) -> dict[str, object]:
    if limit < 1 or limit > 100 or offset < 0:
        raise HTTPException(422, "limit must be 1–100 and offset must be nonnegative")
    if db.scalar(select(CourseModule.id).where(CourseModule.id == module_id, CourseModule.course_id == course_id)) is None:
        raise HTTPException(404, "Module not found in this course")
    total = db.scalar(select(func.count(ModuleItem.id)).where(ModuleItem.module_id == module_id)) or 0
    rows = db.execute(
        select(ModuleItem.id, ModuleItem.title, ModuleItem.item_type, ModuleItem.position, ModuleItem.html_url, ModuleItem.locked, CanvasResource.status, CanvasResource.material_id)
        .outerjoin(CanvasResource, CanvasResource.id == ModuleItem.canvas_resource_id)
        .where(ModuleItem.module_id == module_id)
        .order_by(ModuleItem.position, ModuleItem.id).limit(limit).offset(offset)
    ).all()
    return {"items": [{"id": id, "title": title, "item_type": kind, "position": position, "html_url": url, "locked": locked, "status": status or "discovered", "material_id": material_id} for id, title, kind, position, url, locked, status, material_id in rows], "total": total, "limit": limit, "offset": offset}
