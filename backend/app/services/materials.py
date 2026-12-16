"""Source parsing, file storage, and material persistence."""

from app.core.errors import UseCaseError

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
from typing import Literal
from uuid import uuid4

from bs4 import BeautifulSoup, Tag
from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import ROOT
from app.persistence.models import Material, ProcessingRun, SourcePassage
from app.contracts.schemas import MaterialRead
from app.services.courses import require_course
from app.services.file_formats import validate_original


DATA_ROOT = ROOT / "data" / "materials"
MAX_BYTES = 20 * 1024 * 1024


def require_material(db: Session, course_id: int, material_id: int) -> Material:
    material = db.scalar(select(Material).where(Material.id == material_id, Material.course_id == course_id))
    if material is None:
        raise UseCaseError("not_found", "Material not found in this course")
    return material


def paragraph_passages(raw: bytes) -> list[tuple[str, int, str]]:
    content = raw.decode("utf-8-sig")
    blocks = [block.strip() for block in re.split(r"\n\s*\n", content.replace("\r\n", "\n")) if block.strip()]
    return [("paragraph", number, block) for number, block in enumerate(blocks, 1)]


def pdf_passages(raw: bytes) -> list[tuple[str, int, str]]:
    reader = PdfReader(BytesIO(raw))
    # PDF glyph maps can produce NUL. PostgreSQL text cannot store that code point.
    # Preserve the original file, and keep page numbers even when a page becomes empty.
    return [
        ("pdf_page", number, content)
        for number, page in enumerate(reader.pages, 1)
        if (content := (page.extract_text() or "").replace("\x00", " ").strip())
    ]


def html_document(raw: bytes) -> tuple[BeautifulSoup, list[Tag]]:
    soup = BeautifulSoup(raw.decode("utf-8-sig"), "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    names = ("h1", "h2", "h3", "p", "li")
    # A list item containing paragraphs is a container. Keep inline text before,
    # between and after those paragraphs, without collecting the children twice.
    for item in soup.find_all("li"):
        if not item.find(names):
            continue
        item.name = "div"
        inline = None
        for child in list(item.contents):
            if isinstance(child, Tag) and (child.name in names or child.find(names)):
                inline = None
                continue
            if inline is None:
                inline = soup.new_tag("p")
                child.insert_before(inline)
            inline.append(child.extract())
    blocks = [tag for tag in soup.find_all(names) if tag.get_text(" ", strip=True)]
    return soup, blocks or ([soup] if soup.get_text(" ", strip=True) else [])


def html_blocks(raw: bytes) -> list[Tag]:
    return html_document(raw)[1]


def html_passages(raw: bytes) -> list[tuple[str, int, str]]:
    return [("html_block", n, block.get_text(" ", strip=True))
            for n, block in enumerate(html_blocks(raw), 1)]


@dataclass
class PreparedMaterial:
    title: str
    original_name: str | None
    kind: Literal["manual_text", "uploaded_text", "pdf", "canvas_html", "attachment"]
    relative: Path
    status: str
    error: str | None
    passages: list[tuple[str, int, str]]
    content_hash: str
    byte_size: int


def prepare_material(course_id: int, title: str, raw: bytes, kind: Literal["manual_text", "uploaded_text", "pdf", "canvas_html", "attachment"], original_name: str | None) -> PreparedMaterial:
    if not raw or len(raw) > MAX_BYTES:
        raise UseCaseError("too_large", "File must contain data and be at most 20 MB")
    suffix = ".pdf" if kind == "pdf" else ".html" if kind == "canvas_html" else ".txt"
    if kind == "attachment":
        validate_original(original_name or "", raw)
        suffix = Path(original_name or "").suffix.lower()
    relative = Path(str(course_id)) / f"{uuid4().hex}{suffix}"
    destination = DATA_ROOT / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(raw)
    if kind == "attachment":
        return PreparedMaterial(title.strip(), original_name, kind, relative, "saved", None, [],
                                sha256(raw).hexdigest(), len(raw))
    status = "ready"
    error = None
    passages: list[tuple[str, int, str]] = []
    try:
        passages = pdf_passages(raw) if kind == "pdf" else html_passages(raw) if kind == "canvas_html" else paragraph_passages(raw)
        if not passages:
            status = "needs_ocr" if kind == "pdf" else "failed"
            error = "No extractable text found."
    except Exception as exc:
        status = "failed"
        error = f"{type(exc).__name__}: {str(exc)[:300]}"
    return PreparedMaterial(title.strip(), original_name, kind, relative, status, error, passages, sha256(raw).hexdigest(), len(raw))


def add_prepared_material(db: Session, course_id: int, prepared: PreparedMaterial) -> Material:
    material = Material(
        course_id=course_id,
        title=prepared.title,
        original_name=prepared.original_name,
        source_kind=prepared.kind,
        status=prepared.status,
        storage_path=prepared.relative.as_posix(),
        content_sha256=prepared.content_hash,
        byte_size=prepared.byte_size,
        processing_error=prepared.error,
    )
    db.add(material)
    db.flush()
    db.add(ProcessingRun(material_id=material.id, status=prepared.status, error=prepared.error, finished_at=datetime.now(timezone.utc)))
    db.add_all(SourcePassage(material_id=material.id, locator_kind=kind, locator_index=index, text=content) for kind, index, content in prepared.passages)
    return material


def add_prepared_batch(db: Session, course_id: int, prepared: dict[tuple[str, str], PreparedMaterial]) -> dict[tuple[str, str], Material]:
    materials = {
        key: Material(course_id=course_id, title=item.title, original_name=item.original_name,
                      source_kind=item.kind, status=item.status, storage_path=item.relative.as_posix(),
                      content_sha256=item.content_hash, byte_size=item.byte_size, processing_error=item.error)
        for key, item in prepared.items()
    }
    db.add_all(materials.values())
    db.flush()
    db.add_all(ProcessingRun(material_id=materials[key].id, status=item.status, error=item.error, finished_at=datetime.now(timezone.utc)) for key, item in prepared.items())
    db.add_all(SourcePassage(material_id=materials[key].id, locator_kind=kind, locator_index=index, text=content)
               for key, item in prepared.items() for kind, index, content in item.passages)
    return materials


def store_material(
    db: Session,
    course_id: int,
    title: str,
    raw: bytes,
    kind: Literal["manual_text", "uploaded_text", "pdf", "canvas_html", "attachment"],
    original_name: str | None,
) -> MaterialRead:
    require_course(db, course_id)
    db.rollback()  # Do file I/O and parsing outside the course lookup transaction.
    prepared = prepare_material(course_id, title, raw, kind, original_name)
    try:
        material = add_prepared_material(db, course_id, prepared)
        db.commit()
        db.refresh(material)
    except Exception:
        db.rollback()
        (DATA_ROOT / prepared.relative).unlink(missing_ok=True)
        raise
    return MaterialRead.model_validate(material)
