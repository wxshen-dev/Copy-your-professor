"""Interpret only Canvas flags for the requesting student, never grades or draft text."""
from datetime import datetime

from app.services.canvas_activity import activity_context

ONLINE = {"online_upload", "online_text_entry", "online_url", "media_recording",
          "student_annotation", "discussion_topic", "online_quiz", "basic_lti_launch"}


def submission_snapshot(item: dict, checked: datetime) -> dict:
    context = activity_context(item)
    methods = item.get("submission_types") or []
    sub = item.get("submission") or {}
    workflow = sub.get("workflow_state")
    submitted = sub.get("submitted_at")
    not_scored = (context["grading_type"] == "not_graded" or "not_graded" in methods
                  or context["grading_note"] == "not_scored")
    if sub.get("excused"):
        state = "excused"
    elif sub.get("missing") and (submitted or workflow in ("submitted", "pending_review")
                                 or context["submission_rule"] == "optional"):
        state = "check"
    elif submitted or workflow in ("submitted", "pending_review"):
        state = "graded" if workflow == "graded" else "submitted"
    elif context["submission_rule"] == "review":
        state = "check"
    elif context["submission_rule"] == "no_upload":
        state = "check" if sub.get("missing") else "no_online"
    elif methods and set(methods) <= {"none", "not_graded"}:
        state = "check" if context["submission_rule"] == "required" or sub.get("missing") else "no_online"
    elif not ONLINE.intersection(methods):
        state = "check"
    elif sub.get("missing"):
        state = "missing"
    elif workflow == "graded":
        state = "check" if not_scored else "graded_only"
    elif context["submission_rule"] == "optional":
        state = "optional"
    elif item.get("locked_for_user"):
        state = "check"
    elif workflow == "unsubmitted":
        state = "unsubmitted"
    else:
        state = "check"
    return {
        **context,
        "submission_types": methods,
        "submission_state": state,
        "checked_at": checked,
        "submitted_at": datetime.fromisoformat(submitted.replace("Z", "+00:00")) if submitted else None,
        "submission_late": sub.get("late"),
        "submission_locked": item.get("locked_for_user"),
    }
