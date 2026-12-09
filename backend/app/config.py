"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings loaded from `.env` and process environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "StyleMate AI"
    app_version: str = "0.1.0"
    app_env: str = "development"
    debug: bool = True
    log_level: str = "INFO"

    cors_origins_raw: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        alias="CORS_ORIGINS",
    )

    # AI & Cloud integrations (activated in subsequent phases)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    firebase_credentials_path: str = ""
    firebase_credentials_json: str = ""
    firebase_storage_bucket: str = ""
    google_cloud_project: str = ""
    google_cloud_location: str = "us-central1"
    enable_virtual_tryon: bool = True
    virtual_tryon_provider: str = "idm-vton"
    idm_vton_space: str = "yisol/IDM-VTON"
    hf_token: str = ""
    virtual_tryon_model: str = "virtual-try-on-001"

    @property
    def cors_origins(self) -> List[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.cors_origins_raw.split(",") if origin.strip()]

    @property
    def gemini_configured(self) -> bool:
        """Return whether a Gemini API key is present."""
        return bool(self.gemini_api_key.strip())

    @property
    def firebase_configured(self) -> bool:
        """Return whether Firebase credentials and storage bucket are configured."""
        has_creds = bool(
            self.firebase_credentials_path.strip() or self.firebase_credentials_json.strip()
        )
        return bool(has_creds and self.firebase_storage_bucket.strip())

    @property
    def virtual_tryon_configured(self) -> bool:
        """Return whether Virtual Try-On is enabled and properly configured."""
        if not self.enable_virtual_tryon:
            return False
        if self.virtual_tryon_provider.strip().lower() == "vertex-ai":
            return bool(self.google_cloud_project.strip())
        return bool(self.idm_vton_space.strip())


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
