"""Authorized audio session state, local ASR, and final segment persistence."""

from app.core.errors import UseCaseError

from threading import Lock

from sqlalchemy import select

from app.core.config import settings
from app.persistence.database import SessionLocal
from app.contracts.live import SegmentInput
from app.services.live import add_final_segment, question_read, segment_read
from app.persistence.models import LectureSession, TranscriptSegment
from app.integrations.speaker import assign_speaker, extract_speaker


SAMPLE_RATE = 16_000
BYTES_PER_SECOND = SAMPLE_RATE * 2
MAX_CHUNK_BYTES = BYTES_PER_SECOND * 2
FINAL_SECONDS = 5
MAX_BUFFER_BYTES = BYTES_PER_SECOND * 10
_model = None
_model_guard = Lock()


def load_audio_session(lecture_id: int) -> tuple[bool, int, int]:
    with SessionLocal() as db:
        lecture = db.get(LectureSession, lecture_id)
        allowed = lecture is not None and lecture.origin == "microphone" and lecture.permission_confirmed and lecture.status == "running"
        last = db.scalar(select(TranscriptSegment).where(TranscriptSegment.lecture_id == lecture_id)
                         .order_by(TranscriptSegment.sequence.desc()).limit(1)) if allowed else None
        return allowed, last.end_ms if last else 0, last.sequence + 1 if last else 1


def persist_final(lecture_id: int, sequence: int, start_ms: int, end_ms: int,
                  transcript: str, embedding: list[float] | None = None) -> dict:
    with SessionLocal() as db:
        lecture = db.scalar(select(LectureSession).where(LectureSession.id == lecture_id).with_for_update())
        if lecture is None or lecture.status != "running":
            raise UseCaseError("conflict", "Lecture is no longer running")
        speaker, profiles = assign_speaker(lecture.speaker_profiles, embedding)
        lecture.speaker_profiles = profiles
        row, question = add_final_segment(db, lecture, SegmentInput(
            sequence=sequence, start_ms=start_ms, end_ms=end_ms, text=transcript,
            speaker=speaker), "local_asr")
        return {"type": "final", "segment": segment_read(row),
                "question": question_read(question) if question else None}


def transcribe_pcm(pcm: bytes) -> str:
    """Decode captured English speech locally; this never calls a cloud service."""
    global _model
    import numpy as np
    from faster_whisper import WhisperModel

    if _model is None:
        with _model_guard:
            if _model is None:
                _model = WhisperModel(settings.local_asr_model, device="cpu", compute_type="int8")
    audio = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0
    with _model_guard:
        segments, _ = _model.transcribe(audio, language="en", beam_size=1,
                                        condition_on_previous_text=False, vad_filter=False)
        return " ".join(segment.text.strip() for segment in segments).strip()


def transcribe_final_pcm(pcm: bytes) -> tuple[str, list[float] | None, str | None]:
    """Transcribe a final chunk and estimate an anonymous speaker when possible."""
    transcript = transcribe_pcm(pcm)
    if not transcript:
        return "", None, None
    try:
        return transcript, extract_speaker(pcm), None
    except Exception as error:
        return transcript, None, f"Speaker detection unavailable: {str(error)[:240]}"
