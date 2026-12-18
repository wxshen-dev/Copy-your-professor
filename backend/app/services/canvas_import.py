"""Canvas import use cases."""

from hashlib import sha256
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.dialects.postgresql import insert

from app.core.errors import UseCaseError
from app.integrations.canvas_client import CanvasError
from app.persistence.models import CanvasLink, CanvasResource, Course, SyncRun
from app.services.canvas_attachments import FileLink, download_original, file_links, is_pdf, local_files, file_metadata, sync_images
from app.services.canvas_images import image_refs
from app.services.canvas_sync_issues import sync_issues
from app.services.canvas_links import collect_linked_content, body_of
from app.services.file_formats import ORIGINALS, document_name
from app.services.canvas_sync import collect_metadata, resource_key, sync_metadata, sync_assessments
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
    term = source.get("term")
    course = Course(name=str(source.get("name") or "Canvas course")[:200],
                    code=str(source.get("course_code") or "")[:40] or None,
                    term=(str(term.get("name") or "").strip()[:80] or None) if isinstance(term, dict) else None)
    try:
        db.add(course)
        db.flush()
        db.add(CanvasLink(course_id=course.id, external_course_id=external_id))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise UseCaseError("conflict", "Canvas course is already linked") from exc
    return {"course_id": course.id, "created": True}



def linked_course(course_id, db):
    external_id = db.scalar(select(CanvasLink.external_course_id).where(CanvasLink.course_id == course_id))
    if external_id is None:
        raise UseCaseError("not_found", "Course has no Canvas link")
    db.rollback()  # Close the read transaction before waiting on Canvas.
    return external_id


def refresh_submissions(course_id, canvas, db):
    """Refresh current-user metadata only. Do not replace saved HTML or last file sync."""
    items = canvas.assignments(linked_course(course_id, db))
    rows = [{"course_id": course_id, "resource_type": "assignments", "external_id": str(item["id"]),
             "title": str(item.get("name") or "Untitled assignment")[:240],
             "html_url": item.get("html_url"), "status": "discovered"}
            for item in items if isinstance(item.get("id"), int)]
    if rows:
        statement = insert(CanvasResource).values(rows)
        db.execute(statement.on_conflict_do_update(
            constraint="uq_canvas_resource_identity",
            set_={"title": statement.excluded.title, "html_url": statement.excluded.html_url},
        ))
    sync_assessments(db, course_id, {"assignments": items}, [])
    db.commit()
    return {"checked": len(rows)}


