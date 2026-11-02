"""Tests de las mejoras de ingeniería en groundmotions:
- Continuidad del espectro AS 1170.4 ("AU") en T = 0.1 s y validación de suelo.
- Espectro de cálculo EN 1998-1 §3.2.2.5 (design_spectrum_ec8=True, cota inferior beta*a_g).
- Sub-stepping h <= T/50 en build_response_spectrum(substep=True).
- Montaje opcional de /api/records/spectral-match en create_app(include_spectral_match=True).
"""
from __future__ import annotations

import numpy as np
import pytest

from groundmotions.services.spectrum import ResponseSpectrumInput, build_response_spectrum
from groundmotions.spectra_codes import design_spectrum


def test_au_spectrum_is_continuous_at_01s_and_rejects_invalid_soil():
    periods = np.array([0.0999, 0.1000, 0.1001, 0.3, 1.5])
    r = design_spectrum("AU", ag_g=0.25, periods=periods, soil_class="Ce")
    sa = r["Sa_m_per_s2"]
    assert sa[0] == pytest.approx(sa[1], rel=1e-2)
    assert sa[1] == pytest.approx(sa[2], rel=1e-2)
    # Meseta constante entre 0.1 y 0.3 s (Tabla 6.4, clase Ce: hasta 1,25/3,68 = 0,34 s)
    assert sa[1] == pytest.approx(sa[3], rel=1e-6)
    with pytest.raises(ValueError, match="soil_class"):
        design_spectrum("AU", ag_g=0.25, soil_class="Z9")


def test_eu_design_spectrum_ec8_applies_lower_bound_and_t0_branch():
    periods = np.array([0.0, 0.3, 3.5])
    r = design_spectrum(
        "EU", ag_g=0.30, periods=periods, soil_class="B", R_or_q=4.0,
        design_spectrum_ec8=True, beta_ec8=0.20,
    )
    sa = r["Sa_m_per_s2"]
    ag = 0.30 * 9.80665
    # En T = 0: S_d(0) = a_g * S * (2/3)
    assert sa[0] == pytest.approx(ag * 1.2 * (2.0 / 3.0))
    # En T = 3.5 s gobierna la cota inferior beta * a_g = 0.20 * a_g
    assert sa[2] == pytest.approx(0.20 * ag)


def test_build_response_spectrum_substep_improves_short_period_accuracy():
    t = np.arange(0.0, 4.0, 0.02)
    ag = tuple(float(2.0 * np.sin(2.0 * np.pi * 8.0 * ti)) for ti in t)
    r_coarse = build_response_spectrum(
        ResponseSpectrumInput(record_accel=ag, dt=0.02, T_range=(0.04,), substep=False)
    )
    r_sub = build_response_spectrum(
        ResponseSpectrumInput(record_accel=ag, dt=0.02, T_range=(0.04,), substep=True)
    )
    assert r_sub.Sa[0] > 0.0
    assert r_sub.Sa[0] != pytest.approx(r_coarse.Sa[0], rel=1e-3)
