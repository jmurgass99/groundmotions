"""tests/test_dynamicsjm_bridge.py — Tests del puente con DynamicsJm."""
from __future__ import annotations

import pytest

from seismicrecordsjm.record import SeismicRecord
from seismicrecordsjm.exceptions import DependencyError
from seismicrecordsjm.integration.dynamicsjm_bridge import (
    IDABridgeInput, build_ida_inputs, run_ida_via_dynamicsjm,
)

pytestmark = [pytest.mark.integration, pytest.mark.dynamicsjm]


@pytest.fixture
def small_set():
    recs = [SeismicRecord.synthetic(seed=i, PGA_g=0.20, duration=5.0)
            for i in range(3)]
    SFs = [1.0, 1.5, 2.0]
    return recs, SFs


def test_build_ida_inputs_shape(small_set):
    recs, SFs = small_set
    payload = build_ida_inputs(IDABridgeInput(records=recs, SFs=SFs, T1=0.8))
    assert payload["T1"] == 0.8
    assert len(payload["records"]) == 3
    assert payload["records"][0]["SF"] == 1.0


def test_build_ida_length_mismatch(small_set):
    recs, _ = small_set
    with pytest.raises(DependencyError):
        build_ida_inputs(IDABridgeInput(records=recs, SFs=[1.0], T1=0.8))


def test_run_ida_fallback(small_set):
    """Sin DynamicsJm el bridge debe devolver Sa(T1) escalado."""
    recs, SFs = small_set
    res = run_ida_via_dynamicsjm(IDABridgeInput(records=recs, SFs=SFs, T1=0.5))
    assert res.n_records == 3
    assert len(res.intensities) == 3
    assert all(im >= 0 for im in res.intensities)
    # En ausencia de DynamicsJm:
    if not res.used_dynamicsjm:
        assert "fallback" in res.extras.get("note", "").lower()


def test_intensities_scale_monotonic():
    """Sa(T1) con SF mayor debe ser >= que con SF menor (mismo registro)."""
    rec = SeismicRecord.synthetic(seed=7, PGA_g=0.20, duration=8.0)
    r1 = run_ida_via_dynamicsjm(IDABridgeInput(
        records=[rec, rec], SFs=[1.0, 2.0], T1=0.5,
    ))
    if not r1.used_dynamicsjm:
        assert r1.intensities[1] >= r1.intensities[0] * 0.99
