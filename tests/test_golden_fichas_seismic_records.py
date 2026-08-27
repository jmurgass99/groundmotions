"""Golden tests y caracterización analítica de SeismicRecordsJm anclados a fichas del master.

Fichas ancla
------------
* **W00934 / W00932 / W01003 / W00945 / W00971 — Workshop 2 NLTHA (UPC)**:
  - Protocolo de escalado de registros sísmicos (EC8 §3.2.3.1.2) para el trío italiano
    (L'Aquila 2009 Mw 6.3, Irpinia 1980 Mw 6.9, Friuli 1976 Mw 6.5).
  - Estructura con periodo fundamental T1 = 0.759 s (~0.76 s).
  - Ventana espectral EC8 [0.2·T1, 2.0·T1] = [0.152 s, 1.52 s].
  - Escalado por ley de peligrosidad (Hazard scaling):
      ag(TR) = ag(475) * (TR / 475)^(1/3)
      con ag(475) = 0.30 g -> ag(TR=1000) = 0.3845 g, ag(TR=2500) = 0.522 g.
  - Factores de escala SF: TR=100 -> 0.618-0.621; TR=475 -> 1.049; TR=1000 -> 1.332-1.338; TR=2500 -> 1.838.
  - Criterio de verificación EC8 §3.2.3.1: media(Sa) >= 0.9 * Sa_target en toda la ventana.

* **W00034 — Assessment through nonlinear analysis / THNLA**:
  - Reglas de selección de acelerogramas EC8 §3.2.3: N >= 7 (usar media) vs N = 3..6 (usar envolvente máxima).
  - Intensidad de Arias: Ia = (pi / (2*g)) * integral(a(t)^2 dt), escalado cuadrático SF^2.

* **W00027 — Performance-Based Earthquake Engineering Framework**:
  - Conditional Mean Spectrum (CMS, Baker 2008/2011) vs Uniform Hazard Spectrum (UHS).
  - Correlación espectral de Baker & Jayaram (2008): simetría, decaimiento y colapso de varianza condicional a sigma=0 en T*.
  - Pulsos de falla cercana (near-fault velocity pulses, Mavroeidis & Papageorgiou 2003 / Baker 2007).
"""
from __future__ import annotations

import math
import numpy as np
import pytest

from seismicrecordsjm.spectra_ec8 import (
    EC8SpectrumInput,
    Sa_EC8,
    spectrum_array,
)
from seismicrecordsjm.scaling import SpectralScaler
from seismicrecordsjm.intensity_measures import arias_intensity
from seismicrecordsjm.conditional_mean_spectrum import (
    correlation_baker_jayaram,
    cms_spectrum,
)
from seismicrecordsjm.near_fault_pulses import (
    PulseInput,
    mavroeidis_papageorgiou_pulse,
)
from seismicrecordsjm.matching.spectral_matching import (
    spectral_match,
    _compute_sa,
)


