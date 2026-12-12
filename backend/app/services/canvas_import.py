"""Canvas import use cases."""

from hashlib import sha256
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.errors import UseCaseError
from app.integrations.canvas_client import CanvasError
from app.persistence.models import CanvasLink, CanvasResource, Course, SyncRun
from app.services.canvas_sync import collect_metadata, resource_key, sync_metadata
from app.services.materials import DATA_ROOT, prepare_material


def import_course(external_id, canvas, db):
    try:
        matches = [item for item in canvas.courses() if item.get("id") == external_id]
    except CanvasError as exc:
        raise exc
    if not matches:
        raise UseCaseError("not_found", "Canvas course is not accessible to this student")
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
        raise UseCaseError("conflict", "Canvas course is already linked") from exc
    return {"course_id": course.id, "created": True}



def sync_course(course_id, canvas, db):
    external_id = db.scalar(select(CanvasLink.external_course_id).where(CanvasLink.course_id == course_id))
    if external_id is None:
        raise UseCaseError("not_found", "Course has no Canvas link")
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
            except UseCaseError as exc:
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
        except UseCaseError as exc:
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



def read_sync(course_id, run_id, db):
    run = db.scalar(select(SyncRun).where(SyncRun.id == run_id, SyncRun.course_id == course_id))
    if run is None:
        raise UseCaseError("not_found", "Sync run not found in this course")
    return {"run_id": run.id, "status": run.status, "resource_count": run.resource_count, "ready_count": run.ready_count, "attention_count": run.attention_count, "error": run.error, "created_at": run.created_at, "finished_at": run.finished_at}



def retry_sync(course_id, run_id, canvas, db):
    if db.scalar(select(SyncRun.id).where(SyncRun.id == run_id, SyncRun.course_id == course_id)) is None:
        raise UseCaseError("not_found", "Sync run not found in this course")
    db.rollback()
    return sync_course(course_id, canvas, db)
