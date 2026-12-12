"""16 kHz PCM WebSocket transport and browser audio event framing."""

import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.config import settings
from app.core.errors import UseCaseError
from app.services import live_audio as audio
from app.services.live_audio import SAMPLE_RATE, BYTES_PER_SECOND, MAX_CHUNK_BYTES, FINAL_SECONDS, MAX_BUFFER_BYTES


router = APIRouter()


@router.websocket("/ws/lectures/{lecture_id}")
async def lecture_audio(websocket: WebSocket, lecture_id: int) -> None:
    allowed, elapsed_ms, sequence = await asyncio.to_thread(audio.load_audio_session, lecture_id)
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
            transcript, embedding, speaker_warning = await asyncio.to_thread(audio.transcribe_final_pcm, pcm)
        except Exception as error:
            if send:
                await websocket.send_json({"type": "asr_error", "message": str(error)[:300]})
            return
        if not transcript:
            if send:
                await websocket.send_json({"type": "silence", "end_ms": end_ms})
            return
        try:
            event = await asyncio.to_thread(audio.persist_final, lecture_id, sequence, start_ms, end_ms, transcript, embedding)
        except UseCaseError as error:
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
                        transcript = await asyncio.to_thread(audio.transcribe_pcm, bytes(buffer))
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
