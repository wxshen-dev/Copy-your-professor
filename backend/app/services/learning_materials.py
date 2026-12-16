"""Learning Materials use cases."""

from pathlib import Path
from sqlalchemy import func, select
from sqlalchemy.orm import aliased
from app.core.errors import UseCaseError
from app.contracts.schemas import MaterialDetail, MaterialPage, MaterialRead, PassagePage, PassageRead
from app.persistence.models import CanvasResource, CourseModule, Material, ModuleItem, SourcePassage
from app.services.courses import require_course
from app.services.file_formats import ORIGINALS
from app.services.canvas_attachments import attach_local_files
from app.services.materials import DATA_ROOT, require_material, store_material


def create_text_material(course_id, payload, db):
    if not payload.title.strip() or not payload.text.strip():
        raise UseCaseError("invalid", "Title and text must not be blank")
    return store_material(db, course_id, payload.title, payload.text.encode("utf-8"), "manual_text", None)


def upload_material(course_id, original_name, raw, db):
    filename = Path(original_name).name[:255]
    suffix = Path(filename).suffix.lower()
    if suffix in ORIGINALS:
        return store_material(db, course_id, filename[:240], raw, "attachment", filename)
    if suffix not in (".pdf", ".txt"):
        raise UseCaseError("unsupported_media", "Choose a supported document, spreadsheet, slide deck, image, PDF or text file")
    return store_material(db, course_id, Path(filename).stem[:240] or "Untitled material", raw, "pdf" if suffix == ".pdf" else "uploaded_text", filename)


def _material_page(db, course_id, conditions, limit, offset):
    # Page before joining module references. One material can appear in several weeks.
    page = aliased(Material, select(Material).where(Material.course_id == course_id, *conditions)
                   .order_by(Material.created_at.desc(), Material.id.desc()).limit(limit).offset(offset).subquery())
    rows = db.execute(
        select(page, CanvasResource.id, CanvasResource.html_url, CourseModule.title)
        .outerjoin(CanvasResource, (CanvasResource.material_id == page.id) & (CanvasResource.course_id == course_id))
        .outerjoin(ModuleItem, ModuleItem.canvas_resource_id == CanvasResource.id)
        .outerjoin(CourseModule, (CourseModule.id == ModuleItem.module_id) & (CourseModule.course_id == course_id))
        .order_by(page.created_at.desc(), page.id.desc(), CourseModule.position, CourseModule.id)
    )
    items: dict[int, MaterialRead] = {}
    for row, resource_id, url, module in rows:
        if row.id not in items:
            item = MaterialRead.model_validate(row)
            if resource_id is not None:
                item.origin = "canvas"
                item.canvas_url = url
            items[row.id] = item
        if module and module not in items[row.id].canvas_modules:
            items[row.id].canvas_modules.append(module)
    return list(items.values())


def list_materials(course_id, search, status, limit, offset, db):
    require_course(db, course_id)
    counts = dict(db.execute(select(Material.status, func.count(Material.id)).where(Material.course_id == course_id, Material.is_current.is_(True)).group_by(Material.status)).all())
    condition = [Material.course_id == course_id, Material.is_current.is_(True)]
    if status:
        condition.append(Material.status == status)
    if search:
        pattern = f"%{search.strip()}%"
        matches = (select(CanvasResource.material_id)
                   .join(ModuleItem, ModuleItem.canvas_resource_id == CanvasResource.id)
                   .join(CourseModule, CourseModule.id == ModuleItem.module_id)
                   .where(CanvasResource.course_id == course_id, CourseModule.course_id == course_id,
                          CourseModule.title.ilike(pattern)))
        condition.append(Material.title.ilike(pattern) | Material.id.in_(matches))
    total = db.scalar(select(func.count(Material.id)).where(*condition)) or 0
    return MaterialPage(
        items=_material_page(db, course_id, condition, limit, offset),
        total=total,
        ready=counts.get("ready", 0),
        needs_attention=counts.get("needs_ocr", 0) + counts.get("failed", 0),
        limit=limit,
        offset=offset,
    )


def get_material(course_id, material_id, db):
    items = _material_page(db, course_id, [Material.id == material_id], 1, 0)
    if not items:
        raise UseCaseError("not_found", "Material not found in this course")
    passage_count = db.scalar(select(func.count(SourcePassage.id)).where(SourcePassage.material_id == material_id)) or 0
    return MaterialDetail(**items[0].model_dump(), passage_count=passage_count)


def get_original(course_id, material_id, db):
    material = require_material(db, course_id, material_id)
    return original_file(material)


def original_file(material):
    root = DATA_ROOT.resolve()
    source = (DATA_ROOT / material.storage_path).resolve()
    if not source.is_relative_to(root) or not source.is_file():
        raise UseCaseError("not_found", "Original file is missing")
    filename = material.original_name or source.name
    if material.source_kind == "attachment":
        return source, "application/octet-stream", "attachment", filename
    media_type = "application/pdf" if material.source_kind == "pdf" else "text/html; charset=utf-8" if material.source_kind == "canvas_html" else "text/plain; charset=utf-8"
    return source, media_type, "attachment" if material.source_kind == "canvas_html" else "inline", filename


def list_passages(course_id, material_id, limit, offset, db, anchor_id=None):
    material = require_material(db, course_id, material_id)
    order = (SourcePassage.locator_index, SourcePassage.id)
    if anchor_id is None:
        total = db.scalar(select(func.count(SourcePassage.id)).where(SourcePassage.material_id == material_id)) or 0
    else:
        # The PDF page or transcript segment number may have gaps. Rank only IDs.
        positions = select(
            SourcePassage.id, func.row_number().over(order_by=order).label("position"),
            func.count().over().label("total"),
        ).where(SourcePassage.material_id == material_id).subquery()
        anchor = db.execute(select(positions).where(positions.c.id == anchor_id)).one_or_none()
        if anchor is None:
            raise UseCaseError("not_found", "The citation was not found in this material.")
        total = anchor.total
        offset = (anchor.position - 1) // limit * limit
    rows = db.scalars(
        select(SourcePassage)
        .where(SourcePassage.material_id == material_id)
        .order_by(*order)
        .limit(limit)
        .offset(offset)
    ).all()
    items = [PassageRead.model_validate(row) for row in rows]
    page = PassagePage(items=items, total=total, limit=limit, offset=offset)
    if material.source_kind == "canvas_html":
        attach_local_files(db, course_id, material.id, material.storage_path, page)
    return page


def get_passage(course_id, passage_id, db):
    passage = db.scalar(
        select(SourcePassage)
        .join(Material, Material.id == SourcePassage.material_id)
        .where(SourcePassage.id == passage_id, Material.course_id == course_id)
    )
    if passage is None:
        raise UseCaseError("not_found", "Passage not found in this course")
    return passage
