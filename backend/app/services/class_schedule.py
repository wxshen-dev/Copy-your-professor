"""Combine dated local source records and reviewed schedules before applying notices."""
import re
from collections import defaultdict
from datetime import date, datetime, time, timedelta

from app.core.config import settings
from app.services.class_context import match_module
from app.persistence.class_context import schedule_query, notices_query, plans_query, modules_query

_MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"
_CLOCKS = re.compile(r"(\d{1,2}:\d{2})\s*([ap])\.?m\.?\s*[-–—]\s*(\d{1,2}:\d{2})\s*([ap])\.?m\.?", re.I)
_WEEKDAY = re.compile(r"\b(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)s?\b", re.I)
_DATE = re.compile(rf"^({_MONTH})\s+(\d{{1,2}}),?\s+(20\d\d)\b", re.I)
_WEEK = re.compile(rf"^(?:(\d{{1,2}})\s+({_MONTH})\s+(\d{{1,2}})|(\d{{1,2}})/(\d{{1,2}})\s+(\d{{1,2}}))\b", re.I)
_SKIP = re.compile(r"\b(?:no class|holidays?|break|exam(?:ination)?|midterm|quiz|office hours?|cancel[le]+d)\b", re.I)


def _time_range(line):
    clock = _CLOCKS.search(line)
    if clock and not _SKIP.search(line):
        try:
            start, end = [datetime.strptime(clock[i] + clock[i + 1] + "m", "%I:%M%p").time()
                          for i in (1, 3)]
            if start < end:
                return start, end
        except ValueError:
            pass
    return None


def _month(name):
    return datetime.strptime(name[:3], "%b").month


def meetings(text, term):
    # PDF extraction can wrap a schedule cell across a newline.
    text = re.sub(rf"({_MONTH})[ \t]*\n\s*(\d{{1,2}})\b", r"\1 \2", text, flags=re.I)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    years = set(re.findall(r"20\d{2}", term))
    weekly = set()
    for line in lines:
        day = _WEEKDAY.search(line)
        interval = _time_range(line)
        if day and interval and re.search(r"(?:class|meeting|course|lecture|schedule)", line, re.I):
            weekly.add((day[1].lower(), interval))
    session = None
    for index, line in enumerate(lines):
        heading = re.match(r"(?:Session|Week|Module)\s+(\d+)\b", line, re.I)
        if heading:
            session = int(heading[1]) if not _SKIP.search(line) else None
            continue
        explicit = _DATE.match(line)
        row = _WEEK.match(line)
        try:
            if row and index + 1 < len(lines) and re.match(
                    r"^(?:thanksgiving break|no class|holiday|spring break|midterm exam|final exam)", lines[index+1], re.I):
                continue
            if explicit and session and (interval := _time_range(line)):
                when = date(int(explicit[3]), _month(explicit[1]), int(explicit[2]))
                number, session = session, None
            elif row and len(weekly) == 1 and len(years) == 1 and not _SKIP.search(line):
                weekday, interval = next(iter(weekly))
                when = date(int(next(iter(years))), _month(row[2]) if row[2] else int(row[4]),
                            int(row[3] or row[5]))
                number = int(row[1] or row[6])
                if when.strftime("%A").lower() != weekday:
                    continue
            else:
                continue
        except ValueError:
            continue
        yield when, interval[0], interval[1], number


def resolve_notice(slot, notices):
    cid, day, start, end, number = slot
    changes = set()
    for title, source, body in notices:
        # Relative cancellations need a date anchor. Suppress an uncertain class instead of
        # assigning an invented end time or predicting a replacement from deadlines.
        if re.search(r"\b(?:no class|cancell?ed)\b", title, re.I):
            dates = [(int(a), int(b)) for a, b in re.findall(r"\b(\d{1,2})/(\d{1,2})\b", title)]
            dates += [(_month(a), int(b)) for a, b in re.findall(rf"\b({_MONTH})\s+(\d{{1,2}})\b", title, re.I)]
            if dates == [(day.month, day.day)]:
                return None
        anchor = re.search(rf"\b({_MONTH})\s+(\d{{1,2}})\b", body, re.I)
        if not anchor:
            continue
        try:
            target = date(day.year, _month(anchor[1]), int(anchor[2]))
        except ValueError:
            continue
        if re.search("no class next week", title, re.I):
            if (day - timedelta(days=day.weekday())) == (target - timedelta(days=target.weekday()) + timedelta(days=7)):
                return None
        if not re.search(rf"\b(?:session|lecture|week)\s*#?\s*0*{number}\b", title, re.I):
            continue
        if re.search(r"\b(?:no class|cancell?ed)\b", title, re.I):
            return None
        interval = _time_range(body)
        named = re.search(rf"\b({_MONTH})\s+(\d{{1,2}})\b", title, re.I)
        if (interval and named and _month(named[1]) == target.month and int(named[2]) == target.day
                and abs((day - target).days) <= 14):
            changes.add((cid, target, *interval, number, source, "announcement"))
    if len(changes) > 1:
        return None
    return next(iter(changes), slot + (None, "syllabus"))


def schedule(course_ids, db):
    documents = defaultdict(list)
    canvas = {}
    base = (settings.canvas_base_url or "").rstrip("/")
    plans = {}
    for cid, plan, external in db.execute(plans_query(course_ids)):
        if external and base.startswith("https://"):
            canvas[cid] = f"{base}/courses/{external}"
        if plan:
            plans[cid] = plan
    for row in db.execute(schedule_query(course_ids)):
        documents[(row.course_id, row.document, row.code, row.term, row.document_title)].append(row.body)
    notices = defaultdict(list)
    for course_id, title, source, text in db.execute(notices_query(course_ids)):
        notices[course_id].append((title, source, text))
    slots = {}
    def add(key, doc, origin):
        changed = resolve_notice(key, notices[key[0]])
        if changed:
            slots.setdefault(changed[:5], (changed[5] or doc, "announcement" if changed[5] else origin))

    for cid, plan in plans.items():
        for row in plan:
            add((cid, date.fromisoformat(row["day"]), time.fromisoformat(row["start"]),
                 time.fromisoformat(row["end"]) if row["end"] else None, row["number"]), row["source_id"], "reviewed")
    for (cid, doc, code, term, title), pages in documents.items():
        if cid in plans:
            continue
        for day, start, end, number in meetings("\n".join(pages), f"{code} {term}"):
            add((cid, day, start, end, number), doc, "syllabus" if "syllabus" in title.lower() else "course_material")
    modules = defaultdict(list)
    names = {}
    for row in db.execute(modules_query(course_ids)):
        modules[row.course_id].append(row)
        names[row.id] = row.title
    result = []
    for key, (doc, source) in sorted(slots.items(), key=lambda pair: pair[0][:3]):
        cid, day, start, end, number = key
        midnight = datetime.combine(day, time.min).astimezone()
        module = match_module(modules[cid], midnight, number)
        result.append(dict(course_id=cid, start=datetime.combine(day, start),
                           end=datetime.combine(day, end) if end else None, number=number,
                           module_id=module, module_title=names.get(module), source_id=doc, source=source,
                           canvas_url=canvas.get(cid)))
    return {"slots": result}
