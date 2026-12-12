import shutil

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.db import get_db
from app.canvas_api import router as canvas_router
from app.candidates import router as candidate_router
from app.graph import router as graph_router
from app.lens import router as lens_router
from app.live import router as live_router
from app.live_audio import router as live_audio_router
from app.learning import router as learning_router
from app.models import Course, LocalSetting
from app.config import settings
from app.schemas import (
    CourseCreate,
    CoursePage,
    CourseRead,
    LocalSettingRead,
    ProviderCheckRequest,
    ProviderCheckResult,
)


app = FastAPI(title="Copy Your Professor", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST", "PUT", "PATCH"],
    allow_headers=["Content-Type"],
)
app.include_router(learning_router)
app.include_router(canvas_router)
app.include_router(graph_router)
app.include_router(lens_router)
app.include_router(candidate_router)
app.include_router(live_router)
app.include_router(live_audio_router)


@app.get("/health")
def health(db: Session = Depends(get_db)) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.get("/courses", response_model=CoursePage)
def list_courses(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> CoursePage:
    total = db.scalar(select(func.count(Course.id))) or 0
    rows = db.scalars(
        select(Course).order_by(Course.created_at.desc(), Course.id.desc()).limit(limit).offset(offset)
    ).all()
    return CoursePage(items=[CourseRead.model_validate(row) for row in rows], total=total, limit=limit, offset=offset)


@app.post("/courses", response_model=CourseRead, status_code=201)
def create_course(payload: CourseCreate, db: Session = Depends(get_db)) -> Course:
    if not payload.name.strip():
        raise HTTPException(422, "Course name must not be blank")
    values = payload.model_dump()
    values["name"] = values["name"].strip()
    for field in ("code", "instructor", "term"):
        if values[field] is not None:
            values[field] = values[field].strip() or None
    course = Course(**values)
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


@app.get("/courses/{course_id}", response_model=CourseRead)
def get_course(course_id: int, db: Session = Depends(get_db)) -> Course:
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(404, "Course not found")
    return course


def load_local_settings(db: Session) -> LocalSetting:
    row = db.get(LocalSetting, 1)
    if row is None:
        row = LocalSetting(id=1)
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


@app.get("/settings", response_model=LocalSettingRead)
def read_settings(db: Session = Depends(get_db)) -> LocalSetting:
    return load_local_settings(db)


@app.get("/settings/inference")
def inference_status() -> dict[str, object]:
    return {"cloud_llm_enabled": settings.cloud_llm_enabled,
            "codex_cli_found": shutil.which("codex") is not None,
            "claude_cli_found": shutil.which("claude") is not None,
            "inference_verified": False}


@app.put("/settings", response_model=LocalSettingRead)
def update_settings(payload: LocalSettingRead, db: Session = Depends(get_db)) -> LocalSetting:
    row = load_local_settings(db)
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


@app.post("/settings/providers/test", response_model=ProviderCheckResult)
def check_provider(payload: ProviderCheckRequest) -> ProviderCheckResult:
    if payload.provider == "openai_compatible_api":
        return ProviderCheckResult(provider=payload.provider, executable_found=False, detail="API connection is not configured; no request was sent.")
    executable = "codex" if payload.provider == "codex_cli" else "claude"
    found = shutil.which(executable) is not None
    return ProviderCheckResult(
        provider=payload.provider,
        executable_found=found,
        detail=(f"{executable} executable found; authentication and inference were not tested." if found else f"{executable} executable was not found on PATH."),
    )