def sync_course(course_id, canvas, db):
    external_id = linked_course(course_id, db)
    modules, sources, errors = collect_metadata(canvas, external_id)
    collect_linked_content(canvas, external_id, modules, sources, errors)
    inline_ids: set[int] = set()
    existing = {(r.resource_type, r.external_id): r for r in db.execute(
        select(CanvasResource.resource_type, CanvasResource.external_id, CanvasResource.content_hash,
               CanvasResource.material_id, CanvasResource.file_version).where(CanvasResource.course_id == course_id)
    )}
    db.rollback()
    prepared = {}
    status_overrides = {}
    linked: dict[int, FileLink] = {}
    for module in modules:
        for item in module.get("items", []):
            fid = item.get("content_id")
            if (item.get("type") == "File" and isinstance(fid, int)
                    and not (item.get("content_details") or {}).get("locked_for_user")):
                linked[fid] = FileLink(fid, item.get("title") or "File", False, 0)
    for kind in ("pages", "syllabus", "assignments", "announcements", "quizzes", "Discussion"):
        for source in sources.get(kind, []):
            body = body_of(kind, source)
            key = resource_key(kind, source)
            if not key:
                continue
            if source.get("locked_for_user"):
                # Keep the index of an unchanged, previously saved page. Never
                # use a locked source to request a new attachment.
                prior = existing.get(key)
                if prior and isinstance(body, str) and prior.content_hash == sha256(body.encode()).hexdigest():
                    source["_file_ids"] = sorted({link.file_id for link in file_links(body.encode(), external_id, canvas.origin)})
                continue
            # Only course content attachments, never a student's submission attachments.
            ids = set()
            for entry in source.get("attachments") or []:
                fid = entry.get("id")
                if isinstance(fid, int) and not entry.get("locked_for_user"):
                    ids.add(fid)
                    linked.setdefault(fid, FileLink(fid, entry.get("display_name") or "File", False, 0))
            source["_file_ids"] = sorted(ids)
            if not isinstance(body, str) or not body.strip():
                continue
            raw = body.encode("utf-8")
            inline_ids.update(ref.file_id for ref in image_refs(raw, external_id, canvas.origin))
            # Unchanged pages may predate attachment support or a previous download may have failed.
            for link in file_links(raw, external_id, canvas.origin):
                ids.add(link.file_id)
                if link.file_id not in linked or link.pdf_hint:
                    linked[link.file_id] = link
            source["_file_ids"] = sorted(ids)
            prior = existing.get(key)
            if prior and prior.material_id and prior.content_hash == sha256(raw).hexdigest():
                continue
            try:
                prepared[key] = prepare_material(course_id, str(source.get("title") or source.get("name") or "Canvas content")[:240], raw, "canvas_html", f"canvas_{kind}_{key[1]}.html"[:255])
            except UseCaseError as exc:
                errors.append(f"{kind} {key[1]}: {exc.detail}")
    # Use the course file list first. A student can have access to individual
    # instructor links even when Canvas does not expose a course-wide file list.
    files = {f["id"]: f for f in sources.get("files", []) if isinstance(f.get("id"), int)}
    sync_images(canvas, course_id, external_id, inline_ids, files, errors)
    local = local_files(db, course_id, set(linked) | set(files))
    for fid, link in linked.items():
        if fid in files or (fid in local and local[fid].material_id):
            continue
        try:
            files[fid] = file_metadata(canvas, external_id, link)
        except (CanvasError, UseCaseError) as exc:
            errors.append(f"linked file {fid}: {exc}")
            if isinstance(exc, CanvasError) and exc.status_code in (401, 429):
                break
    sources["files"] = list(files.values())
    for fid, source in files.items():
        key = resource_key("files", source)
        if not key:
            continue
        filename = document_name(source)
        pdf = is_pdf(source, hint=fid in linked and linked[fid].pdf_hint)
        suffix = ".pdf" if pdf else Path(filename).suffix.lower()
        if not pdf and suffix == ".pdf":
            errors.append(f"file {fid}: Canvas did not identify the file as a PDF")
            status_overrides[key] = ("failed", "Canvas returned a different file type.")
            continue
        if suffix not in ORIGINALS and suffix not in (".pdf", ".txt"):
            continue  # Media and unsupported formats remain discovered for manual access.
        try:
            prior = existing.get(key)
            present = prior and fid in local and local[fid].material_id
            version = source.get("updated_at")
            if present and version and prior.file_version == version:
                continue
            raw = download_original(canvas, source, linked=fid in linked, pdf=pdf)
            source["_version"] = version
            if present and prior.content_hash == sha256(raw).hexdigest():
                continue
            kind = "pdf" if pdf else "uploaded_text" if suffix == ".txt" else "attachment"
            name = Path(filename).name
            if kind == "attachment":
                name = Path(name).stem[:255-len(suffix)] + suffix
            title = Path(name).stem[:240-len(suffix)] + suffix if kind == "attachment" else Path(name).stem
            prepared[key] = prepare_material(course_id, title[:240], raw, kind, name[:255])
        except CanvasError as exc:
            status_overrides[key] = ("needs_access" if exc.status_code in (401, 403, 404) else "failed", str(exc))
            errors.append(f"file {key[1]}: {exc}")
        except UseCaseError as exc:
            status_overrides[key] = ("needs_access" if exc.kind == "forbidden" else "failed", str(exc.detail))
            errors.append(f"file {key[1]}: {exc.detail}")
    superseded_ids = [existing[key].material_id for key in prepared if key in existing and existing[key].material_id]
    try:
        run = sync_metadata(db, course_id, modules, sources, errors, prepared, status_overrides, superseded_ids)
    except Exception:
        db.rollback()
        for item in prepared.values():
            (DATA_ROOT / item.relative).unlink(missing_ok=True)
        raise
    return {"run_id": run.id, "status": run.status, "resource_count": run.resource_count, "ready_count": run.ready_count, "attention_count": run.attention_count, "errors": errors, "scope": "authorized_sources",
            "sync_failed": sync_issues(run.error).sync_failed}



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
