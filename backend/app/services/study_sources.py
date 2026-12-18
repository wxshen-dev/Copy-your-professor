"""Local input boundaries for user-selected, same-course texts."""
import re
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree

from app.services.courses import require_course
from app.services.materials import pdf_passages, MAX_BYTES
from app.persistence.study_sources import library_query, sample_query
from app.core.errors import UseCaseError


def sources(course_id, offset, db):
    require_course(db, course_id)
    rows = db.execute(library_query(course_id).offset(offset).limit(101)).all()
    return {"items": [dict(row._mapping) for row in rows[:100]], "more": len(rows) > 100}


def selected_rows(db, course_id, ids):
    require_course(db, course_id)
    rows = db.execute(sample_query(course_id, ids)).all() if ids else []
    if {row[0] for row in rows} != set(ids):
        raise UseCaseError("invalid", "A selected source is unavailable in this course.")
    return rows


def redact(text):
    return re.sub(r"\S+@\S+", "[email]", text)


def excerpts(db, course_id, ids):
    return {pid: [name, redact(text)] for _, name, pid, text in selected_rows(db, course_id, ids)}


def read_handout(name, raw):
    if not raw or len(raw) > MAX_BYTES:
        raise UseCaseError("too_large", "Choose a nonempty file up to 20 MB.")
    ext = Path(name).suffix.lower()
    try:
        if ext == ".pdf":
            body = "\n".join(text for _, _, text in pdf_passages(raw))
        elif ext == ".txt":
            body = raw.decode("utf-8-sig")
        elif ext in {".pptx", ".docx"}:
            with ZipFile(BytesIO(raw)) as archive:
                pattern = r"ppt/slides/slide(\d+)\.xml" if ext == ".pptx" else r"word/document\.xml"
                parts = sorted((int(m.group(1)) if m.groups() else 1, part)
                               for part in archive.namelist() if (m := re.fullmatch(pattern, part)))
                if sum(archive.getinfo(p).file_size for _, p in parts) > 30_000_000:
                    raise ValueError()
                body = "\n".join(" ".join(t.text or "" for t in ElementTree.fromstring(
                    archive.read(part)).iter() if t.tag.endswith("}t")) for _, part in parts)
        else:
            raise ValueError()
    except Exception as exc:
        raise UseCaseError("unsupported_media", "Use a readable PDF, PPTX, DOCX or TXT file.") from exc
    if not body.strip():
        raise UseCaseError("invalid", "No readable text. Paste a screenshot with your question.")
    return {"text": body.strip()[:24000], "partial": len(body.strip()) > 24000}
