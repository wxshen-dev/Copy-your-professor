"""Conservative labels for browsing. Never infer a completion or a grade from points."""
import re
from urllib.parse import urlsplit

from bs4 import BeautifulSoup


# Match whole instructions. "No separate slide deck" does not waive a report.
NO_UPLOAD = re.compile(
    r"\b(?:you (?:do not|don['\u2019]t) (?:need|have) to (?:submit|upload|turn in) anything"
    r"|no (?:online )?(?:submission|upload) (?:is )?required|nothing to (?:submit|upload|turn in))"
    r"(?=[.!;]|$)", re.I)
REQUIRED = re.compile(
    r"\b(?:submission is (?:mandatory|required)|it is a requirement to get a grade"
    r"|you must submit (?:this|the) (?:report|assignment|essay))\b", re.I)
NO_GRADE = re.compile(
    r"\b(?:(?:this (?:assignment|report|task|exercise)|it) (?:is not|will not be) graded"
    r"|it is not used in calculation of your course grade)\b", re.I)
OPTIONAL = re.compile(r"\b(?:this (?:survey|assignment|exercise) is optional|this optional survey)\b", re.I)


def _topic_reference(doc, body: str, item: dict) -> int | None:
    """A pointer-only page may link the same discussion more than once."""
    topic = item.get("discussion_topic") or {}
    if isinstance(topic.get("id"), int):
        return topic["id"]
    anchors = doc.select("a[href]")
    if not anchors or body != " ".join(" ".join(a.stripped_strings) for a in anchors):
        return None
    origin = urlsplit(item.get("html_url") or "")
    course = re.fullmatch(r"/courses/(\d+)/assignments/\d+/?", origin.path)
    if not course or origin.scheme != "https":
        return None
    ids = set()
    for anchor in anchors:
        try:
            link = urlsplit(anchor["href"])
        except ValueError:
            return None
        if (link.scheme or link.netloc) and (link.scheme, link.netloc) != (origin.scheme, origin.netloc):
            return None
        match = re.fullmatch(rf"/courses/{course[1]}/discussion_topics/([1-9]\d{{0,17}})/?", link.path)
        if not match:
            return None
        ids.add(int(match[1]))
    return ids.pop() if len(ids) == 1 else None


def activity_context(item: dict) -> dict:
    methods = set(item.get("submission_types") or [])
    title = (item.get("name") or "").strip()
    doc = BeautifulSoup(item.get("description") or "", "html.parser")
    body = " ".join(doc.get_text(" ", strip=True).split())
    no_upload, required = NO_UPLOAD.search(body), REQUIRED.search(body)
    optional = OPTIONAL.search(body)
    no_grade = NO_GRADE.search(body)
    rule = None
    # A clause about one method or one group of students cannot waive all submissions.
    condition = re.compile(r"\b(if|unless|except|only|when|otherwise|until|provided that)\b", re.I)
    def conditional(match):
        prefix = re.split(r"[.!?]", body[:match.start()])[-1]
        suffix = re.split(r"[.!?]", body[match.end():])[0]
        return condition.search(prefix) or condition.search(suffix)

    if no_grade and (conditional(no_grade) or re.match(r"\s+(yet|on|for|until|as)\b", body[no_grade.end():], re.I)):
        no_grade = None
    method_specific = (no_upload and "upload" in no_upload.group().lower()
                       and methods - {"online_upload", "none", "not_graded"})
    conditional_rule = any(conditional(m) for m in (no_upload, required, optional) if m)
    if conditional_rule or method_specific or (required and (no_upload or optional)):
        rule = "review"
    elif no_upload:
        rule = "no_upload"
    elif required:
        rule = "required"
    elif optional:
        rule = "optional"

    kind, related = "assignment", None
    if "online_quiz" in methods:
        kind, related = "quiz", item.get("quiz_id")
    else:
        related = _topic_reference(doc, body, item)
        if related or "discussion_topic" in methods:
            kind = "discussion"
        elif rule == "no_upload" and re.search(r"\bappointment\b", body, re.I):
            kind = "appointment"
        elif rule == "no_upload" or (methods and methods <= {"none", "not_graded"}):
            if re.search(r"\breadings?(?: materials?)?\s*$", title, re.I):
                kind = "reading"
            elif re.search(r"\b(class(?: discussion)?|share[- ]out|participation|attendance)\s*$", title, re.I):
                kind = "class"
            elif re.search(r"\b(exercise|before the semester|pre[- ]class|preparation)\b", title, re.I):
                kind = "preparation"
            else:
                kind = "activity"

    # Quote only a short span of visible source text. No generated instructions.
    signals = [m for m in (no_upload, required, optional, no_grade) if m]
    excerpt = None
    if signals:
        start = min(m.start() for m in signals)
        end = max(m.end() for m in signals)
        if rule == "review":
            start = max(body.rfind(char, 0, start) for char in ".!?") + 1
            tail = re.search(r"[.!?]", body[end:])
            end = end + tail.end() if tail else len(body)
        excerpt = body[start:end].strip() if end - start <= 240 else None
        if excerpt and kind == "appointment":
            follow = re.match(r"[.!]\s+[^.!?]{0,120}\bappointment\b[.!]?", body[end:], re.I)
            if follow and len(excerpt + follow.group()) <= 240:
                excerpt += follow.group()
    grading_note = None
    if no_grade:
        grading_note = "excluded" if "calculation" in no_grade.group().lower() else "not_scored"
    elif item.get("omit_from_final_grade"):
        grading_note = "excluded"
    return {
        "activity_kind": kind, "submission_rule": rule, "related_canvas_id": related,
        "grading_type": item.get("grading_type"),
        "grade_recorded": (item.get("submission") or {}).get("workflow_state") == "graded",
        "grading_note": grading_note,
        "instruction_excerpt": excerpt,
    }
