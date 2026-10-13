"""One log line schema for every Python service: one JSON object per line on stdout.

Each line carries ``ts``, ``level``, ``service``, ``version``, ``env``, ``logger``, ``msg``, the request id when one
is bound, then every ``extra=`` field. Before a line is formatted, :class:`RedactFilter` masks whole values under
secret or personal keys (tokens, passwords, operator names, phone numbers) and scrubs e-mail addresses, phone numbers
and bearer tokens out of free text. Redaction is a safety net for mistakes, not a licence to log personal data.
"""

from __future__ import annotations

import json
import logging
import re
import sys
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

from .version import app_version

MASK = "***"
REQUEST_ID: ContextVar[str | None] = ContextVar("request_id", default=None)
SECRET_WORDS = frozenset({"password", "secret", "token", "authorization", "cookie", "credential", "apikey", "dsn"})
PERSONAL_WORDS = frozenset({"name", "email", "nik", "address"})
CONTACT_WORDS = frozenset({"phone", "mobile", "msisdn", "whatsapp"})
NUMBER_WORDS = frozenset({"number", "no", "nr"})
NAME_SAFE_KEYS = frozenset({"logger", "service", "zone_name", "kind_name", "event_name", "env"})
LEVELS = {"debug": logging.DEBUG, "info": logging.INFO, "warn": logging.WARNING, "warning": logging.WARNING}
LEVELS_EXTRA = {"error": logging.ERROR, "critical": logging.CRITICAL}
PRODUCTION_ENV = "production"

_RECORD_ATTRS = frozenset(logging.LogRecord("", logging.INFO, "", 0, "", None, None).__dict__) | {
    "message",
    "asctime",
    "color_message",
}
_KEY_WORDS = re.compile(r"[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE = re.compile(r"(?<!\d)(?:\+62|62|0)8\d{7,11}(?!\d)")
_BEARER = re.compile(r"(?i)bearer\s+[\w.~+/=-]+")


def is_sensitive_key(key: object) -> bool:
    """``device_token``, ``Authorization``, ``operator_name``, ``phone``, ``operator_phone``, ``phone_number``: yes.
    ``zone_name``, ``tokens_used`` and phone-use detector figures such as ``phone_detected``: no."""
    if not isinstance(key, str) or key in NAME_SAFE_KEYS:
        return False
    words = [word.lower() for word in _KEY_WORDS.findall(key)]
    if any(word in SECRET_WORDS or word in PERSONAL_WORDS for word in words):
        return True
    contacts = [index for index, word in enumerate(words) if word in CONTACT_WORDS]
    return any(all(word in NUMBER_WORDS for word in words[index + 1 :]) for index in contacts)


def scrub_text(text: str) -> str:
    text = _BEARER.sub(f"Bearer {MASK}", text)
    text = _EMAIL.sub(MASK, text)
    return _PHONE.sub(MASK, text)


def scrub_value(value: Any, key: object = None) -> Any:
    if value is None or isinstance(value, bool | int | float):
        return MASK if is_sensitive_key(key) and value is not None else value
    if is_sensitive_key(key):
        return MASK
    if isinstance(value, str):
        return scrub_text(value)
    if isinstance(value, dict):
        return {k: scrub_value(v, k) for k, v in value.items()}
    if isinstance(value, list | tuple | set | frozenset):
        return [scrub_value(v) for v in value]
    return scrub_text(str(value))


def record_extras(record: logging.LogRecord) -> dict[str, Any]:
    return {k: v for k, v in record.__dict__.items() if k not in _RECORD_ATTRS and not k.startswith("_")}


class RedactFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except (TypeError, ValueError):
            message = str(record.msg)
        record.msg = scrub_text(message)
        record.args = None
        for key, value in record_extras(record).items():
            record.__dict__[key] = scrub_value(value, key)
        return True


class JsonLineFormatter(logging.Formatter):
    def __init__(self, service: str, env: str) -> None:
        super().__init__()
        self._fields = {"service": service, "version": app_version(), "env": env}

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, tz=UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname.lower(),
            **self._fields,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        request_id = REQUEST_ID.get()
        if request_id:
            payload["request_id"] = request_id
        for key, value in record_extras(record).items():
            payload.setdefault(key, value)
        if record.exc_info:
            payload["exc"] = scrub_text(self.formatException(record.exc_info))
        return json.dumps(payload, default=str, ensure_ascii=False)


def parse_level(value: str | None, env: str) -> int:
    if value is None or not value.strip():
        return logging.INFO if env == PRODUCTION_ENV else logging.DEBUG
    level = {**LEVELS, **LEVELS_EXTRA}.get(value.strip().lower())
    if level is None:
        raise ValueError("LOG_LEVEL must be one of debug, info, warn, error or critical")
    return level


def configure_logging(service: str, env: str = "development", level: str | None = None) -> None:
    """Route the root logger to stdout as JSON lines for ``service``; safe to call more than once."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonLineFormatter(service, env))
    handler.addFilter(RedactFilter())
    root = logging.getLogger()
    for existing in list(root.handlers):
        root.removeHandler(existing)
    root.addHandler(handler)
    root.setLevel(parse_level(level, env))
    for noisy in ("httpx", "httpcore", "uvicorn.access"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
