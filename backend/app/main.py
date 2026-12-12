from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.courses import router as course_router
from app.api.errors import use_case_error_response
from app.core.errors import UseCaseError
from app.persistence.database import get_db
from app.api.canvas import router as canvas_router
from app.api.candidates import router as candidate_router
from app.api.graph import router as graph_router
from app.api.lens import router as lens_router
from app.api.live import router as live_router
from app.api.live_audio import router as live_audio_router
from app.api.learning import router as learning_router


app = FastAPI(title="Copy Your Professor", version="0.1.0")
app.add_exception_handler(UseCaseError, use_case_error_response)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST", "PUT", "PATCH"],
    allow_headers=["Content-Type"],
)
app.include_router(course_router)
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
