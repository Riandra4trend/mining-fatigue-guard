from __future__ import annotations

from collections.abc import Iterator

import pytest
from central_support import DEVICE_PREFIX, SUPERVISOR_TOKEN, Api, Cab, Clock
from fastapi.testclient import TestClient

from central_api.db import transaction
from central_api.main import create_app
from central_api.seed import seed_demo
from central_api.settings import CentralSettings


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def client(clock: Clock) -> Iterator[TestClient]:
    settings = CentralSettings(
        database_url="sqlite://", demo_supervisor_token=SUPERVISOR_TOKEN, demo_device_token_prefix=DEVICE_PREFIX
    )
    app = create_app(settings, clock=clock, run_background=False)
    with transaction(app.state.sessions) as session:
        seed_demo(session, settings)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def api(client: TestClient, clock: Clock) -> Api:
    return Api(client, clock)


@pytest.fixture
def cab() -> Cab:
    return Cab()
