"""Build portable assignment instructions from saved Canvas content, never from model output."""

import re
from html import escape
from urllib.parse import quote, urljoin, urlsplit

from bs4 import BeautifulSoup

from app.services.canvas_links import course_path

_GRADING = re.compile(
    r"^(?:grading(?: criteria| rubric)?|evaluation(?: criteria)?|rubric|assessment criteria|"
    r"marking criteria|scoring rubric|评分标准|评分细则)\s*(?:[:：]|$)",
    re.IGNORECASE,
)


def document(raw: bytes):
    soup = BeautifulSoup(raw.decode("utf-8-sig"), "html.parser")
    for tag in soup(["script", "style", "iframe", "object", "template", "head"]):
        tag.decompose()
    for img in soup.find_all("img"):
        img.replace_with(img.get("alt") or "")
    return soup


def readable(soup) -> str:
    """Preserve list order, paragraph breaks and table cells without repeating descendants."""
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for group in soup.find_all(["ol", "ul"]):
        start = str(group.get("start", 1))
        for i, li in enumerate(
            group.find_all("li", recursive=False), int(start) if start.isdigit() and len(start) < 6 else 1
        ):
            li.insert(0, f"{i}. " if group.name == "ol" else "• ")
    for cell in soup.find_all(["td", "th"]):
        cell.insert_after(" | ")
    for node in soup.find_all(
        ["p", "h1", "h2", "h3", "h4", "h5", "h6", "div", "li", "tr", "blockquote", "section", "ul", "ol"]
    ):
        if node.parent.name != "li":
            node.insert_before("\n")
        node.insert_after("\n")
    lines = [" ".join(line.split()) for line in soup.get_text().splitlines()]
    text = "\n".join(line for line in lines if line)
    text = re.sub(r"(?m)^(\d+\.|•)\n", r"\1 ", text)
    return re.sub(r"(https?://[^\s?]+)\?\S+", r"\1", text)


def destinations(soup, task):
    """Keep public links and direct references in this course. Discard signed query strings."""
    local = {f"files/{fid}": f"Canvas file {fid}" for fid in task.file_ids or []}
    public = []
    base = task.html_url or ""
    course = re.match(r"/courses/(\d+)/", urlsplit(base).path)
    for tag in soup.find_all("a", href=True):
        try:
            url = urlsplit(urljoin(base, tag["href"]))
        except ValueError:
            continue
        if url.scheme != "https" or not url.hostname or url.username or url.password:
            continue
        label = tag.get_text(" ", strip=True) or "Linked material"
        clean = url._replace(query="", fragment="").geturl()
        if url.query and "?" in label:
            tag.string = clean
        if course and url.netloc == urlsplit(base).netloc:
            path = course_path(clean, base, int(course[1]))
            path = re.sub(r"^(files/\d+)/(download|preview)$", r"\1", path)
            if re.fullmatch(r"(files|pages|assignments|discussion_topics)/[\w.-]+", path) and clean != base:
                local[path] = label.split("?")[0]
                continue
            if not path and not url.path.startswith("/media_attachments_iframe/"):
                continue
        if not url.query and clean not in public and not url.hostname.endswith("zoom.us"):
            public.append(clean)
    return local, public


def _points(value):
    return f" ({value:g} pts)" if isinstance(value, (float, int)) else ""


def rubric(task, instructions):
    lines = instructions.splitlines()
    sections = []
    for i, line in enumerate(lines):
        if _GRADING.match(line):
            sections.append("From the assignment instructions\n" + "\n".join(lines[i:]))
            break
    if task.canvas_rubric:
        sections.append("Canvas rubric")
        for i, c in enumerate(task.canvas_rubric, 1):
            title = f"{i}. {c.get('description') or 'Criterion'}" + _points(c.get("points"))
            parts = [title, c.get("long_description")]
            for rating in c.get("ratings") or []:
                label = str(rating.get("description") or "") + _points(rating.get("points"))
                if rating.get("long_description"):
                    label += " — " + rating["long_description"]
                parts.append("  • " + label)
            sections.append("\n".join(filter(None, parts)))
    if task.rubric_text:
        sections.append("Locally recorded rubric\n" + task.rubric_text)
    return "\n\n".join(sections)


def assignment(task, body):
    lines = [task.title]
    if task.due_at:
        lines.append("Due " + task.due_at.astimezone().strftime("%Y-%m-%d %H:%M %z"))
    if task.points_possible is not None:
        lines.append(f"Points possible · {task.points_possible:g}")
    if task.submission_types:
        lines.append("Canvas submission · " + ", ".join(t.replace("_", " ") for t in task.submission_types))
    if task.html_url:
        lines.append(task.html_url.split("?")[0])
    return "\n".join(lines) + "\n\n" + body


def index_html(title, instructions, grading, files, links, missing):
    """Only generated markup with escaped text. No Canvas HTML, scripts or remote media."""
    instructions = instructions.removeprefix(title + "\n")
    if grading.startswith("From the assignment instructions\n"):
        embedded = grading.split("\n", 1)[1].split("\n\n", 1)[0]
        instructions = instructions.removesuffix(embedded).rstrip()
        grading = grading.removeprefix("From the assignment instructions\n")
    result = [
        """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>CourseLens · Assignment</title>
<style>
body{margin:3rem auto;max-width:50rem;padding:0 5%;font:16px/1.6 system-ui;color:#20302c;background:#fffcf7;overflow-wrap:anywhere}
h1,h2{line-height:1.3}h2{margin-top:2rem;border-top:1px solid #d8ddd5;padding-top:1rem}
a,b{color:#215c49}nav{display:flex;flex-wrap:wrap;gap:1rem}p{white-space:pre-wrap}small{color:#485b54}
</style><body><b>CourseLens</b>""",
        "<h1>" + escape(title) + "</h1>",
        '<nav><a href="#instructions">Instructions</a><a href="#rubric">Rubric</a><a href="#files">Materials</a></nav>',
    ]
    if missing:
        result.append("<h2>Not included</h2>" + "".join("<p>" + escape(x) + "</p>" for x in missing))
    result.append('<h2 id="instructions">Instructions</h2><p>' + escape(instructions) + "</p>")
    result.append('<h2 id="rubric">Rubric</h2><p>' + escape(grading) + "</p>")
    result.append('<h2 id="files">Materials</h2>')
    if not files:
        result.append("<p>No local files in this package.</p>")
    for name, label, detail in files:
        result.append(
            f'<p><a href="{quote(name)}">{escape(label)}</a><br><small>{escape(detail)}</small></p>'
        )
    if links:
        result.append("<h2>Online links</h2>")
        for link in links:
            result.append(f'<p><a rel="noreferrer" href="{escape(link)}">{escape(link)}</a></p>')
    return "\n".join(result) + "</body></html>"
