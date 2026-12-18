from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    database_url: str
    test_database_url: str | None = None
    canvas_base_url: str | None = None
    canvas_token: str | None = None
    cloud_llm_enabled: bool = False
    study_cli_enabled: bool | None = None

    codex_references_enabled: bool | None = None
    local_asr_model: str = "tiny.en"
    speaker_model_path: Path = ROOT / "data/models/3dspeaker_speech_campplus_sv_en_voxceleb_16k.onnx"

    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    @property
    def study_enabled(self) -> bool:
        return self.cloud_llm_enabled if self.study_cli_enabled is None else self.study_cli_enabled

    @property
    def reference_search_enabled(self) -> bool:
        if self.codex_references_enabled is None:
            return self.cloud_llm_enabled
        return self.codex_references_enabled


settings = Settings()

