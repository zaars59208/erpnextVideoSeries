"""Runtime configuration, read only from environment variables / a local .env file.

Secrets are typed as ``SecretStr`` so they never appear in logs or reprs.
In GitHub Actions every value here comes from repository Secrets or Variables.
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class LLMProvider(StrEnum):
    GROQ = "groq"  # free plan; see src/evf/generate/llm.py


class TTSProvider(StrEnum):
    AZURE = "azure"  # ur-PK neural voices
    ELEVENLABS = "elevenlabs"
    NONE = "none"  # human narration only (Mode B)


class StorageBackendName(StrEnum):
    LOCAL = "local"
    R2 = "r2"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="EVF_", env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # --- Paths -----------------------------------------------------------
    content_dir: Path = REPO_ROOT / "content"
    build_dir: Path = REPO_ROOT / "build"

    # --- Video -----------------------------------------------------------
    fps: int = Field(30, ge=24, le=60)
    width: int = 1920
    height: int = 1080

    # --- LLM (Phase 5) ---------------------------------------------------
    llm_provider: LLMProvider = LLMProvider.GROQ
    llm_model: str = "openai/gpt-oss-120b"
    llm_tpm_limit: int = Field(8_000, ge=1_000)  # Groq free plan: tokens per minute
    groq_api_key: SecretStr | None = Field(None, validation_alias="GROQ_API_KEY")

    # --- TTS (Phase 6) ---------------------------------------------------
    tts_provider: TTSProvider = TTSProvider.AZURE
    tts_voice: str = "ur-PK-UzmaNeural"
    azure_speech_key: SecretStr | None = None
    azure_speech_region: str | None = None
    elevenlabs_api_key: SecretStr | None = None

    # --- Storage (Phase 7) -----------------------------------------------
    storage_backend: StorageBackendName = StorageBackendName.LOCAL
    storage_prefix: str = "erpnext-urdu"
    r2_account_id: str | None = None
    r2_bucket: str | None = None
    r2_access_key_id: SecretStr | None = None
    r2_secret_access_key: SecretStr | None = None

    # --- Logging ---------------------------------------------------------
    log_level: str = "INFO"
    log_json: bool = False  # set EVF_LOG_JSON=true in CI for machine-readable logs


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
