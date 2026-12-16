"""Only serve catalogued originals. Never follow model URLs or accept client paths."""

import os
import re
from tempfile import SpooledTemporaryFile
from zipfile import ZipFile

from sqlalchemy.orm import Session

from app.core.errors import UseCaseError
from app.persistence.models import Material
from app.persistence.reference_queries import linked_originals
from app.services import reference_brief as brief
from app.services.learning_materials import get_original, original_file
from app.services.references import _external_links, _task, stored


def open_slides(db: Session, course: int, mid: int):
    path, _, disposition, _ = get_original(course, mid, db)
    db.rollback()
    if disposition != "attachment" or path.suffix.lower() not in {".ppt", ".pptx"}:
        raise UseCaseError("unsupported_media", "Only saved PowerPoint files can be opened here.")
    if os.name != "nt":
        raise UseCaseError("unavailable", "Download the presentation to open it on this platform.")
    try:
        os.startfile(str(path), "open")
    except OSError as exc:
        raise UseCaseError("unavailable", "Could not open PowerPoint. Download the file instead.") from exc


def _name(m: Material, filename: str):
    safe = re.sub(r'[\x00-\x1f<>:"/\\|?*]', "_", filename).strip(". ")
    if m.source_kind == "pdf" and not safe.lower().endswith(".pdf"):
        safe += ".pdf"
    return f"{m.id}-{safe[-145:]}"


def _stream(file):
    with file:
        while block := file.read(128 * 1024):
            yield block


def _direct(db, course, task, links):
    if not links:
        return {}
    base = (task.html_url or "").split("/assignments/")[0]
    urls = {base + "/" + key: key for key in links if not key.startswith("files/")}
    file_ids = [key.split("/")[1] for key in links if key.startswith("files/")]
    rows = db.execute(linked_originals(course, file_ids, list(urls))).all()
    return {("files/" + external if kind == "files" else urls[url]): m for m, kind, external, url in rows}


def _write(bundle, m):
    path, _, _, filename = original_file(m)
    name = _name(m, filename)
    if m.source_kind == "canvas_html":
        name = _name(m, m.title + ".txt")
        bundle.writestr(name, brief.readable(brief.document(path.read_bytes())))
    else:
        bundle.write(path, name)
    return name


def archive(db: Session, course: int, mid: int):
    task = _task(db, course, mid, allow_offline=True)
    pack, materials = stored(db, course, mid, task)
    db.expunge_all()
    db.rollback()
    path, *_ = original_file(task)
    soup = brief.document(path.read_bytes())
    links, public = brief.destinations(soup, task)
    instructions = brief.readable(soup)
    grading = brief.rubric(task, instructions)
    assignment = brief.assignment(task, instructions)
    related = _direct(db, course, task, links)
    db.expunge_all()
    db.rollback()
    missing = []
    files = []
    included = set()
    # The streaming iterator takes ownership after the archive is built.
    buf = SpooledTemporaryFile(max_size=8 * 1024 * 1024)  # noqa: SIM115
    try:
        with ZipFile(buf, "w") as bundle:
            bundle.writestr("Assignment.txt", assignment)
            if grading:
                bundle.writestr("Rubric.txt", grading)
            else:
                grading = (
                    "No separate grading criteria identified in the local copy. See the full instructions."
                )

            def add(m, detail):
                if m.content_sha256 in included:
                    return
                try:
                    name = _write(bundle, m)
                except (UseCaseError, OSError):
                    missing.append("Original unavailable · " + m.title)
                    return
                included.add(m.content_sha256)
                source = by_id.get(m.id)
                if source and source.requirement and source.evidence:
                    detail += (
                        f"\nRequirement excerpt · {source.requirement}\nSource excerpt · {source.evidence}"
                    )
                files.append((name, m.title, detail))

            by_id = {item.material_id: item for item in pack.items} if pack else {}
            for key, label in links.items():
                if key not in related:
                    missing.append("Linked original unavailable · " + label)
                else:
                    detail = "Linked in the instructions · " + label
                    source = related[key]
                    item = by_id.get(source.id)
                    if item and item.page:
                        detail += f" · Suggested page {item.page}"
                    if item and item.passage_id:
                        detail += "\nAI suggestion · " + item.reason
                    add(source, detail)
            if pack:
                missing.extend(pack.unmatched_titles)
                if pack.outdated:
                    missing.append("Some saved references changed and were excluded.")
                if pack.limited:
                    missing.append("Search was limited to the highest-ranked candidates.")
                for item in pack.items:
                    pages = sorted(set(item.related_pages + ([item.page] if item.page else [])))
                    locator = " · Suggested pages " + ", ".join(map(str, pages)) if pages else ""
                    origin = (
                        "Text match" if item.local_match else "Attached" if item.attached else "AI suggestion"
                    )
                    add(materials[item.material_id], origin + locator + "\n" + item.reason)
            public = list(dict.fromkeys([*public, *_external_links(instructions)]))
            notes = [
                task.title,
                "Assignment.txt",
                "Rubric.txt" if "Rubric.txt" in bundle.namelist() else grading,
            ]
            notes.extend(f"{label}\n{name}\n{detail}" for name, label, detail in files)
            if public:
                notes.append("Online only\n" + "\n".join(public))
            if missing:
                notes.append("Not included\n" + "\n".join(missing))
            bundle.writestr("References.txt", "\n\n".join(notes))
            bundle.writestr(
                "Start here.html", brief.index_html(task.title, assignment, grading, files, public, missing)
            )
        buf.seek(0)
        return _stream(buf)
    except Exception:
        buf.close()
        raise
