"""Phase 1: local sources, user-authored concepts, and one recall record."""

from datetime import datetime, timedelta, timezone
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from bs4 import BeautifulSoup
from pypdf import PdfReader
from sqlalchemy import exists, func, select, update
from sqlalchemy.orm import Session

from app.config import ROOT
from app.db import get_db
from app.models import CanvasResource, ConceptGroup, Course, KnowledgePoint, Material, PracticeAttempt, ProcessingRun, SourcePassage, StudyTask
from app.schemas import (
    AttemptCreate,
    AttemptPage,
    AttemptRead,
    KnowledgeCreate,
    KnowledgePage,
    KnowledgeRead,
    KnowledgeUpdate,
    MaterialDetail,
    MaterialPage,
    MaterialRead,
    MaterialTextCreate,
    PassagePage,
    PassageRead,
    TaskRead,
    TodayRead,
)


router = APIRouter()
DATA_ROOT = ROOT / "data" / "materials"
MAX_BYTES = 20 * 1024 * 1024


def require_course(db: Session, course_id: int) -> None:
    if db.get(Course, course_id) is None:
        raise HTTPException(404, "Course not found")


def require_material(db: Session, course_id: int, material_id: int) -> Material:
    material = db.scalar(select(Material).where(Material.id == material_id, Material.course_id == course_id))
    if material is None:
        raise HTTPException(404, "Material not found in this course")
    return material


def paragraph_passages(raw: bytes) -> list[tuple[str, int, str]]:
    content = raw.decode("utf-8-sig")
    blocks = [block.strip() for block in re.split(r"\n\s*\n", content.replace("\r\n", "\n")) if block.strip()]
    return [("paragraph", number, block) for number, block in enumerate(blocks, 1)]


def pdf_passages(raw: bytes) -> list[tuple[str, int, str]]:
    reader = PdfReader(BytesIO(raw))
    return [
        ("pdf_page", number, content)
        for number, page in enumerate(reader.pages, 1)
        if (content := (page.extract_text() or "").strip())
    ]


def html_passages(raw: bytes) -> list[tuple[str, int, str]]:
    soup = BeautifulSoup(raw.decode("utf-8-sig"), "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    blocks = [tag.get_text(" ", strip=True) for tag in soup.find_all(["h1", "h2", "h3", "p", "li"])]
    blocks = [block for block in blocks if block]
    if not blocks and (plain := soup.get_text(" ", strip=True)):
        blocks = [plain]
    return [("html_block", number, block) for number, block in enumerate(blocks, 1)]


@dataclass
class PreparedMaterial:
    title: str
    original_name: str | None
    kind: Literal["manual_text", "uploaded_text", "pdf", "canvas_html"]
    relative: Path
    status: str
    error: str | None
    passages: list[tuple[str, int, str]]
    content_hash: str
    byte_size: int


def prepare_material(course_id: int, title: str, raw: bytes, kind: Literal["manual_text", "uploaded_text", "pdf", "canvas_html"], original_name: str | None) -> PreparedMaterial:
    if not raw or len(raw) > MAX_BYTES:
        raise HTTPException(413, "File must contain data and be at most 20 MB")
    suffix = ".pdf" if kind == "pdf" else ".html" if kind == "canvas_html" else ".txt"
    relative = Path(str(course_id)) / f"{uuid4().hex}{suffix}"
    destination = DATA_ROOT / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(raw)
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
    kind: Literal["manual_text", "uploaded_text", "pdf", "canvas_html"],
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


@router.post("/courses/{course_id}/materials/text", response_model=MaterialRead, status_code=201)
def create_text_material(course_id: int, payload: MaterialTextCreate, db: Session = Depends(get_db)) -> MaterialRead:
    if not payload.title.strip() or not payload.text.strip():
        raise HTTPException(422, "Title and text must not be blank")
    return store_material(db, course_id, payload.title, payload.text.encode("utf-8"), "manual_text", None)


@router.post("/courses/{course_id}/materials", response_model=MaterialRead, status_code=201)
def upload_material(course_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)) -> MaterialRead:
    filename = Path(file.filename or "upload").name[:255]
    suffix = Path(filename).suffix.lower()
    if suffix not in (".pdf", ".txt"):
        raise HTTPException(415, "Phase 1 supports PDF and UTF-8 text files")
    raw = file.file.read(MAX_BYTES + 1)
    return store_material(db, course_id, Path(filename).stem[:240] or "Untitled material", raw, "pdf" if suffix == ".pdf" else "uploaded_text", filename)


