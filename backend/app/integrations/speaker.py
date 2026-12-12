"""Anonymous, local speaker embeddings for finalized classroom speech."""

from threading import Lock

import numpy as np

from app.core.config import settings

SAMPLE_RATE = 16_000
MIN_SPEECH_SECONDS = 2.0
MATCH_THRESHOLD = 0.65
# A borderline match is not enough to name an existing voice or create a new one.
NOVEL_THRESHOLD = 0.42
MIXED_THRESHOLD = 0.55
MAX_SPEAKERS = 12
MAX_EXEMPLARS = 4
_extractor = None
_extractor_guard = Lock()


def _embedding(audio: np.ndarray) -> list[float] | None:
    if len(audio) < SAMPLE_RATE * MIN_SPEECH_SECONDS:
        return None
    if float(np.sqrt(np.mean(audio * audio))) < 0.008:
        return None
    global _extractor
    with _extractor_guard:
        if _extractor is None:
            if not settings.speaker_model_path.is_file():
                raise RuntimeError("Local speaker model is missing; run qa/download_speaker_model.py")
            import sherpa_onnx
            config = sherpa_onnx.SpeakerEmbeddingExtractorConfig(
                model=str(settings.speaker_model_path), num_threads=2, provider="cpu")
            _extractor = sherpa_onnx.SpeakerEmbeddingExtractor(config)
        stream = _extractor.create_stream()
        stream.accept_waveform(sample_rate=SAMPLE_RATE, waveform=audio)
        stream.input_finished()
        if not _extractor.is_ready(stream):
            return None
        values = np.asarray(_extractor.compute(stream), dtype=np.float32)
    length = float(np.linalg.norm(values))
    return (values / length).tolist() if length > 0 else None


def extract_speaker(pcm: bytes) -> list[float] | None:
    """Return one voiceprint only if the chunk appears to contain one speaker."""
    audio = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0
    if len(audio) < SAMPLE_RATE * MIN_SPEECH_SECONDS:
        return None
    if len(audio) >= SAMPLE_RATE * 4:
        middle = len(audio) // 2
        first, second = _embedding(audio[:middle]), _embedding(audio[middle:])
        if first is not None and second is not None:
            if float(np.dot(first, second)) < MIXED_THRESHOLD:
                return None
            return _embedding(audio)
        return first or second
    return _embedding(audio)


def assign_speaker(profiles: list[dict], embedding: list[float] | None) -> tuple[str | None, list[dict]]:
    """Cluster only within this lecture; ordinals have no person or role meaning."""
    if embedding is None:
        return None, profiles
    if profiles:
        scores = [max(float(np.dot(embedding, sample)) for sample in
                      [row["embedding"], *row.get("exemplars", [])]) for row in profiles]
        best = int(np.argmax(scores))
        if scores[best] >= MATCH_THRESHOLD:
            updated = [dict(row) for row in profiles]
            row = updated[best]
            count = int(row["count"])
            exemplars = row.get("exemplars", [row["embedding"]])
            row["exemplars"] = [exemplars[0], *exemplars[1:][-(MAX_EXEMPLARS - 2):], embedding]
            centroid = np.asarray(row["embedding"], dtype=np.float32)
            centroid = centroid * count + np.asarray(embedding, dtype=np.float32)
            centroid /= np.linalg.norm(centroid)
            row["embedding"] = centroid.tolist()
            row["count"] = count + 1
            return f"Speaker {row['number']}", updated
        if scores[best] >= NOVEL_THRESHOLD:
            return None, profiles
    if len(profiles) >= MAX_SPEAKERS:
        return None, profiles
    number = max((int(row["number"]) for row in profiles), default=0) + 1
    return f"Speaker {number}", [*profiles, {
        "number": number, "embedding": embedding, "exemplars": [embedding], "count": 1}]
