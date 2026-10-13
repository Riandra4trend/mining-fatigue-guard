"""Agent settings from ``EDGE_*`` environment variables (see ``.env.example``).

The device token is a secret string, so it never appears in a log line or a repr.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path

from pydantic import BaseModel, Field, SecretStr

from .alarm.output import OutputKind
from .model_files import FACE_LANDMARKER, OBJECT_DETECTOR

ENV_PREFIX = "EDGE_"


class EdgeSettings(BaseModel):
    """The snapshot policy is not a cab setting: it comes from the site configuration central serves."""

    device_id: str = Field("cab-ht101", min_length=1, max_length=40)
    truck_id: str = Field("HT-101", min_length=1, max_length=40)
    operator_id: str | None = "OP-001"
    device_token: SecretStr = SecretStr("")
    central_url: str = "http://127.0.0.1:8000"
    data_dir: Path = Path("data") / "edge"
    health_port: int = Field(8081, ge=0, le=65535)
    alarm_output: OutputKind = OutputKind.TERMINAL
    model_path: Path = FACE_LANDMARKER
    detector_path: Path = OBJECT_DETECTOR
    app_env: str = "development"
    log_level: str | None = None

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> EdgeSettings:
        source = os.environ if environ is None else environ
        values: dict[str, str] = {}
        for name in cls.model_fields:
            key = ENV_PREFIX + name.upper()
            if key in source and source[key] != "":
                values[name] = source[key]
        for shared in ("app_env", "log_level"):
            if shared.upper() in source and source[shared.upper()] != "":
                values[shared] = source[shared.upper()]
        return cls.model_validate(values)

    def outbox_path(self) -> Path:
        return self.data_dir / f"{self.device_id}.db"

    def config_cache(self) -> Path:
        return self.data_dir / f"{self.device_id}.config.json"