@router.get("/courses/{course_id}/materials", response_model=MaterialPage)
def list_materials(
    course_id: int,
    search: str | None = Query(None, max_length=200),
    status: Literal["ready", "needs_ocr", "failed"] | None = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> MaterialPage:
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


@router.get("/courses/{course_id}/materials/{material_id}", response_model=MaterialDetail)
def get_material(course_id: int, material_id: int, db: Session = Depends(get_db)) -> MaterialDetail:
    material = require_material(db, course_id, material_id)
    passage_count = db.scalar(select(func.count(SourcePassage.id)).where(SourcePassage.material_id == material_id)) or 0
    is_canvas = db.scalar(select(exists(select(CanvasResource.id).where(CanvasResource.material_id == material_id))))
    return MaterialDetail(**MaterialRead.model_validate(material).model_copy(update={"origin": "canvas" if is_canvas else "manual"}).model_dump(), passage_count=passage_count)


@router.get("/courses/{course_id}/materials/{material_id}/original")
def get_original(course_id: int, material_id: int, db: Session = Depends(get_db)) -> FileResponse:
    material = require_material(db, course_id, material_id)
    root = DATA_ROOT.resolve()
    source = (DATA_ROOT / material.storage_path).resolve()
    if not source.is_relative_to(root) or not source.is_file():
        raise HTTPException(404, "Original file is missing")
    media_type = "application/pdf" if material.source_kind == "pdf" else "text/html; charset=utf-8" if material.source_kind == "canvas_html" else "text/plain; charset=utf-8"
    return FileResponse(source, media_type=media_type, content_disposition_type="attachment" if material.source_kind == "canvas_html" else "inline")


@router.get("/courses/{course_id}/materials/{material_id}/passages", response_model=PassagePage)
def list_passages(
    course_id: int,
    material_id: int,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> PassagePage:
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


@router.get("/courses/{course_id}/passages/{passage_id}", response_model=PassageRead)
def get_passage(course_id: int, passage_id: int, db: Session = Depends(get_db)) -> SourcePassage:
    passage = db.scalar(
        select(SourcePassage)
        .join(Material, Material.id == SourcePassage.material_id)
        .where(SourcePassage.id == passage_id, Material.course_id == course_id)
    )
    if passage is None:
        raise HTTPException(404, "Passage not found in this course")
    return passage


def knowledge_read(concept: KnowledgePoint, source_title: str, material_id: int, locator_kind: str, locator_index: int, source_text: str | None = None) -> KnowledgeRead:
    return KnowledgeRead(
        id=concept.id,
        course_id=concept.course_id,
        title=concept.title,
        summary=concept.summary,
        what_text=concept.what_text,
        why_text=concept.why_text,
        example_text=concept.example_text,
        english_text=concept.english_text,
        traps_text=concept.traps_text,
        why_matters=concept.why_matters,
        explanation_parts=concept.explanation_parts,
        source_passage_id=concept.source_passage_id,
        source_title=source_title,
        material_id=material_id,
        group_id=concept.group_id,
        map_order=concept.map_order,
        locator_kind=locator_kind,
        locator_index=locator_index,
        source_text=source_text,
        created_at=concept.created_at,
    )


@router.post("/courses/{course_id}/concepts", response_model=KnowledgeRead, status_code=201)
def create_concept(course_id: int, payload: KnowledgeCreate, db: Session = Depends(get_db)) -> KnowledgeRead:
    require_course(db, course_id)
    if not payload.title.strip() or not payload.summary.strip():
        raise HTTPException(422, "Title and summary must not be blank")
    source_id = db.scalar(
        select(SourcePassage.id)
        .join(Material, Material.id == SourcePassage.material_id)
        .where(SourcePassage.id == payload.source_passage_id, Material.course_id == course_id, Material.status == "ready", Material.is_current.is_(True))
    )
    if source_id is None:
        raise HTTPException(404, "Ready source passage not found in this course")
    concept = KnowledgePoint(course_id=course_id, title=payload.title.strip(), summary=payload.summary.strip(), source_passage_id=source_id,
                             **payload.model_dump(include={"what_text", "why_text", "example_text", "english_text", "traps_text", "why_matters", "explanation_parts"}))
    db.add(concept)
    db.flush()
    db.add(StudyTask(course_id=course_id, concept_id=concept.id, status="pending"))
    db.commit()
    return get_concept(course_id, concept.id, db)


@router.patch("/courses/{course_id}/concepts/{concept_id}", response_model=KnowledgeRead)
def update_concept(course_id: int, concept_id: int, payload: KnowledgeUpdate, db: Session = Depends(get_db)) -> KnowledgeRead:
    concept = db.scalar(select(KnowledgePoint).where(KnowledgePoint.id == concept_id, KnowledgePoint.course_id == course_id))
    if concept is None:
        raise HTTPException(404, "Concept not found in this course")
    changes = payload.model_dump(exclude_unset=True)
    if "group_id" in changes and changes["group_id"] is not None:
        group = db.scalar(select(ConceptGroup.id).where(ConceptGroup.id == changes["group_id"], ConceptGroup.course_id == course_id))
        if group is None:
            raise HTTPException(404, "Group not found in this course")
    if "source_passage_id" in changes:
        source_id = changes["source_passage_id"]
        valid_source = db.scalar(
            select(SourcePassage.id).join(Material, Material.id == SourcePassage.material_id)
            .where(SourcePassage.id == source_id, Material.course_id == course_id, Material.status == "ready", Material.is_current.is_(True))
        )
        if valid_source is None:
            raise HTTPException(404, "Ready source passage not found in this course")
    for key in ("title", "summary"):
        if key in changes:
            value = changes[key]
            if value is None or not value.strip():
                raise HTTPException(422, f"{key} must not be blank")
            changes[key] = value.strip()
    for key, value in changes.items():
        setattr(concept, key, value)
    db.commit()
    return get_concept(course_id, concept_id, db)


@router.get("/courses/{course_id}/concepts", response_model=KnowledgePage)
def list_concepts(
    course_id: int,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> KnowledgePage:
    require_course(db, course_id)
    total = db.scalar(select(func.count(KnowledgePoint.id)).where(KnowledgePoint.course_id == course_id)) or 0
    rows = db.execute(
        select(KnowledgePoint, Material.title, Material.id, SourcePassage.locator_kind, SourcePassage.locator_index)
        .join(SourcePassage, SourcePassage.id == KnowledgePoint.source_passage_id)
        .join(Material, Material.id == SourcePassage.material_id)
        .where(KnowledgePoint.course_id == course_id)
        .order_by(KnowledgePoint.created_at.desc(), KnowledgePoint.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return KnowledgePage(items=[knowledge_read(*row) for row in rows], total=total, limit=limit, offset=offset)


@router.get("/courses/{course_id}/concepts/{concept_id}", response_model=KnowledgeRead)
def get_concept(course_id: int, concept_id: int, db: Session = Depends(get_db)) -> KnowledgeRead:
    row = db.execute(
        select(KnowledgePoint, Material.title, Material.id, SourcePassage.locator_kind, SourcePassage.locator_index, SourcePassage.text)
        .join(SourcePassage, SourcePassage.id == KnowledgePoint.source_passage_id)
        .join(Material, Material.id == SourcePassage.material_id)
        .where(KnowledgePoint.course_id == course_id, KnowledgePoint.id == concept_id)
    ).one_or_none()
    if row is None:
        raise HTTPException(404, "Concept not found in this course")
    return knowledge_read(*row)


@router.post("/courses/{course_id}/attempts", response_model=AttemptRead, status_code=201)
def create_attempt(course_id: int, payload: AttemptCreate, db: Session = Depends(get_db)) -> PracticeAttempt:
    concept = db.scalar(select(KnowledgePoint.id).where(KnowledgePoint.id == payload.concept_id, KnowledgePoint.course_id == course_id))
    if concept is None:
        raise HTTPException(404, "Concept not found in this course")
    if not payload.answer_text.strip():
        raise HTTPException(422, "Write an answer before saving")
    attempt = PracticeAttempt(course_id=course_id, concept_id=concept, answer_text=payload.answer_text.strip(), self_rating=payload.self_rating)
    db.add(attempt)
    db.execute(
        update(StudyTask)
        .where(StudyTask.course_id == course_id, StudyTask.concept_id == concept, StudyTask.status == "pending")
        .values(status="completed", completed_at=datetime.now(timezone.utc))
    )
    db.commit()
    db.refresh(attempt)
    return attempt


@router.get("/courses/{course_id}/attempts", response_model=AttemptPage)
def list_attempts(
    course_id: int,
    concept_id: int,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> AttemptPage:
    if db.scalar(select(KnowledgePoint.id).where(KnowledgePoint.id == concept_id, KnowledgePoint.course_id == course_id)) is None:
        raise HTTPException(404, "Concept not found in this course")
    condition = (PracticeAttempt.course_id == course_id, PracticeAttempt.concept_id == concept_id)
    total = db.scalar(select(func.count(PracticeAttempt.id)).where(*condition)) or 0
    rows = db.scalars(
        select(PracticeAttempt).where(*condition).order_by(PracticeAttempt.created_at.desc(), PracticeAttempt.id.desc()).limit(limit).offset(offset)
    ).all()
    return AttemptPage(items=[AttemptRead.model_validate(row) for row in rows], total=total, limit=limit, offset=offset)


@router.get("/today", response_model=TodayRead)
def today(limit: int = Query(50, ge=1, le=100), db: Session = Depends(get_db)) -> TodayRead:
    total = db.scalar(select(func.count(StudyTask.id)).where(StudyTask.status == "pending")) or 0
    rows = db.execute(
        select(StudyTask, Course.name, Course.code, KnowledgePoint.title)
        .join(Course, Course.id == StudyTask.course_id)
        .join(KnowledgePoint, KnowledgePoint.id == StudyTask.concept_id)
        .where(StudyTask.status == "pending")
        .order_by(StudyTask.created_at, StudyTask.id)
        .limit(limit)
    ).all()
    completed_rows = db.execute(
        select(StudyTask, Course.name, Course.code, KnowledgePoint.title)
        .join(Course, Course.id == StudyTask.course_id)
        .join(KnowledgePoint, KnowledgePoint.id == StudyTask.concept_id)
        .where(StudyTask.status == "completed", StudyTask.completed_at >= datetime.now(timezone.utc) - timedelta(hours=24))
        .order_by(StudyTask.completed_at.desc(), StudyTask.id.desc())
        .limit(limit)
    ).all()
    def task_read(row) -> TaskRead:
        task, course_name, course_code, concept_title = row
        return TaskRead(id=task.id, course_id=task.course_id, course_name=course_name, course_code=course_code, concept_id=task.concept_id, concept_title=concept_title, created_at=task.created_at)
    return TodayRead(
        items=[task_read(row) for row in rows],
        completed_recently=[task_read(row) for row in completed_rows],
        total=total,
    )
