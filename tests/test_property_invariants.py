"""tests/test_property_invariants.py — Invariantes (hypothesis)."""
from __future__ import annotations

import numpy as np
import pytest

hyp = pytest.importorskip("hypothesis")
from hypothesis import given, settings, strategies as st, HealthCheck

from seismicrecordsjm.record import SeismicRecord
from seismicrecordsjm.spectra import ResponseSpectrum
from seismicrecordsjm.scaling import SpectralScaler
from seismicrecordsjm.filter import arias_intensity, significant_duration_D595

pytestmark = pytest.mark.property

_SLOW = settings(
    max_examples=15,
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow, HealthCheck.function_scoped_fixture],
)


# --------------------------------------------------------------------------
# 1) PGA escala linealmente con el factor de escalado
# --------------------------------------------------------------------------
@_SLOW
@given(
    sf=st.floats(min_value=0.1, max_value=5.0, allow_nan=False),
    seed=st.integers(min_value=0, max_value=99),
)
def test_pga_scales_linearly(sf, seed):
    rec = SeismicRecord.synthetic(seed=seed, PGA_g=0.15, duration=5.0, dt=0.02)
    pga0 = rec.PGA()
    pga_s = rec.scale(sf).PGA()
    assert pga_s == pytest.approx(pga0 * sf, rel=1e-6, abs=1e-9)


# --------------------------------------------------------------------------
# 2) Sa(T) >= 0 para todo T > 0
# --------------------------------------------------------------------------
@_SLOW
@given(seed=st.integers(min_value=0, max_value=99))
def test_response_spectrum_non_negative(seed):
    rec = SeismicRecord.synthetic(seed=seed, PGA_g=0.20, duration=8.0, dt=0.02)
    T = np.array([0.1, 0.3, 0.7, 1.5, 2.5])
    rs = ResponseSpectrum(rec, T, xi=0.05)
    assert np.all(rs.Sa >= -1e-9)
    assert np.all(rs.Sd >= -1e-9)


# --------------------------------------------------------------------------
# 3) Escalado preserva la forma: Sa(rec.scale(SF)) ~= SF * Sa(rec)
# --------------------------------------------------------------------------
@_SLOW
@given(
    sf=st.floats(min_value=0.5, max_value=3.0, allow_nan=False),
    seed=st.integers(min_value=0, max_value=99),
)
def test_scaling_preserves_spectrum_shape(sf, seed):
    rec = SeismicRecord.synthetic(seed=seed, PGA_g=0.15, duration=6.0, dt=0.02)
    T = np.array([0.2, 0.5, 1.0])
    Sa0 = ResponseSpectrum(rec, T, xi=0.05).Sa
    Sa1 = ResponseSpectrum(rec.scale(sf), T, xi=0.05).Sa
    # Sa es lineal en la entrada; tolerancia generosa por integracion numerica.
    np.testing.assert_allclose(Sa1, sf * Sa0, rtol=1e-3, atol=1e-6)


# --------------------------------------------------------------------------
# 4) Arias intensity es monotona creciente
# --------------------------------------------------------------------------
@_SLOW
@given(seed=st.integers(min_value=0, max_value=99))
def test_arias_intensity_monotonic(seed):
    rec = SeismicRecord.synthetic(seed=seed, PGA_g=0.20, duration=10.0, dt=0.02)
    ia = arias_intensity(rec)
    diffs = np.diff(ia)
    assert np.all(diffs >= -1e-12)
    assert ia[-1] > 0


# --------------------------------------------------------------------------
# 5) D5-95 siempre dentro de [0, duracion]
# --------------------------------------------------------------------------
@_SLOW
@given(
    duration=st.floats(min_value=5.0, max_value=30.0),
    seed=st.integers(min_value=0, max_value=99),
)
def test_d595_within_duration(duration, seed):
    rec = SeismicRecord.synthetic(seed=seed, PGA_g=0.20,
                                  duration=duration, dt=0.02)
    d = significant_duration_D595(rec)
    assert 0.0 <= d <= rec.duration + 1e-6


# --------------------------------------------------------------------------
# 6) SF de uniform-scaling esta acotado por [SF_min, SF_max]
# --------------------------------------------------------------------------
@_SLOW
@given(
    pga=st.floats(min_value=0.05, max_value=0.5),
    seed=st.integers(min_value=0, max_value=99),
)
def test_uniform_sf_clipped(pga, seed):
    T = np.linspace(0.05, 3.0, 50)
    Sa = 0.5 * np.exp(-T)
    scaler = SpectralScaler(T, Sa, T_low=0.2, T_high=1.5,
                            SF_min=0.25, SF_max=4.0)
    rec = SeismicRecord.synthetic(seed=seed, PGA_g=pga, duration=6.0, dt=0.02)
    d = scaler.scale_factor_uniform(rec)
    assert 0.25 <= d["SF_clipped"] <= 4.0