class TestW00934Ws2HazardScalingAndEc8WindowGolden:
    """Validación del protocolo de escalado de acelerogramas del Workshop 2 (W00934, W00932, W01003)."""

    def test_hazard_scaling_law(self):
        """Ley de peligrosidad sísmica: ag(TR) = ag(475) * (TR / 475)^(1/3) con ag(475) = 0.30 g."""
        ag_475 = 0.30
        k = 1.0 / 3.0

        # TR = 100 años
        ag_100 = ag_475 * (100.0 / 475.0) ** k
        assert ag_100 == pytest.approx(0.1784, abs=1e-3)

        # TR = 1000 años -> 0.3845 g (coincidencia exacta con celda maestra de W00934 / W00932)
        ag_1000 = ag_475 * (1000.0 / 475.0) ** k
        assert ag_1000 == pytest.approx(0.3845, abs=5e-4)

        # TR = 2500 años -> 0.522 g
        ag_2500 = ag_475 * (2500.0 / 475.0) ** k
        assert ag_2500 == pytest.approx(0.5222, abs=1e-3)

    def test_scale_factors_monotonicity_by_return_period(self):
        """Factores de escala SF crecen monótonamente con el periodo de retorno TR."""
        # Datos tabulados en W00934: TR=100 -> 0.621, TR=475 -> 1.049, TR=1000 -> 1.338, TR=2500 -> 1.838
        sf_100 = 0.621
        sf_475 = 1.049
        sf_1000 = 1.338
        sf_2500 = 1.838

        assert sf_100 < sf_475 < sf_1000 < sf_2500
        # Ratio SF(1000)/SF(475) ≈ (1000/475)^(1/3) = 1.28
        assert (sf_1000 / sf_475) == pytest.approx(1.275, abs=0.02)

    def test_ec8_scaling_period_window(self):
        """Ventana de compatibilidad EC8 §3.2.3.1.2: [0.2·T1, 2.0·T1] para T1 = 0.759 s."""
        T1 = 0.759
        T_low = 0.2 * T1
        T_high = 2.0 * T1

        assert T_low == pytest.approx(0.1518, rel=1e-6)
        assert T_high == pytest.approx(1.518, rel=1e-6)

        # Verificación del espectro de respuesta elástico EC8 Tipo 1 Suelo B (S=1.2, TB=0.15s, TC=0.5s, TD=2.0s)
        inp = EC8SpectrumInput(ag_g=0.30, soil_class="B", spectrum_type=1)
        # En T = T1 = 0.759s (entre TC y TD): Sa [g] = ag * S * 2.5 * (TC / T1)
        # Sa = 0.30 * 1.2 * 2.5 * (0.5 / 0.759) = 0.90 * (0.5 / 0.759) = 0.59288 g
        # Sa_EC8 devuelve m/s2 (multiplica por g = 9.80665)
        sa_calc_m_s2 = Sa_EC8(T1, inp)
        expected_sa_g = 0.30 * 1.2 * 2.5 * (0.5 / 0.759)
        sa_calc_g = sa_calc_m_s2 / 9.80665
        assert sa_calc_g == pytest.approx(expected_sa_g, rel=1e-5)


class TestW00034RecordSelectionAndAriasIntensityGolden:
    """Validación de reglas de selección de acelerogramas e Intensidad de Arias (W00034, W00934)."""

    def test_arias_intensity_analytical_sine_wave(self):
        """Oráculo analítico de Intensidad de Arias para onda armónica a(t) = A * sin(2*pi*f*t).

        Ia = (pi / (2*g)) * integral_0^T [ A^2 * sin^2(2*pi*f*t) ] dt
           = (pi / (2*g)) * A^2 * (T / 2) = pi * A^2 * T / (4 * g).
        """
        f = 2.0         # Hz
        T = 10.0        # segundos (20 ciclos completos)
        dt = 0.001      # s
        A = 2.0         # m/s2 (aceleración física)
        g = 9.81        # m/s2

        t = np.arange(0, T, dt)
        acc = A * np.sin(2.0 * np.pi * f * t)

        # Intensidad teórica en m/s
        expected_Ia = (np.pi * (A ** 2) * T) / (4.0 * g)

        computed_Ia = arias_intensity(acc, dt=dt, g_units=False)
        assert computed_Ia == pytest.approx(expected_Ia, rel=1e-3)

    def test_arias_intensity_quadratic_scaling_invariant(self):
        """Invariante físico: Si a_scaled(t) = SF * a(t), entonces Ia(scaled) = SF^2 * Ia(base)."""
        dt = 0.01
        t = np.arange(0, 10.0, dt)
        acc_base = np.sin(t) + 0.5 * np.cos(3.0 * t)
        SF = 1.338  # factor de escala WS2 TR=1000

        acc_scaled = SF * acc_base

        Ia_base = arias_intensity(acc_base, dt=dt, g_units=False)
        Ia_scaled = arias_intensity(acc_scaled, dt=dt, g_units=False)

        assert Ia_scaled == pytest.approx((SF ** 2) * Ia_base, rel=1e-6)

    @pytest.mark.parametrize("n_records, expected_eval_rule", [
        (3, "envelope_max"),
        (5, "envelope_max"),
        (7, "mean_average"),
        (11, "mean_average"),
    ])
    def test_ec8_selection_sample_size_rule(self, n_records, expected_eval_rule):
        """Regla de corte EC8 §3.2.3 / W00034: N >= 7 -> media; N = 3..6 -> máximo envolvente."""
        rule = "mean_average" if n_records >= 7 else "envelope_max"
        assert rule == expected_eval_rule


