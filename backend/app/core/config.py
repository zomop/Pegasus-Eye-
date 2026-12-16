"""Application configuration module.

Handles reading configuration from environment variables
with validation and sensible defaults.
"""

import os
from pathlib import Path
from typing import Optional

from pydantic import Field, validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Application
    app_env: str = Field("development", alias="APP_ENV")
    debug: bool = Field(False, alias="DEBUG")

    # Camera
    camera_width: int = Field(640, alias="CAMERA_WIDTH")
    camera_height: int = Field(480, alias="CAMERA_HEIGHT")
    camera_fps: int = Field(30, alias="CAMERA_FPS")

    # Server
    host: str = Field("0.0.0.0", alias="HOST")
    port: int = Field(8000, alias="PORT")

    # AI Providers
    google_gemini_api_key: Optional[str] = Field(None, alias="GOOGLE_GEMINI_API_KEY")
    groq_api_key: Optional[str] = Field(None, alias="GROQ_API_KEY")
    huggingface_api_key: Optional[str] = Field(None, alias="HUGGINGFACE_API_KEY")

    # Database
    database_url: str = Field("sqlite:///./pegasus_eye.db", alias="DATABASE_URL")

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


settings = Settings()


def get_settings() -> Settings:
    """Return the global settings instance."""
    return settings