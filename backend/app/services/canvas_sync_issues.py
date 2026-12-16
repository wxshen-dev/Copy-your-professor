"""Interpret the existing SyncRun log without changing its diagnostic history."""

from collections import Counter
from dataclasses import dataclass, field
import re


@dataclass
class SyncIssues:
    unavailable_lists: list[str] = field(default_factory=list)
    unavailable_paths: set[str] = field(default_factory=set)
    failed_reads: Counter[str] = field(default_factory=Counter)
    sync_failed: bool = False


_LINKS = {
    "linked page": ("pages", "page"),
    "linked discussion": ("discussion_topics", "discussion"),
    "inline image": ("files", "image"),
    "linked file": ("files", "file"),
    "file": ("files", "file"),
}


def sync_issues(error: str | None) -> SyncIssues:
    result = SyncIssues()
    for message in error.split("; ") if error else ():
        source, _, reason = message.partition(": ")
        unavailable = bool(re.fullmatch(r"Canvas (?:file download )?returned HTTP (?:403|404|410)", reason))
        if source in ("pages", "files", "quizzes") and unavailable:
            result.unavailable_lists.append(source)
            continue

        prefix, _, key = source.rpartition(" ")
        target = _LINKS.get(prefix)
        result.failed_reads[target[1] if target else "page" if source == "module page" else "item"] += 1
        if target and key and (unavailable or reason in (
            "unavailable", "Canvas did not grant access to this file.", "Image is restricted.",
        )):
            result.unavailable_paths.add(f"{target[0]}/{key}")
        elif not (source == "module page" and unavailable):
            # Unknown failures, authentication, rate limits and interrupted transfers need attention.
            result.sync_failed = True
    return result
