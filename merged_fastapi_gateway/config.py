from __future__ import annotations

from typing import List, Optional

from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration"""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

    # App metadata
    APP_NAME: str = "Unified Supply Chain API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Downstream services
    SERVICE_1_URL: AnyHttpUrl = "http://localhost:8001"
    SERVICE_2_URL: AnyHttpUrl = "http://localhost:8002"
    SERVICE_3_URL: AnyHttpUrl = "http://localhost:8003"
    SERVICE_TIMEOUT: int = 30

    # Security / auth
    LATENT_ADMIN_TOKEN: Optional[str] = None
    SUPPLY_CHAIN_API_KEY: Optional[str] = None

    # Rate limiting
    ENABLE_RATE_LIMIT: bool = True
    RATE_LIMIT_REQUESTS: int = 120
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    # CORS
    CORS_ORIGINS: List[str] = []
    CORS_CREDENTIALS: bool = True
    CORS_METHODS: List[str] = ["*"]
    CORS_HEADERS: List[str] = ["*"]

    # Logging
    LOG_LEVEL: str = "INFO"
    REQUEST_ID_HEADER: str = "X-Request-ID"

    # Health thresholds
    ALLOWED_HEALTH_DEGRADATION: int = 1

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | List[str]):
        if isinstance(value, list):
            return value
        if not value:
            return []
        cleaned = value.strip()
        if cleaned.startswith("[") and cleaned.endswith("]"):
            cleaned = cleaned.strip("[]")
        return [item.strip().strip('"').strip("'") for item in cleaned.split(",") if item.strip()]

    @field_validator("CORS_METHODS", "CORS_HEADERS", mode="before")
    @classmethod
    def parse_list_fields(cls, value: str | List[str]):
        if isinstance(value, list):
            return value
        if not value:
            return ["*"]
        cleaned = value.strip()
        if cleaned.startswith("[") and cleaned.endswith("]"):
            cleaned = cleaned.strip("[]")
        return [item.strip().strip('"').strip("'") for item in cleaned.split(",") if item.strip()]


settings = Settings()  # type: ignore[arg-type]
