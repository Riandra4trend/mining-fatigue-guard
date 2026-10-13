"""Demo roster: trucks, operators, devices and supervisors from ``guard_contracts.demo_fleet``. Idempotent."""

from __future__ import annotations

from sqlalchemy.orm import Session

from guard_contracts.demo_fleet import OPERATORS, SUPERVISORS, TRUCKS, demo_device_token, demo_supervisor_token

from .auth import token_hash
from .models import Device, Operator, Supervisor, Truck
from .settings import CentralSettings


def seed_demo(session: Session, settings: CentralSettings) -> dict[str, int]:
    for truck in TRUCKS:
        session.merge(Truck(id=truck.truck_id, model=truck.model))
    session.flush()
    for truck in TRUCKS:
        token = demo_device_token(settings.demo_device_token_prefix, truck.device_id)
        session.merge(Device(id=truck.device_id, truck_id=truck.truck_id, token_sha256=token_hash(token), active=True))
    for person in OPERATORS:
        session.merge(Operator(id=person.person_id, display_name=person.display_name, crew=person.crew))
    for index, person in enumerate(SUPERVISORS):
        token = demo_supervisor_token(settings.demo_supervisor_token, index)
        session.merge(Supervisor(id=person.person_id, display_name=person.display_name, token_sha256=token_hash(token)))
    return {"trucks": len(TRUCKS), "operators": len(OPERATORS), "supervisors": len(SUPERVISORS)}
