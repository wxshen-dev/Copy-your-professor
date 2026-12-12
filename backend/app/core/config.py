from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    database_url: str
    test_database_url: str | None = None
    canvas_base_url: str | None = None
    canvas_token: str | None = None
    cloud_llm_enabled: bool = False
    local_asr_model: str = "tiny.en"
    speaker_model_path: Path = ROOT / "data/models/3dspeaker_speech_campplus_sv_en_voxceleb_16k.onnx"

    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")


settings = Settings()

