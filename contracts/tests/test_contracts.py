"""The shared contract: version, log schema and redaction, geometry, events, thresholds and the catalogue."""

from __future__ import annotations

import io
import json
import logging
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from guard_contracts.catalog import CATALOG, most_severe, spec
from guard_contracts.config import EdgeConfig, FatigueThresholds
from guard_contracts.demo_site import DEMO_SITE, RAMP_BOTTOM, RAMP_TOP
from guard_contracts.enums import AlarmLevel, EventKind, Severity
from guard_contracts.events import EdgeEvent
from guard_contracts.geometry import point_in_polygon, signed_distance, to_latlon, to_local
from guard_contracts.log_throttle import ThrottledLogger
from guard_contracts.logs import MASK, JsonLineFormatter, RedactFilter
from guard_contracts.version import WORKSPACE_ROOT, app_version, package_version


def test_every_component_reports_the_root_package_version() -> None:
    root = json.loads((WORKSPACE_ROOT / "package.json").read_text(encoding="utf-8"))["version"]
    assert app_version() == root == "0.1.0"
    assert package_version(Path("missing.json")) is None


def log_line(message: str, **fields: object) -> dict[str, object]:
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonLineFormatter("central", "production"))
    handler.addFilter(RedactFilter())
    logger = logging.getLogger("contract-test")
    logger.handlers, logger.propagate = [handler], False
    logger.warning(message, extra=fields)
    parsed: dict[str, object] = json.loads(stream.getvalue())
    return parsed


def test_a_log_line_is_one_json_object_with_the_shared_schema() -> None:
    line = log_line("delivery failed", device_id="cab-ht101", attempts=3)
    assert {"ts", "level", "service", "version", "env", "logger", "msg"} <= set(line)
    assert (line["service"], line["version"], line["level"]) == ("central", "0.1.0", "warning")
    assert (line["device_id"], line["attempts"]) == ("cab-ht101", 3)


def test_secrets_and_personal_data_are_redacted_from_fields_and_text() -> None:
    line = log_line(
        "call 081234567890 or mail ops@example.test with Bearer abc.def",
        device_token="t0k3n",
        operator_name="Budi S.",
        headers={"Authorization": "Bearer xyz"},
        zone_name="Ramp R1",
        operator_phone=6281298765432,
        phone_detected=4,
    )
    text = json.dumps(line)
    for secret in ("t0k3n", "Budi", "xyz", "081234567890", "ops@example.test", "abc.def", "6281298765432"):
        assert secret not in text
    assert line["device_token"] == MASK and line["zone_name"] == "Ramp R1"
    assert line["operator_phone"] == MASK and line["phone_detected"] == 4


def test_a_repeating_failure_is_logged_once_per_interval_with_a_count() -> None:
    now = [0.0]
    logger = logging.getLogger("throttle-test")
    records: list[logging.LogRecord] = []
    logger.handlers = [logging.Handler()]
    logger.handlers[0].emit = records.append  # type: ignore[method-assign]
    logger.propagate = False
    throttled = ThrottledLogger(logger, interval_s=60.0, clock=lambda: now[0])
    assert throttled.log(logging.WARNING, "net", "down")
    assert not throttled.log(logging.WARNING, "net", "down")
    now[0] = 61.0
    assert throttled.log(logging.WARNING, "net", "down")
    assert records[-1].__dict__["suppressed"] == 1


def test_site_coordinates_round_trip_and_zones_answer_inside_and_distance() -> None:
    lat, lon = to_latlon(700.0, 380.0, DEMO_SITE.origin_lat, DEMO_SITE.origin_lon)
    x, y = to_local(lat, lon, DEMO_SITE.origin_lat, DEMO_SITE.origin_lon)
    assert (round(x, 6), round(y, 6)) == (700.0, 380.0)
    square = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
    assert point_in_polygon((5.0, 5.0), square) and not point_in_polygon((15.0, 5.0), square)
    assert signed_distance((5.0, 5.0), square) == -5.0 and signed_distance((13.0, 5.0), square) == 3.0
    ramp = DEMO_SITE.zone("ramp-r1")
    assert ramp is not None and ramp.no_stop and ramp.speed_limit_kmh == 20
    middle = ((RAMP_BOTTOM[0] + RAMP_TOP[0]) / 2, (RAMP_BOTTOM[1] + RAMP_TOP[1]) / 2)
    assert point_in_polygon(middle, ramp.polygon)


def test_an_episode_event_needs_an_episode_id_and_an_aware_timestamp() -> None:
    event = {
        "idempotency_key": "cab-ht101:0001",
        "device_id": "cab-ht101",
        "truck_id": "HT-101",
        "sequence": 1,
        "type": "episode_opened",
        "kind": "microsleep",
        "severity": "critical",
        "episode_id": "cab-ht101:ep:1",
        "occurred_at": datetime(2026, 10, 13, tzinfo=UTC).isoformat(),
        "config_version": 1,
        "agent_version": "0.1.0",
    }
    assert EdgeEvent.model_validate(event).kind == EventKind.MICROSLEEP
    with pytest.raises(ValidationError):
        EdgeEvent.model_validate({**event, "episode_id": None})
    with pytest.raises(ValidationError):
        EdgeEvent.model_validate({**event, "occurred_at": "2026-10-13T00:00:00"})
    with pytest.raises(ValidationError):
        EdgeEvent.model_validate({**event, "idempotency_key": "short"})


def test_thresholds_are_bounded_and_internally_consistent() -> None:
    with pytest.raises(ValidationError):
        FatigueThresholds(microsleep_s=0.1)
    with pytest.raises(ValidationError):
        FatigueThresholds(perclos_clear=0.2, perclos_caution=0.15)
    with pytest.raises(ValidationError):
        FatigueThresholds(slow_blink_s=0.6, microsleep_s=0.5)
    assert EdgeConfig(version=0, site=DEMO_SITE).fatigue.microsleep_s == 0.5


def test_the_catalogue_covers_every_kind_and_keeps_alarms_for_what_needs_a_response() -> None:
    assert set(CATALOG) == set(EventKind)
    assert spec(EventKind.MICROSLEEP).severity == Severity.CRITICAL and spec(EventKind.MICROSLEEP).requires_ack
    assert spec(EventKind.MICROSLEEP).cab_level == AlarmLevel.ALARM
    assert not spec(EventKind.HARSH_BRAKING).requires_ack
    assert most_severe([EventKind.PERCLOS_HIGH, EventKind.MICROSLEEP, EventKind.HEAD_NOD]) == EventKind.MICROSLEEP
