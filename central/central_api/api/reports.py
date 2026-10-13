"""Shift reports and the thresholds supervisors can change."""

from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, Request

from guard_contracts.config import ThresholdsUpdate
from guard_contracts.enums import ShiftName

from ..auth import SupervisorAuth
from ..schemas import ConfigOut
from ..services import config as config_service
from ..services.fleet import operator_names
from ..services.reports import ShiftReport, shift_report
from ..shifts import shift_at
from .deps import LiveType, hub, in_transaction, live, now

router = APIRouter(prefix="/api/v1")


@router.get("/reports/shift")
async def report(
    request: Request,
    _who: SupervisorAuth,
    shift: ShiftName | None = None,
    day: date | None = None,
) -> ShiftReport:
    moment = now(request)
    current = shift_at(moment)
    name, start_day = shift or current.name, day or current.day
    return await in_transaction(
        request, lambda session: shift_report(session, name, start_day, moment, operator_names(session))
    )


@router.get("/config")
async def get_config(request: Request, _who: SupervisorAuth) -> ConfigOut:
    moment = now(request)
    return await in_transaction(
        request, lambda session: config_service.to_out(session, config_service.current(session, moment))
    )


@router.put("/config")
async def put_config(change: ThresholdsUpdate, request: Request, who: SupervisorAuth) -> ConfigOut:
    moment = now(request)

    def work(session: Any) -> ConfigOut:
        return config_service.to_out(session, config_service.update(session, change, who.display_name, moment))

    result = await in_transaction(request, work)
    hub(request).publish(live(LiveType.CONFIG, "config", result.model_dump(mode="json")))
    return result
