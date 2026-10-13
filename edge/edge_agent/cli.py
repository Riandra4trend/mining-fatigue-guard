"""``python -m edge_agent run`` (the cab agent) and ``python -m edge_agent viewer`` (the bench viewer)."""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import cv2
import httpx

from guard_contracts.logs import configure_logging

from .alarm.output import NullOutput, make_output
from .delivery.outbox import Outbox
from .delivery.uplink import Uplink
from .runtime.agent import EdgeAgent, UplinkWorker, load_cached_config
from .runtime.assemble import Wiring, assemble
from .runtime.events import Identity
from .runtime.health import HealthServer
from .runtime.sources import SourceKind, build_detector, build_frames, build_provider, steady_telemetry
from .runtime.view_bridge import ViewBridge
from .settings import EdgeSettings
from .storage.sqlite import MEMORY, connect

log = logging.getLogger("edge_agent")

DEMO_SPEED_KMH = 28.0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="edge_agent", description="Mining Fatigue Guard in-cab agent")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("run", "viewer"):
        command = commands.add_parser(name)
        command.add_argument("--source", type=SourceKind, choices=list(SourceKind), default=SourceKind.SYNTHETIC)
        command.add_argument("--target", help="webcam index or video file path")
        command.add_argument("--seconds", type=float, default=600.0, help="length of a synthetic run")
        command.add_argument("--seed", type=int, default=7)
    commands.choices["run"].add_argument("--no-pace", action="store_true", help="run synthetic input flat out")
    commands.choices["run"].add_argument("--show", action="store_true", help="open the debug viewer window")
    commands.choices["viewer"].add_argument("--write", type=Path, help="save the frame at --at seconds as a PNG")
    commands.choices["viewer"].add_argument("--at", type=float, default=91.0)
    return parser


def _run(args: argparse.Namespace, settings: EdgeSettings) -> int:
    config = load_cached_config(settings.config_cache())
    identity = Identity(settings.device_id, settings.truck_id, settings.operator_id)
    frames = build_frames(args.source, args.seconds, args.seed, args.target)
    pipeline = assemble(
        identity,
        config,
        build_provider(args.source, settings.model_path),
        connect(settings.outbox_path()),
        make_output(settings.alarm_output),
        datetime.now(UTC),
        Wiring(detector=build_detector(args.source, settings.detector_path)),
    )
    agent = EdgeAgent(pipeline, settings.config_cache())
    client = httpx.Client(base_url=settings.central_url)
    uplink = Uplink(client, Outbox(connect(settings.outbox_path())), settings.device_token.get_secret_value())
    worker = UplinkWorker(
        uplink, agent.latest_heartbeat, config.heartbeat_s, lambda: pipeline.config.version, agent.offer_config
    ).start()
    health = HealthServer(settings.health_port, agent.status).start()
    bridge = ViewBridge(pipeline, args.source) if args.show else None
    telemetry = steady_telemetry(args.seconds, config.site.origin_lat, config.site.origin_lon, DEMO_SPEED_KMH)
    log.info(
        "agent started",
        extra={"device_id": settings.device_id, "source": args.source.value, "health_port": health.port},
    )
    try:
        count = agent.run(
            frames.frames(), telemetry, pace=not args.no_pace, on_frame=None if bridge is None else bridge.on_frame
        )
    except KeyboardInterrupt:
        count = -1
    finally:
        worker.stop()
        health.stop()
        frames.close()
        client.close()
        cv2.destroyAllWindows()
    log.info("agent stopped", extra={"frames": count, "outbox_depth": pipeline.outbox.depth()})
    return 0


def _viewer(args: argparse.Namespace, settings: EdgeSettings) -> int:
    identity = Identity(settings.device_id, settings.truck_id, settings.operator_id)
    pipeline = assemble(
        identity,
        load_cached_config(settings.config_cache()),
        build_provider(args.source, settings.model_path),
        connect(MEMORY),
        NullOutput(),
        datetime.now(UTC),
        Wiring(detector=build_detector(args.source, settings.detector_path)),
    )
    bridge = ViewBridge(pipeline, args.source)
    frames = build_frames(args.source, args.seconds, args.seed, args.target)
    site = pipeline.config.site
    telemetry = steady_telemetry(args.seconds, site.origin_lat, site.origin_lon, DEMO_SPEED_KMH)
    pending = next(telemetry, None)
    for frame in frames.frames():
        while pending is not None and pending.t <= frame.t:
            pipeline.on_telemetry(pending)
            pending = next(telemetry, None)
        pipeline.on_frame(frame)
        image = bridge.render(frame)
        if args.write is not None:
            if frame.t >= args.at:
                args.write.parent.mkdir(parents=True, exist_ok=True)
                cv2.imwrite(str(args.write), cv2.resize(image, (1440, 900), interpolation=cv2.INTER_CUBIC))
                log.info("viewer frame written", extra={"path": str(args.write), "t": round(frame.t, 2)})
                break
        elif not bridge.show(image):
            break
    frames.close()
    cv2.destroyAllWindows()
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    settings = EdgeSettings.from_env()
    configure_logging("edge", settings.app_env, settings.log_level)
    if args.command == "run":
        return _run(args, settings)
    return _viewer(args, settings)


if __name__ == "__main__":
    sys.exit(main())
