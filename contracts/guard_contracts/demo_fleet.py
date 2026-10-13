"""The synthetic fleet roster shared by the demo seed and the simulator.

Every operator and supervisor is fictional: a common Indonesian given name and an initial, the way a control room
console abbreviates names. Truck and device identifiers are invented and match no real fleet.
"""

from __future__ import annotations

from dataclasses import dataclass

TRUCK_MODEL = "Rigid dump truck, 90 t"


@dataclass(frozen=True, slots=True)
class DemoTruck:
    truck_id: str
    device_id: str
    model: str


@dataclass(frozen=True, slots=True)
class DemoPerson:
    person_id: str
    display_name: str
    crew: str


def device_id_for(truck_id: str) -> str:
    return "cab-" + truck_id.replace("-", "").lower()


TRUCKS = [DemoTruck(f"HT-{number}", device_id_for(f"HT-{number}"), TRUCK_MODEL) for number in range(101, 113)]

OPERATORS = [
    DemoPerson("OP-001", "Budi S.", "Crew A"),
    DemoPerson("OP-002", "Agus P.", "Crew A"),
    DemoPerson("OP-003", "Rina W.", "Crew A"),
    DemoPerson("OP-004", "Dedi K.", "Crew A"),
    DemoPerson("OP-005", "Siti N.", "Crew A"),
    DemoPerson("OP-006", "Joko T.", "Crew A"),
    DemoPerson("OP-007", "Wayan A.", "Crew B"),
    DemoPerson("OP-008", "Yusuf H.", "Crew B"),
    DemoPerson("OP-009", "Lina M.", "Crew B"),
    DemoPerson("OP-010", "Rizal F.", "Crew B"),
    DemoPerson("OP-011", "Eko R.", "Crew B"),
    DemoPerson("OP-012", "Fajar D.", "Crew B"),
]

SUPERVISORS = [
    DemoPerson("SV-01", "Ana W.", "Control room"),
    DemoPerson("SV-02", "Hendra L.", "Control room"),
]


def demo_device_token(prefix: str, device_id: str) -> str:
    """Demo-only device credentials, derived so the seed and the simulator agree. Never used for a real site."""
    return f"{prefix}-{device_id}"


def demo_supervisor_token(base: str, index: int) -> str:
    return base if index == 0 else f"{base}-{index + 1}"
