"""``python -m fleet_sim demo | run | evaluate``."""

from __future__ import annotations

import argparse
import logging
import sys
import threading
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import httpx

from central_api.settings import CentralSettings
from guard_contracts.config import EdgeConfig
from guard_contracts.demo_fleet import demo_device_token
from guard_contracts.logs import configure_logging

from .clock import SimClock
from .demo import LIVE, DemoOptions, run_demo
from .evaluate import EvaluationOptions, run_evaluation
from .fleet import Fleet
from .scenario import demo_plans
from .truck import SimTruck

log = logging.getLogger("fleet_sim")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="fleet_sim", description="Synthetic haul-truck fleet")
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="central API, a backfilled shift and a live fleet in one process")
    demo.add_argument("--port", type=int, default=8000)
    demo.add_argument("--trucks", type=int, default=10)
    demo.add_argument("--backfill-minutes", type=float, default=120.0)
    demo.add_argument("--live-minutes", type=float, default=240.0)
    demo.add_argument("--database", type=Path, default=Path("data") / "demo" / "central.db")
    demo.add_argument("--fps", type=float, default=15.0)
    demo.add_argument("--keep", action="store_true", help="keep the existing demo database")
    run = commands.add_parser("run", help="a live fleet against a running central API")
    run.add_argument("--central-url", default="http://127.0.0.1:8000")
    run.add_argument("--trucks", type=int, default=10)
    run.add_argument("--minutes", type=float, default=60.0)
    evaluate = commands.add_parser("evaluate", help="alarm latency and false alarms on synthetic data")
    evaluate.add_argument("--operators", type=int, default=8)
    evaluate.add_argument("--episodes", type=int, default=15, help="microsleeps per operator")
    evaluate.add_argument("--normal-minutes", type=float, default=60.0, help="normal driving per operator")
    evaluate.add_argument("--write", type=Path, help="update the evaluation block of this Markdown file")
    return parser


def _run_live(args: argparse.Namespace, stop: threading.Event) -> None:
    settings = CentralSettings()
    clock = SimClock(datetime.now(UTC))
    plans = demo_plans(args.trucks, 0.0)
    token = demo_device_token(settings.demo_device_token_prefix, plans[0].truck.device_id)
    with httpx.Client(base_url=args.central_url) as probe:
        config = EdgeConfig.model_validate(
            probe.get("/api/v1/edge/config", headers={"Authorization": f"Bearer {token}"}).json()
        )
    trucks = [
        SimTruck(
            plan,
            config,
            clock,
            args.minutes * 60.0 + 600.0,
            httpx.HTTPTransport(),
            args.central_url,
            demo_device_token(settings.demo_device_token_prefix, plan.truck.device_id),
        )
        for plan in plans
    ]
    for truck in trucks:
        truck.go_live()
    fleet = Fleet(trucks, clock)
    try:
        fleet.run_paced(args.minutes * 60.0, LIVE, stop)
    finally:
        fleet.close()


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    settings = CentralSettings()
    configure_logging("simulator", settings.app_env, settings.log_level or "info")
    stop = threading.Event()
    try:
        if args.command == "demo":
            run_demo(
                DemoOptions(
                    args.port,
                    args.trucks,
                    args.backfill_minutes,
                    args.live_minutes,
                    args.database,
                    args.fps,
                    fresh=not args.keep,
                ),
                stop,
            )
        elif args.command == "run":
            _run_live(args, stop)
        else:
            run_evaluation(EvaluationOptions(args.operators, args.episodes, args.normal_minutes, args.write))
    except KeyboardInterrupt:
        stop.set()
        log.info("stopped by the user")
    return 0


if __name__ == "__main__":
    sys.exit(main())
