"""On-demand material reference discovery and explicit file actions."""

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.contracts.references import ReferenceResults, ReferenceStatus, SearchConsent
from app.persistence.database import get_db
from app.services import reference_files, references

router = APIRouter(prefix="/courses/{course_id}/materials/{material_id}")
Database = Annotated[Session, Depends(get_db)]


@router.get("/references")
def get_references(course_id: int, material_id: int, db: Database) -> ReferenceStatus:
    return references.status(db, course_id, material_id)


@router.post("/references")
def find_references(
    course_id: int, material_id: int, consent: SearchConsent, db: Database
) -> ReferenceResults:
    return references.discover(db, course_id, material_id)


@router.get("/references/archive")
def reference_zip(course_id: int, material_id: int, db: Database):
    return StreamingResponse(
        reference_files.archive(db, course_id, material_id),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="References-{material_id}.zip"'},
    )


@router.post("/open-slides", status_code=204)
def open_slides(course_id: int, material_id: int, consent: SearchConsent, db: Database):
    reference_files.open_slides(db, course_id, material_id)
