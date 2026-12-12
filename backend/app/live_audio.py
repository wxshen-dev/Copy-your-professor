"""16 kHz PCM classroom captions through local Whisper; no raw audio is saved."""

import asyncio
from threading import Lock

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy import select

from app.config import settings
from app.db import SessionLocal
from app.live import SegmentInput, add_final_segment, question_read, segment_read
from app.models import LectureSession, TranscriptSegment
from app.speaker import assign_speaker, extract_speaker


router = APIRouter()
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
            raise HTTPException(409, "Lecture is no longer running")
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


@router.websocket("/ws/lectures/{lecture_id}")
async def lecture_audio(websocket: WebSocket, lecture_id: int) -> None:
    allowed, elapsed_ms, sequence = await asyncio.to_thread(load_audio_session, lecture_id)
    if not allowed:
        await websocket.close(code=1008, reason="Authorized running microphone session required")
        return
    await websocket.accept()
    await websocket.send_json({"type": "ready", "sample_rate": SAMPLE_RATE,
                               "asr_model": settings.local_asr_model, "raw_audio_saved": False})
    buffer = bytearray()
    last_partial_size = 0

    async def finalize(send: bool = True) -> None:
        nonlocal elapsed_ms, sequence, last_partial_size
        if not buffer:
            return
        pcm = bytes(buffer)
        buffer.clear()
        last_partial_size = 0
        length_ms = max(1, round(len(pcm) / BYTES_PER_SECOND * 1000))
        start_ms, end_ms = elapsed_ms, elapsed_ms + length_ms
        elapsed_ms = end_ms
        try:
            transcript = await asyncio.to_thread(transcribe_pcm, pcm)
        except Exception as error:
            if send:
                await websocket.send_json({"type": "asr_error", "message": str(error)[:300]})
            return
        if not transcript:
            if send:
                await websocket.send_json({"type": "silence", "end_ms": end_ms})
            return
        speaker_warning = None
        try:
            embedding = await asyncio.to_thread(extract_speaker, pcm)
        except Exception as error:
            embedding = None
            speaker_warning = f"Speaker detection unavailable: {str(error)[:240]}"
        try:
            event = await asyncio.to_thread(persist_final, lecture_id, sequence, start_ms, end_ms, transcript, embedding)
        except HTTPException as error:
            if send:
                await websocket.send_json({"type": "session_error", "message": str(error.detail)})
            return
        sequence += 1
        if send:
            await websocket.send_json(event)
            if speaker_warning:
                await websocket.send_json({"type": "speaker_error", "message": speaker_warning})

    try:
        while True:
            message = await websocket.receive()
            if message["type"] == "websocket.disconnect":
                break
            if message.get("bytes") is not None:
                pcm = message["bytes"]
                if len(pcm) > MAX_CHUNK_BYTES or len(pcm) % 2:
                    await websocket.send_json({"type": "audio_error", "message": "PCM chunk must be at most two seconds and 16-bit aligned"})
                    continue
                buffer.extend(pcm)
                if len(buffer) > MAX_BUFFER_BYTES:
                    await websocket.send_json({"type": "audio_error", "message": "Audio buffer limit reached; finalizing current segment"})
                    await finalize()
                elif len(buffer) >= BYTES_PER_SECOND * FINAL_SECONDS:
                    await finalize()
                elif len(buffer) >= BYTES_PER_SECOND * 2 and len(buffer) - last_partial_size >= BYTES_PER_SECOND:
                    last_partial_size = len(buffer)
                    try:
                        transcript = await asyncio.to_thread(transcribe_pcm, bytes(buffer))
                        await websocket.send_json({"type": "partial", "text": transcript,
                                                   "start_ms": elapsed_ms,
                                                   "end_ms": elapsed_ms + round(len(buffer) / BYTES_PER_SECOND * 1000)})
                    except Exception as error:
                        await websocket.send_json({"type": "asr_error", "message": str(error)[:300]})
            elif message.get("text") is not None:
                if message["text"] == "flush":
                    await finalize()
                    await websocket.send_json({"type": "flushed"})
                else:
                    await websocket.send_json({"type": "audio_error", "message": "Unknown control message"})
    except WebSocketDisconnect:
        pass
    finally:
        if buffer:
            await finalize(send=False)
