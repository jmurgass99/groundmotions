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
