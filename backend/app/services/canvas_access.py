"""Canvas access use cases."""

from app.core.config import settings
from app.integrations.canvas_client import CanvasError


def status():
    return {"configured": bool(settings.canvas_base_url and settings.canvas_token), "base_url": settings.canvas_base_url, "real_connection_verified": False}



def test_connection(canvas):
    try:
        courses = canvas.courses()
    except CanvasError as exc:
        raise exc
    return {"connected": True, "accessible_course_count": len(courses), "scope": "student_read_only", "items": [{"id": item.get("id"), "name": item.get("name"), "course_code": item.get("course_code")} for item in courses if isinstance(item.get("id"), int)]}



def courses(canvas):
    try:
        items = canvas.courses()
    except CanvasError as exc:
        raise exc
    return {"items": [{"id": item.get("id"), "name": item.get("name"), "course_code": item.get("course_code")} for item in items if isinstance(item.get("id"), int)]}



def preview(external_id, canvas):
    try:
        modules = canvas.preview_modules(external_id)
    except CanvasError as exc:
        raise exc
    return {"external_course_id": external_id, "modules": modules}
