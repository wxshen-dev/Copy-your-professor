"""Direct, same-course links in student-visible Canvas descriptions."""
import re
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from app.integrations.canvas_client import CanvasClient, CanvasError


def body_of(kind: str, source: dict) -> str | None:
    if kind in ("pages", "syllabus"):
        return source.get("body")
    if kind in ("announcements", "Discussion"):
        return source.get("message")
    return source.get("description")


def course_path(value: str, origin: str, course: int) -> str:
    try:
        url = urlsplit(value)
    except ValueError:
        return ""
    if (url.scheme or url.netloc) and (url.scheme != "https" or url.netloc != urlsplit(origin).netloc):
        return ""
    prefix = f"/courses/{course}/"
    path = url.path.removeprefix("/api/v1")
    return path[len(prefix):].rstrip("/") if path.startswith(prefix) else ""


def collect_linked_content(canvas: CanvasClient, course: int, modules: list[dict],
                           sources: dict[str, list[dict]], errors: list[str]) -> None:
    """One hop only. Resolve old slugs to canonical Canvas pages. Never read replies."""
    known = {("pages", page.get("url")) for page in sources.get("pages", []) if page.get("body")}
    known.update(("discussion_topics", str(a["id"])) for a in sources.get("announcements", []) if a.get("id"))
    for module in modules:
        for item in module.get("items", []):
            if item.get("type") == "Discussion":
                # Module discussions already have a place in the inventory, often as assignments.
                known.add(("discussion_topics", str(item.get("content_id"))))
            elif item.get("type") == "Page" and (item.get("content_details") or {}).get("locked_for_user"):
                known.add(("pages", item.get("page_url")))
    links = set()
    for kind, items in sources.items():
        for source in items:
            body = body_of(kind, source)
            if not body or source.get("locked_for_user") or source.get("published") is False:
                continue
            doc = BeautifulSoup(body, "html.parser")
            for tag in doc.find_all("a", href=True):
                path = course_path(tag["href"], canvas.origin, course)
                if re.fullmatch(r"pages/[\w.-]{1,240}|discussion_topics/[1-9]\d{0,17}", path):
                    group, key = path.split("/")
                    if key not in (".", ".."):
                        links.add((group, key))
    for group, key in sorted(links - known):
        if (group, key) in known:
            continue
        page = group == "pages"
        label = "linked page" if page else "linked discussion"
        try:
            data = canvas.get(f"/api/v1/courses/{course}/{group}/{key}")
        except CanvasError as exc:
            errors.append(f"{label} {key}: {exc}")
            if exc.status_code in (401, 429):
                break
            continue
        if (not isinstance(data, dict) or data.get("locked_for_user") is not False
                or data.get("published") is False):
            errors.append(f"{label} {key}: unavailable")
            continue
        if page:
            canonical = data.get("url")
            if not canonical or (group, canonical) in known:
                continue
            known.add((group, canonical))
            sources["pages"].append(data)
        elif str(data.get("id")) == key and not data.get("assignment_id"):
            kind = "announcements" if data.get("is_announcement") else "Discussion"
            sources.setdefault(kind, []).append({k: data.get(k) for k in
                ("id", "title", "message", "html_url", "attachments")})
