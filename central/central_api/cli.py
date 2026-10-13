"""``python -m central_api serve | seed-demo | export-openapi PATH | purge``."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from collections.abc import Sequence
from pathlib import Path

import uvicorn

from guard_contracts.logs import configure_logging

from .db import Base, make_engine, make_sessions, transaction
from .main import create_app, utc_now
from .seed import seed_demo
from .services.retention import purge
from .settings import CentralSettings

log = logging.getLogger("central_api")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="central_api", description="Mining Fatigue Guard central API")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("serve")
    commands.add_parser("seed-demo")
    commands.add_parser("purge")
    export = commands.add_parser("export-openapi")
    export.add_argument("path", type=Path)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    settings = CentralSettings()
    configure_logging("central", settings.app_env, settings.log_level)
    if args.command == "serve":
        uvicorn.run(create_app(settings), host=settings.host, port=settings.port, log_config=None, access_log=False)
        return 0
    if args.command == "export-openapi":
        spec = create_app(settings, run_background=False).openapi()
        args.path.parent.mkdir(parents=True, exist_ok=True)
        args.path.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
        log.info("openapi exported", extra={"path": str(args.path)})
        return 0
    engine = make_engine(settings.database_url)
    Base.metadata.create_all(engine)
    with transaction(make_sessions(engine)) as session:
        if args.command == "seed-demo":
            log.info("demo roster seeded", extra=seed_demo(session, settings))
        else:
            report = purge(session, utc_now(), settings.snapshot_retention_days, settings.event_retention_days)
            log.info(
                "retention pass",
                extra={"snapshots_removed": report.snapshots_removed, "events_deleted": report.events_deleted},
            )
    engine.dispose()
    return 0


if __name__ == "__main__":
    sys.exit(main())
