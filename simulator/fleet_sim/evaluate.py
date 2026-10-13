"""Evaluation on synthetic data: alarm latency from microsleep onset at 15 fps, phone-use delay, and false alarms in
normal driving.

Every number this produces describes the pipeline on the synthetic face model and the synthetic detector, not on
real operators or cameras. The same frames also run through a fixed EAR threshold (0.20, the same 0.5 s rule, no
calibration) for comparison.
"""

from __future__ import annotations

import logging
import statistics
from dataclasses import dataclass
from pathlib import Path

from .eval_runs import FIXED_EAR, FPS, latency_run, normal_run, phone_run
from .operators import FACE_VARIANTS
from .report import ReportSetup, write_report
from .tally import Tally

log = logging.getLogger(__name__)

MIN_PHONE_EPISODES = 3


@dataclass(frozen=True, slots=True)
class EvaluationOptions:
    operators: int
    episodes: int
    normal_minutes: float
    write: Path | None


def run_evaluation(options: EvaluationOptions) -> Tally:
    logging.getLogger("edge_agent").setLevel(logging.WARNING)
    tally = Tally()
    variants = FACE_VARIANTS[: options.operators]
    phone_episodes = max(MIN_PHONE_EPISODES, options.episodes // 2)
    for index, variant in enumerate(variants):
        latency_run(index, variant, options.episodes, tally)
        phone_run(index, variant, phone_episodes, tally)
        normal_run(index, variant, options.normal_minutes, tally)
        log.info("operator evaluated", extra={"operator": index + 1, "of": len(variants)})
    summary = {
        "detected": tally.detected,
        "episodes": tally.episodes,
        "median_s": round(statistics.median(tally.latencies), 3) if tally.latencies else None,
        "phone_detected": tally.phone_detected,
        "phone_episodes": tally.phone_episodes,
        "false_microsleeps": tally.false_microsleeps,
        "false_phone_alarms": tally.false_phone,
        "hours": round(tally.hours, 2),
    }
    log.info("evaluation finished", extra=summary)
    if options.write is not None:
        setup = ReportSetup(len(variants), options.episodes, phone_episodes, options.normal_minutes, FPS, FIXED_EAR)
        write_report(options.write, tally, setup)
    return tally
