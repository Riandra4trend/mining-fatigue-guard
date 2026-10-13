"""Central settings from ``CENTRAL_*`` environment variables (see ``.env.example``)."""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class CentralSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CENTRAL_", extra="ignore")

    database_url: str = "sqlite:///data/central.db"
    host: str = "127.0.0.1"
    port: int = Field(8000, ge=1, le=65535)
    cors_origins: str = "http://localhost:5173,http://localhost:4173"
    late_event_seconds: float = Field(60.0, gt=0)
    online_seconds: float = Field(30.0, gt=0)
    delayed_seconds: float = Field(120.0, gt=0)
    snapshot_retention_days: int = Field(7, ge=1, le=365)
    event_retention_days: int = Field(180, ge=7, le=3650)
    demo_supervisor_token: str = "demo-supervisor-ana"
    demo_device_token_prefix: str = "demo-device"
    app_env: str = Field("development", validation_alias="APP_ENV")
    log_level: str | None = Field(None, validation_alias="LOG_LEVEL")

    def cors_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]
