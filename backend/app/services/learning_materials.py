"""Learning Materials use cases."""

from pathlib import Path
from sqlalchemy import exists, func, select
from app.core.errors import UseCaseError
from app.contracts.schemas import MaterialDetail, MaterialPage, MaterialRead, PassagePage, PassageRead
from app.persistence.models import CanvasResource, Material, SourcePassage
from app.services.courses import require_course
from app.services.materials import DATA_ROOT, require_material, store_material


def create_text_material(course_id, payload, db):
    if not payload.title.strip() or not payload.text.strip():
        raise UseCaseError("invalid", "Title and text must not be blank")
    return store_material(db, course_id, payload.title, payload.text.encode("utf-8"), "manual_text", None)


def upload_material(course_id, original_name, raw, db):
    filename = Path(original_name).name[:255]
    suffix = Path(filename).suffix.lower()
    if suffix not in (".pdf", ".txt"):
        raise UseCaseError("unsupported_media", "Phase 1 supports PDF and UTF-8 text files")
    return store_material(db, course_id, Path(filename).stem[:240] or "Untitled material", raw, "pdf" if suffix == ".pdf" else "uploaded_text", filename)


def list_materials(course_id, search, status, limit, offset, db):
    require_course(db, course_id)
    counts = dict(db.execute(select(Material.status, func.count(Material.id)).where(Material.course_id == course_id, Material.is_current.is_(True)).group_by(Material.status)).all())
    condition = [Material.course_id == course_id, Material.is_current.is_(True)]
    if status:
        condition.append(Material.status == status)
    if search:
        condition.append(Material.title.ilike(f"%{search.strip()}%"))
    total = db.scalar(select(func.count(Material.id)).where(*condition)) or 0
    rows = db.execute(
        select(Material, exists(select(CanvasResource.id).where(CanvasResource.material_id == Material.id)).label("is_canvas"))
        .where(*condition).order_by(Material.created_at.desc(), Material.id.desc()).limit(limit).offset(offset)
    ).all()
    return MaterialPage(
        items=[MaterialRead.model_validate(row).model_copy(update={"origin": "canvas" if is_canvas else "manual"}) for row, is_canvas in rows],
        total=total,
        ready=counts.get("ready", 0),
        needs_attention=counts.get("needs_ocr", 0) + counts.get("failed", 0),
        limit=limit,
        offset=offset,
    )


def get_material(course_id, material_id, db):
    material = require_material(db, course_id, material_id)
    passage_count = db.scalar(select(func.count(SourcePassage.id)).where(SourcePassage.material_id == material_id)) or 0
    is_canvas = db.scalar(select(exists(select(CanvasResource.id).where(CanvasResource.material_id == material_id))))
    return MaterialDetail(**MaterialRead.model_validate(material).model_copy(update={"origin": "canvas" if is_canvas else "manual"}).model_dump(), passage_count=passage_count)


def get_original(course_id, material_id, db):
    material = require_material(db, course_id, material_id)
    root = DATA_ROOT.resolve()
    source = (DATA_ROOT / material.storage_path).resolve()
    if not source.is_relative_to(root) or not source.is_file():
        raise UseCaseError("not_found", "Original file is missing")
    media_type = "application/pdf" if material.source_kind == "pdf" else "text/html; charset=utf-8" if material.source_kind == "canvas_html" else "text/plain; charset=utf-8"
    return source, media_type, "attachment" if material.source_kind == "canvas_html" else "inline"


def list_passages(course_id, material_id, limit, offset, db):
    require_material(db, course_id, material_id)
    total = db.scalar(select(func.count(SourcePassage.id)).where(SourcePassage.material_id == material_id)) or 0
    rows = db.scalars(
        select(SourcePassage)
        .where(SourcePassage.material_id == material_id)
        .order_by(SourcePassage.locator_index, SourcePassage.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return PassagePage(items=[PassageRead.model_validate(row) for row in rows], total=total, limit=limit, offset=offset)


def get_passage(course_id, passage_id, db):
    passage = db.scalar(
        select(SourcePassage)
        .join(Material, Material.id == SourcePassage.material_id)
        .where(SourcePassage.id == passage_id, Material.course_id == course_id)
    )
    if passage is None:
        raise UseCaseError("not_found", "Passage not found in this course")
    return passage
