"""Original-only formats. Never execute or unpack an uploaded document."""
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from app.core.errors import UseCaseError


OFFICE_PARTS = {".docx": "word/document.xml", ".pptx": "ppt/presentation.xml", ".xlsx": "xl/workbook.xml"}
LEGACY = {".doc", ".ppt", ".xls"}
IMAGES = {".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff", ".png": b"\x89PNG\r\n\x1a\n", ".gif": b"GIF8"}
ORIGINALS = set(OFFICE_PARTS) | LEGACY | set(IMAGES) | {".csv", ".tsv", ".odt", ".ods", ".odp"}


MIME_EXTENSIONS = {
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": ".pptx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
    "application/msword": ".doc", "application/vnd.ms-excel": ".xls",
    "application/vnd.ms-powerpoint": ".ppt", "text/csv": ".csv",
}


def document_name(metadata: dict) -> str:
    name = str(metadata.get("display_name") or metadata.get("filename") or "File")
    if Path(name).suffix.lower() in ORIGINALS | {".pdf", ".txt"}:
        return name
    original = Path(str(metadata.get("filename") or "")).suffix.lower()
    mime = str(metadata.get("content-type") or metadata.get("content_type") or "").split(";")[0].lower()
    return name + (original if original in ORIGINALS else MIME_EXTENSIONS.get(mime, ""))


def validate_original(name: str, raw: bytes) -> None:
    ext = Path(name).suffix.lower()
    valid = False
    if ext in OFFICE_PARTS or ext in (".odt", ".ods", ".odp"):
        try:
            with ZipFile(BytesIO(raw)) as archive:
                entries = set(archive.namelist())
                expected = {OFFICE_PARTS[ext], "[Content_Types].xml"} if ext in OFFICE_PARTS else {"mimetype", "content.xml"}
                valid = expected <= entries
        except BadZipFile:
            pass
    elif ext in LEGACY:
        valid = raw.startswith(bytes.fromhex("D0CF11E0A1B11AE1"))
    elif ext in IMAGES:
        valid = raw.startswith(IMAGES[ext])
    elif ext in (".csv", ".tsv"):
        valid = bool(raw.strip()) and b"\x00" not in raw and not raw.lstrip().startswith(b"<")
    if not valid:
        raise UseCaseError("unsupported_media", "The file did not match its document format.")
