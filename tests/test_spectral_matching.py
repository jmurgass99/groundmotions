"""Tests para spectral matching."""
import numpy as np
import pytest

from seismicrecordsjm.spectral_matching import (
    SpectralMatchInput, match_to_target,
)


def _ricker(t: np.ndarray, fp: float = 2.0) -> np.ndarray:
    arg = (np.pi * fp * (t - 1.0 / fp)) ** 2
    return (1.0 - 2.0 * arg) * np.exp(-arg)


def test_match_converge_basico():
    dt = 0.02
    t = np.arange(0, 8, dt)
    ag = _ricker(t) * 0.3
    periods = np.linspace(0.2, 2.0, 8)
    # Target: el propio Sa multiplicado por 2 (factor escalar)
    from seismicrecordsjm.spectral_matching import _compute_Sa
    base_Sa = _compute_Sa(ag, dt, periods, zeta=0.05)
    target = base_Sa * 2.0

    r = match_to_target(SpectralMatchInput(
        accelerogram=ag, dt_s=dt, periods=periods, target_Sa=target,
        max_iterations=5, tolerance_rel=0.05,
    ))
    assert r.scale_factor == pytest.approx(2.0, rel=0.05)


def test_match_devuelve_iters_y_error():
    dt = 0.02
    t = np.arange(0, 5, dt)
    ag = _ricker(t) * 0.3
    periods = np.array([0.5, 1.0, 1.5])
    target = np.array([5.0, 3.0, 2.0])
    r = match_to_target(SpectralMatchInput(
        accelerogram=ag, dt_s=dt, periods=periods, target_Sa=target,
        max_iterations=3, tolerance_rel=0.01,
    ))
    assert r.iterations <= 3
    assert r.max_error >= 0
    assert r.achieved_Sa.shape == periods.shape
