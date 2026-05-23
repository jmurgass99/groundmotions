"""tests/test_api.py — Tests del endpoint REST FastAPI."""
from __future__ import annotations

import numpy as np
import pytest

pytestmark = pytest.mark.integration

fastapi = pytest.importorskip("fastapi")
httpx = pytest.importorskip("httpx")

from fastapi.testclient import TestClient
from seismicrecordsjm.api.app import create_app


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(create_app())


def _ec8(n: int = 50) -> tuple[list[float], list[float]]:
    T = np.linspace(0.05, 3.0, n)
    ag, S, TB, TC, TD = 0.20, 1.2, 0.15, 0.5, 2.0
    Sa = np.zeros_like(T)
    for i, t in enumerate(T):
        if t < TB:
            Sa[i] = ag * S * (1 + t / TB * 1.5)
        elif t < TC:
            Sa[i] = ag * S * 2.5
        elif t < TD:
            Sa[i] = ag * S * 2.5 * TC / t
        else:
            Sa[i] = ag * S * 2.5 * TC * TD / t**2
    return T.tolist(), Sa.tolist()


def test_info(client: TestClient):
    r = client.get("/api/records/info")
    assert r.status_code == 200
    j = r.json()
    assert j["package"] == "seismicrecordsjm"
    assert "/api/records/spectrum" in j["endpoints"]


def test_spectrum_endpoint(client: TestClient):
    r = client.post("/api/records/spectrum", json={
        "record": {"kind": "synthetic", "PGA_g": 0.20, "seed": 1,
                   "duration": 10.0, "dt": 0.01},
        "T_min": 0.1, "T_max": 2.0, "n_T": 20,
    })
    assert r.status_code == 200
    j = r.json()
    assert len(j["Sa_g"]) == 20
    assert j["Sa_max_g"] > 0


def test_scale_endpoint(client: TestClient):
    T, Sa = _ec8()
    r = client.post("/api/records/scale", json={
        "record": {"kind": "synthetic", "PGA_g": 0.10, "seed": 2,
                   "duration": 10.0, "dt": 0.01},
        "target_T": T, "target_Sa": Sa,
        "T_low": 0.2, "T_high": 1.5,
    })
    assert r.status_code == 200
    j = r.json()
    assert j["SF"] > 0
    assert j["method"] == "uniform"


def test_scale_endpoint_invalid_target(client: TestClient):
    r = client.post("/api/records/scale", json={
        "record": {"kind": "synthetic"},
        "target_T": [1.0], "target_Sa": [1.0],
    })
    assert r.status_code == 400


def test_select_endpoint(client: TestClient):
    T, Sa = _ec8()
    candidates = [
        {"Mw": 6.0 + 0.1 * i, "Rjb": 10 + 5 * i, "vs30": 300 + 20 * i,
         "seed": i, "PGA_g": 0.15}
        for i in range(6)
    ]
    r = client.post("/api/records/select", json={
        "candidates": candidates,
        "target_T": T, "target_Sa": Sa,
        "T_low": 0.2, "T_high": 1.5, "n_select": 3,
    })
    assert r.status_code == 200
    j = r.json()
    assert j["n_selected"] == 3
    assert len(j["SFs"]) == 3


def test_series_record_endpoint(client: TestClient):
    accel = (0.1 * np.sin(np.linspace(0, 20, 500))).tolist()
    r = client.post("/api/records/spectrum", json={
        "record": {"kind": "series", "accel_g": accel, "dt": 0.02},
        "T_min": 0.1, "T_max": 1.0, "n_T": 10,
    })
    assert r.status_code == 200


def test_series_without_data_returns_400(client: TestClient):
    r = client.post("/api/records/spectrum", json={
        "record": {"kind": "series", "accel_g": None, "dt": 0.01},
        "T_min": 0.1, "T_max": 1.0, "n_T": 10,
    })
    assert r.status_code == 400
