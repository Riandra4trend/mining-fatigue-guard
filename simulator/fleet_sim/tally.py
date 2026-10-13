"""What the synthetic evaluation counts and measures."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Tally:
    detected: int = 0
    fixed_detected: int = 0
    episodes: int = 0
    latencies: list[float] = field(default_factory=list)
    cab_latencies: list[float] = field(default_factory=list)
    fixed_latencies: list[float] = field(default_factory=list)
    hours: float = 0.0
    false_microsleeps: int = 0
    cab_alarms: int = 0
    ack_alerts: int = 0
    advisories: int = 0
    fixed_false: int = 0
    false_phone: int = 0
    open_ears: list[float] = field(default_factory=list)
    phone_episodes: int = 0
    phone_detected: int = 0
    phone_delays: list[float] = field(default_factory=list)
