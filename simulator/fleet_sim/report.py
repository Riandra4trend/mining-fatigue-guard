"""Writes the evaluation result into a marked block of a Markdown file (``docs/status.md``)."""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .tally import Tally

START = "<!-- evaluation:start -->"
END = "<!-- evaluation:end -->"
NOT_APPLICABLE = "not applicable"
NOT_MEASURED = "not measured"


@dataclass(frozen=True, slots=True)
class ReportSetup:
    operators: int
    episodes: int
    phone_episodes: int
    normal_minutes: float
    fps: float
    fixed_ear: float


def _quantile(values: list[float], share: float) -> str:
    if not values:
        return NOT_APPLICABLE
    if len(values) == 1:
        return f"{values[0]:.2f} s"
    ordered = sorted(values)
    position = share * (len(ordered) - 1)
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    value = ordered[low] + (ordered[high] - ordered[low]) * (position - low)
    return f"{value:.2f} s"


def _median(values: list[float]) -> str:
    return f"{statistics.median(values):.2f} s" if values else NOT_APPLICABLE


def _rate(count: int, hours: float) -> str:
    return f"{count} ({count / hours:.1f} per hour)" if hours > 0 else str(count)


def _intro(tally: Tally, setup: ReportSetup) -> str:
    ears = tally.open_ears or [0.0]
    measured_on = f"{datetime.now().astimezone():%Y-%m-%d}"
    return (
        f"Synthetic data only. Measured with `npm run evaluate` on {measured_on}: {setup.operators} "
        f"synthetic operators whose calibrated open-eye EAR ranged from {min(ears):.2f} to {max(ears):.2f} (different "
        f"eye openings, camera angles and landmark noise), {setup.episodes} injected microsleeps each (0.6 to 2.5 s of "
        f"closed eyes), {setup.phone_episodes} phone uses each (5 to 10 s, with the synthetic detector missing one "
        f"frame in five), {setup.normal_minutes:.0f} minutes of normal driving each (blinks, slow blinks, mirror "
        f"glances, radio talk, yawns, brief occlusions, a false phone detection in about one frame in 500), at "
        f"{setup.fps:.0f} fps with the default thresholds."
    )


def _rows(tally: Tally, setup: ReportSetup) -> list[str]:
    hours = tally.hours
    return [
        f"| Measure | Calibrated pipeline | Fixed EAR threshold {setup.fixed_ear:.2f}, no calibration |",
        "| --- | --- | --- |",
        f"| Microsleeps detected | {tally.detected} of {tally.episodes} | {tally.fixed_detected} of {tally.episodes} |",
        f"| Detection latency from eye closure, median | {_median(tally.latencies)} | "
        f"{_median(tally.fixed_latencies)} |",
        f"| Detection latency, 95th percentile | {_quantile(tally.latencies, 0.95)} | "
        f"{_quantile(tally.fixed_latencies, 0.95)} |",
        f"| Detection latency, worst case | {_quantile(tally.latencies, 1.0)} | "
        f"{_quantile(tally.fixed_latencies, 1.0)} |",
        f"| Cab alarm latency from eye closure (any alarm cause), median | {_median(tally.cab_latencies)} | "
        f"{NOT_APPLICABLE} |",
        f"| False microsleeps in {hours:.1f} h of normal driving | {_rate(tally.false_microsleeps, hours)} | "
        f"{_rate(tally.fixed_false, hours)} |",
        f"| Phone use detected | {tally.phone_detected} of {tally.phone_episodes} | {NOT_APPLICABLE} |",
        f"| Phone-use alarm delay from the phone coming into view, median | {_median(tally.phone_delays)} | "
        f"{NOT_APPLICABLE} |",
        f"| Phone-use alarm delay, worst case | {_quantile(tally.phone_delays, 1.0)} | {NOT_APPLICABLE} |",
        f"| False phone-use alarms in normal driving | {_rate(tally.false_phone, hours)} | {NOT_APPLICABLE} |",
        f"| Cab alarms in normal driving | {_rate(tally.cab_alarms, hours)} | {NOT_MEASURED} |",
        f"| Control-room alerts needing acknowledgement in normal driving | {_rate(tally.ack_alerts, hours)} | "
        f"{NOT_MEASURED} |",
        f"| Advisories (recorded, no acknowledgement) in normal driving | {_rate(tally.advisories, hours)} | "
        f"{NOT_MEASURED} |",
    ]


def render(tally: Tally, setup: ReportSetup) -> str:
    lines = [
        START,
        "",
        _intro(tally, setup),
        "",
        *_rows(tally, setup),
        "",
        "Latency runs from the moment the synthetic eyelids reach 80 percent closure. The 0.5 s microsleep "
        "definition is part of every latency, so about 0.5 s is the floor and the rest is frame timing. The phone-use "
        "delay is set by the rule itself: a phone in 60 percent of the detector runs over 2 s. These figures say the "
        "logic works as designed on clean synthetic inputs; they say nothing about a real camera, real faces, a real "
        "phone detector or real fatigue.",
        "",
        END,
    ]
    return "\n".join(lines)


def write_report(path: Path, tally: Tally, setup: ReportSetup) -> None:
    block = render(tally, setup)
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if START in text and END in text:
        before, rest = text.split(START, 1)
        _, after = rest.split(END, 1)
        text = before + block + after
    else:
        text = text.rstrip() + "\n\n" + block + "\n"
    path.write_text(text, encoding="utf-8")