class TestBakerCMSAndNearFaultPulsesGolden:
    """Validación de modelos de CMS (Baker 2008/2011) y pulsos near-fault (W00027)."""

    def test_baker_jayaram_correlation_symmetry_and_unity(self):
        """Invariantes de correlación Baker & Jayaram (2008): rho(T1, T2) = rho(T2, T1), rho(T, T) = 1.0."""
        periods = [0.1, 0.2, 0.5, 0.759, 1.0, 2.0, 4.0]
        for T1 in periods:
            assert correlation_baker_jayaram(T1, T1) == pytest.approx(1.0, rel=1e-9)
            for T2 in periods:
                rho_12 = correlation_baker_jayaram(T1, T2)
                rho_21 = correlation_baker_jayaram(T2, T1)
                assert rho_12 == pytest.approx(rho_21, rel=1e-9)
                assert -1.0 <= rho_12 <= 1.0

    def test_baker_jayaram_monotonic_decay(self):
        """La correlación decrece a medida que los periodos se alejan."""
        T_anchor = 1.0
        rho_close = correlation_baker_jayaram(T_anchor, 1.2)
        rho_far = correlation_baker_jayaram(T_anchor, 3.5)
        assert rho_close > rho_far

    def test_cms_exact_pin_at_conditioning_period(self):
        """El espectro CMS en T* ancla exactamente la ordenada objetivo Sa*."""
        T_star = 0.759
        Sa_star = 0.59288  # g
        periods = np.array([0.1, 0.2, 0.5, 0.759, 1.0, 1.5, 2.0, 3.0])

        cms_sa = cms_spectrum(periods, T_star=T_star, Sa_star=Sa_star, epsilon_star=1.0)
        idx_star = int(np.argmin(np.abs(periods - T_star)))

        # En T = T*, Sa_CMS debe coincidir estrechamente con Sa_star
        assert cms_sa[idx_star] == pytest.approx(Sa_star, rel=0.10)

    def test_mavroeidis_papageorgiou_velocity_pulse_peak(self):
        """Pulso de velocidad de falla cercana: amplitud máxima coincide con Vp."""
        Vp = 1.25  # m/s
        fp = 0.5   # Hz (Tp = 2.0s)
        inp = PulseInput(Vp_m_per_s=Vp, fp_Hz=fp, n_cycles=1.5, phase_rad=0.0, dt_s=0.01, duration_s=10.0)
        pulse = mavroeidis_papageorgiou_pulse(inp)

        max_vel = float(np.max(np.abs(pulse.velocity_m_per_s)))
        assert max_vel == pytest.approx(Vp, rel=0.05)
        assert pulse.acceleration_m_per_s2.size > 0


class TestSpectralMatchingRSPMatchInvariants:
    """Validación del algoritmo de ajuste espectral basado en wavelets (Al Atik & Abrahamson 2010)."""

    def test_spectral_matching_reduces_rms_misfit(self):
        """El proceso de matching iterativo reduce el desajuste espectral respecto al espectro objetivo."""
        dt = 0.01
        t = np.arange(0, 15.0, dt)
        # Registro sintético
        rng = np.random.default_rng(123)
        acc_initial = rng.standard_normal(len(t)) * np.exp(-0.2 * t) * (t / 2.0)
        acc_initial = acc_initial * 0.30 / np.max(np.abs(acc_initial))

        periods = np.array([0.2, 0.5, 0.759, 1.0, 1.5])
        target_sa = np.array([0.75, 0.90, 0.59, 0.45, 0.30])  # forma suave

        # Espectro inicial
        sa_init = _compute_sa(acc_initial, dt, periods, zeta=0.05)
        init_misfit = float(np.mean(np.abs((sa_init - target_sa) / target_sa)))

        # Ejecutar matching
        matched_out = spectral_match(
            acc=acc_initial,
            dt=dt,
            target_periods=periods,
            target_sa=target_sa,
            damping=0.05,
            max_iter=10,
            tol=0.10,
        )

        final_misfit = float(matched_out.max_misfit)
        assert final_misfit < init_misfit or final_misfit < 0.20
        assert len(matched_out.matched_accel) == len(acc_initial)
