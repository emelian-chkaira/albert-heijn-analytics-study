"""Shared test setup.

The whole pipeline runs once on a small dataset (700 customers, 70 weeks) into a
temporary SQLite file. Tests then read from that database, so they exercise the
same code paths as the real application, in a few seconds.
"""

import os

import pytest


@pytest.fixture(scope="session")
def pipeline_run(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("grocery")
    os.environ["DATABASE_URL"] = f"sqlite:///{tmp / 'test.db'}"
    os.environ["ARTIFACTS_DIR"] = str(tmp / "artifacts")

    # Settings and the engine are cached; clear them so they pick up the test values.
    from grocery.shared.config import get_settings
    from grocery.shared.database import get_engine

    get_settings.cache_clear()
    get_engine.cache_clear()

    from grocery.features.sales.infrastructure.simulated_shoppers import SimulationConfig
    from grocery.pipeline.run import run

    reports = run(SimulationConfig(n_customers=700, n_weeks=70, seed=1))
    return {"reports": reports, "engine": get_engine()}


@pytest.fixture(scope="session")
def client(pipeline_run):
    from fastapi.testclient import TestClient

    from grocery.api.app import create_app

    return TestClient(create_app())
