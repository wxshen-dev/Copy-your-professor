"""Use-case failures independent of the HTTP transport."""

from typing import Literal


ErrorKind = Literal[
    "not_found", "too_large", "unsupported_media", "conflict", "invalid", "forbidden", "unavailable"
]


class UseCaseError(Exception):
    def __init__(self, kind: ErrorKind, detail: object) -> None:
        self.kind = kind
        self.detail = detail
        super().__init__(str(detail))
