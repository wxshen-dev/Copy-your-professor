"""Course-local raster images used in saved Canvas pages. No library rows for layout art."""
from dataclasses import dataclass
from pathlib import Path
import re

from app.core.errors import UseCaseError
from app.services import materials
from app.services.canvas_links import course_path
from app.services.file_formats import IMAGES


@dataclass(frozen=True)
class ImageRef:
    file_id: int
    alt: str
    block: int


def image_refs(raw: bytes, course: int, origin: str) -> list[ImageRef]:
    if b"<img" not in raw.lower():
        return []
    doc, blocks = materials.html_document(raw)
    positions = {id(b): n for n, b in enumerate(blocks, 1)}
    refs = []
    preceding = 0
    for tag in doc.find_all(True):
        preceding = positions.get(id(tag), preceding)
        if tag.name != "img" or not tag.get("src"):
            continue
        path = course_path(tag["src"], origin, course)
        match = re.fullmatch(r"files/([1-9]\d{0,17})(?:/(?:preview|download))?", path)
        if match:
            refs.append(ImageRef(int(match[1]), str(tag.get("alt") or "")[:240], preceding))
    return refs


def image_path(course_id: int, fid: int) -> Path:
    return materials.DATA_ROOT / str(course_id) / "inline" / str(fid)


def media_type(header: bytes) -> str:
    if header.startswith(b"RIFF") and header[8:12] == b"WEBP" and header[12:16] in (b"VP8 ", b"VP8L", b"VP8X"):
        return "image/webp"
    for ext, signature in IMAGES.items():
        if header.startswith(signature):
            return "image/jpeg" if ext in (".jpg", ".jpeg") else "image/" + ext[1:]
    raise UseCaseError("unsupported_media", "Not a supported Canvas image.")


def local_image(course_id: int, fid: int) -> tuple[Path, str]:
    path = image_path(course_id, fid)
    if not path.is_file() or not path.resolve().is_relative_to(materials.DATA_ROOT.resolve()):
        raise UseCaseError("not_found", "Image is unavailable.")
    with path.open("rb") as src:
        return path, media_type(src.read(16))
