"""Synthetic Phase 0 ASR -> local Ollama check. Never uses private recordings."""

import json
import argparse
from pathlib import Path
from time import perf_counter

import pyttsx3
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio
from ollama import Client
from pydantic import BaseModel


ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / "data" / "qa" / "synthetic_phase0.wav"
MICROPHONE_AUDIO = ROOT / "data" / "qa" / "microphone_phase0.wav"
QUESTION = "What is the difference between reliability and validity in a research study?"
FIXTURE_NOTE = (
    "Synthetic study note (not a professor statement): "
    "Reliability (信度) means consistency of measurement under repeated comparable conditions. "
    "Validity (效度) means the measure actually assesses its intended construct. "
    "A measure can be reliable without being valid."
)


class StructuredAnswer(BaseModel):
    answer_en: str
    explanation_zh: str
    evidence_status: str


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--microphone-audio", action="store_true", help="Use a previously authorized local microphone capture")
    args = parser.parse_args()
    AUDIO.parent.mkdir(parents=True, exist_ok=True)
    if not AUDIO.exists():
        speech = pyttsx3.init()
        speech.setProperty("rate", 150)
        speech.save_to_file(QUESTION, str(AUDIO))
        speech.runAndWait()

    source = MICROPHONE_AUDIO if args.microphone_audio else AUDIO
    if not source.exists():
        raise SystemExit(f"Missing local audio: {source}")
    audio = decode_audio(str(source))
    model = WhisperModel("tiny.en", device="cpu", compute_type="int8")

    partial_start = perf_counter()
    partial_segments, _ = model.transcribe(audio[: 2 * 16000], language="en", beam_size=1, vad_filter=False)
    partial = " ".join(segment.text.strip() for segment in partial_segments)
    partial_seconds = perf_counter() - partial_start

    # Begin the measured response path once the final 4.69 s audio is available.
    start = perf_counter()
    final_segments, _ = model.transcribe(audio, language="en", beam_size=1, vad_filter=False)
    final = " ".join(segment.text.strip() for segment in final_segments)
    asr_final_seconds = perf_counter() - start

    client = Client(host="http://127.0.0.1:11434", timeout=120)
    prompt = (
        f"Use ONLY this labeled fixture note: {FIXTURE_NOTE}\n"
        f"Question: {final}\n"
        "Answer briefly in English; explain in Chinese using the exact Chinese terms in the note. "
        "Set evidence_status to fixture_source. Do not claim a professor said this."
    )
    first_output_seconds = None
    response_parts: list[str] = []
    for chunk in client.generate(
        model="qwen2.5:1.5b",
        prompt=prompt,
        format=StructuredAnswer.model_json_schema(),
        options={"temperature": 0, "num_predict": 180},
        stream=True,
    ):
        if chunk.response:
            if first_output_seconds is None:
                first_output_seconds = perf_counter() - start
            response_parts.append(chunk.response)

    answer = StructuredAnswer.model_validate_json("".join(response_parts))
    print(
        json.dumps(
            {
                "input": (
                    "USB microphone recording of synthetic playback; local only"
                    if args.microphone_audio
                    else "synthetic WAV; no microphone or private course data"
                ),
                "audio_seconds": round(len(audio) / 16000, 2),
                "partial": partial,
                "partial_processing_seconds": round(partial_seconds, 3),
                "final": final,
                "final_asr_seconds": round(asr_final_seconds, 3),
                "first_output_from_final_audio_seconds": round(first_output_seconds, 3),
                "structured_answer_from_final_audio_seconds": round(perf_counter() - start, 3),
                "answer": answer.model_dump(),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
