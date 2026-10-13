from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

import pytest

from edge_agent.alarm.output import GpioStubOutput
from edge_agent.landmarks.synthetic import SyntheticLandmarkProvider
from edge_agent.landmarks.types import ObjectDetector
from edge_agent.runtime.assemble import Wiring, assemble
from edge_agent.runtime.events import Identity
from edge_agent.runtime.pipeline import EdgePipeline
from edge_agent.storage.sqlite import MEMORY, connect
from guard_contracts.config import EdgeConfig, FatigueThresholds
from guard_contracts.demo_site import DEMO_SITE
from guard_contracts.events import EdgeEvent

SHIFT_START = datetime(2026, 10, 13, 11, 0, tzinfo=UTC)
IDENTITY = Identity("cab-ht101", "HT-101", "OP-001")


@pytest.fixture
def thresholds() -> FatigueThresholds:
    return FatigueThresholds()


@pytest.fixture
def config() -> EdgeConfig:
    return EdgeConfig(version=3, site=DEMO_SITE)


class Counter:
    def __init__(self) -> None:
        self.value = 0

    def __call__(self) -> str:
        self.value += 1
        return f"{self.value:012x}{0:020x}"


@pytest.fixture
def make_pipeline(config: EdgeConfig) -> Callable[..., tuple[EdgePipeline, list[EdgeEvent], GpioStubOutput]]:
    def build(
        edge_config: EdgeConfig | None = None, detector: ObjectDetector | None = None
    ) -> tuple[EdgePipeline, list[EdgeEvent], GpioStubOutput]:
        events: list[EdgeEvent] = []
        output = GpioStubOutput()
        pipeline = assemble(
            IDENTITY,
            edge_config or config,
            SyntheticLandmarkProvider(),
            connect(MEMORY),
            output,
            SHIFT_START,
            Wiring(new_hex=Counter(), on_event=events.append, detector=detector),
        )
        return pipeline, events, output

    return build
