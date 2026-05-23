"""Tests signal processing + cross-correlation."""
import numpy as np
import pytest

scipy = pytest.importorskip("scipy")

from seismicrecordsjm.signal_processing import (
    baseline_correction, butterworth_filter, newmark_hall_spectrum,
)
from seismicrecordsjm.cross_correlation import cross_correlate


def test_butterworth_lowpass():
    rng = np.random.default_rng(0)
    sig = rng.normal(size=5000)
    filtered = butterworth_filter(sig, dt_s=0.01, cutoff_Hz=5.0,
                                     kind="lowpass")
    assert filtered.std() < sig.std()  # atenúa contenido alto


def test_baseline_correction_anula_drift():
    t = np.arange(0, 20, 0.01)
    drift = 0.05 * t  # drift lineal en acel
    sig = drift
    corrected = baseline_correction(sig, dt_s=0.01)
    # Velocidad del corregido debe ser cercana a cero
    vel = np.cumsum(corrected) * 0.01
    assert abs(vel[-1]) < abs(np.cumsum(sig)[-1] * 0.01)


def test_newmark_hall_spectrum():
    periods = np.linspace(0.05, 5, 30)
    sa = newmark_hall_spectrum(periods, PGA_g=0.3, PGV_cm_s=30, PGD_cm=15)
    assert sa.shape == periods.shape
    # Sa(meseta) ≈ α_a · PGA
    idx = int(np.argmin(np.abs(periods - 0.3)))
    assert sa[idx] > 0.3 * 9.80665


def test_cross_correlation_duplicado():
    rng = np.random.default_rng(1)
    a = rng.normal(size=1000)
    r = cross_correlate(a, a, dt_s=0.01)
    assert r.is_duplicate
    assert r.lag_samples == 0


def test_cross_correlation_lag_shift():
    rng = np.random.default_rng(2)
    a = rng.normal(size=1000)
    b = np.roll(a, 50)
    r = cross_correlate(a, b, dt_s=0.01)
    assert abs(r.lag_samples) == 50 or abs(r.lag_seconds) == pytest.approx(0.5, abs=0.01)
