"""Tests IDEAS_20 grupos A/B/C en SeismicRecordsJm."""
import pytest


def test_polyfit_linear():
    from seismicrecordsjm.baseline_correction import polyfit_linear
    t = [0, 1, 2, 3, 4]
    y = [0, 2, 4, 6, 8]
    a, b = polyfit_linear(t, y)
    assert abs(a - 2.0) < 1e-6
    assert abs(b) < 1e-6


def test_integrate_trapz():
    from seismicrecordsjm.baseline_correction import integrate_trapz
    y = [1.0] * 5
    res = integrate_trapz(y, dt=1.0)
    assert res[-1] == pytest.approx(4.0)


def test_park_otsuka():
    from seismicrecordsjm.baseline_correction import park_otsuka
    acc = [0.1 * ((i % 7) - 3) for i in range(200)]
    res = park_otsuka(acc, dt=0.01)
    assert len(res.acc_corr) == 200
    assert len(res.vel_corr) == 200
    assert len(res.disp_corr) == 200


def test_ida_batch_with_default_fn():
    from seismicrecordsjm.integration.dynamics_ida_batch import (
        IDAConfig, run_ida_batch, collapse_fragility,
    )
    cfg = IDAConfig(
        record_ids=("R1", "R2"),
        IM_levels_g=(0.1, 0.3, 0.5),
        T_struct_s=1.0,
    )
    pts = run_ida_batch(cfg)
    assert len(pts) == 6
    frag = collapse_fragility(pts, drift_limit=3.0)
    assert all(0 <= v <= 1 for v in frag.values())


def test_ida_batch_custom_model():
    from seismicrecordsjm.integration.dynamics_ida_batch import IDAConfig, run_ida_batch
    cfg = IDAConfig(record_ids=("R1",), IM_levels_g=(0.5,))
    pts = run_ida_batch(cfg, model_fn=lambda im, T: im * 10.0)
    assert pts[0].EDP_drift_pct == pytest.approx(5.0)
