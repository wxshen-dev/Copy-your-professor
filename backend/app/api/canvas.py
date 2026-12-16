"""Read-only Canvas HTTP routes and provider error translation."""

from collections.abc import Generator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.integrations.canvas_client import CanvasClient, CanvasError
from app.core.config import settings
from app.persistence.database import get_db
from app.services import canvas_images, canvas_access, canvas_attachments, canvas_import, canvas_catalog
from app.contracts.schemas import CanvasFile


router = APIRouter(prefix="/canvas", tags=["canvas"])


@router.get("/courses/{course_id}/images/{file_id}")
def inline_image(course_id: int, file_id: int) -> FileResponse:
    path, mime = canvas_images.local_image(course_id, file_id)
    return FileResponse(path, media_type=mime, headers={"X-Content-Type-Options": "nosniff"})


@router.get("/status")
def status() -> dict[str, object]:
    try:
        return canvas_access.status()
    except CanvasError as exc:
        raise canvas_error(exc) from exc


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
        return canvas_access.test_connection(canvas)
    except CanvasError as exc:
        raise canvas_error(exc) from exc


@router.get("/courses")
def courses(canvas: CanvasClient = Depends(get_canvas)) -> dict[str, object]:
    try:
        return canvas_access.courses(canvas)
    except CanvasError as exc:
        raise canvas_error(exc) from exc


@router.get("/courses/{external_id}/preview")
def preview(external_id: int, canvas: CanvasClient = Depends(get_canvas)) -> dict[str, object]:
    try:
        return canvas_access.preview(external_id, canvas)
    except CanvasError as exc:
        raise canvas_error(exc) from exc


@router.post("/courses/{external_id}/import")
def import_course(external_id: int, canvas: CanvasClient = Depends(get_canvas), db: Session = Depends(get_db)) -> dict[str, object]:
    try:
        return canvas_import.import_course(external_id, canvas, db)
    except CanvasError as exc:
        raise canvas_error(exc) from exc


@router.post("/courses/{course_id}/materials/{material_id}/pdfs/{file_id}")
def save_pdf(course_id: int, material_id: int, file_id: int,
             canvas: CanvasClient = Depends(get_canvas), db: Session = Depends(get_db)) -> CanvasFile:
    try:
        return canvas_attachments.save_pdf(db, canvas, course_id, material_id, file_id)
    except CanvasError as exc:
        raise canvas_error(exc) from exc


@router.post("/courses/{course_id}/submissions/refresh")
def refresh_submissions(course_id: int, canvas: CanvasClient = Depends(get_canvas),
                        db: Session = Depends(get_db)) -> dict[str, int]:
    try:
        return canvas_import.refresh_submissions(course_id, canvas, db)
    except CanvasError as exc:
        raise canvas_error(exc) from exc


@router.post("/courses/{course_id}/sync")
def sync_course(course_id: int, canvas: CanvasClient = Depends(get_canvas), db: Session = Depends(get_db)) -> dict[str, object]:
    try:
        return canvas_import.sync_course(course_id, canvas, db)
    except CanvasError as exc:
        raise canvas_error(exc) from exc


@router.get("/courses/{course_id}/sync/{run_id}")
def read_sync(course_id: int, run_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    try:
        return canvas_import.read_sync(course_id, run_id, db)
    except CanvasError as exc:
        raise canvas_error(exc) from exc


@router.post("/courses/{course_id}/sync/{run_id}/retry")
def retry_sync(course_id: int, run_id: int, canvas: CanvasClient = Depends(get_canvas), db: Session = Depends(get_db)) -> dict[str, object]:
    try:
        return canvas_import.retry_sync(course_id, run_id, canvas, db)
    except CanvasError as exc:
        raise canvas_error(exc) from exc


@router.get("/courses/{course_id}/resources")
def list_resources(course_id: int, limit: int = 50, offset: int = 0, metadata_only: bool = False,
                   db: Session = Depends(get_db)) -> dict[str, object]:
    try:
        return canvas_catalog.list_resources(course_id, limit, offset, db, metadata_only=metadata_only)
    except CanvasError as exc:
        raise canvas_error(exc) from exc


@router.get("/courses/{course_id}/summary")
def course_canvas_summary(course_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    try:
        return canvas_catalog.course_canvas_summary(course_id, db)
    except CanvasError as exc:
        raise canvas_error(exc) from exc


@router.get("/courses/{course_id}/modules")
def list_modules(course_id: int, limit: int = 50, offset: int = 0, db: Session = Depends(get_db)) -> dict[str, object]:
    try:
        return canvas_catalog.list_modules(course_id, limit, offset, db)
    except CanvasError as exc:
        raise canvas_error(exc) from exc


@router.get("/courses/{course_id}/modules/{module_id}/items")
def list_module_items(course_id: int, module_id: int, limit: int = 100, offset: int = 0, db: Session = Depends(get_db)) -> dict[str, object]:
    try:
        return canvas_catalog.list_module_items(course_id, module_id, limit, offset, db)
    except CanvasError as exc:
        raise canvas_error(exc) from exc
