"""Tests CMS + near-fault pulses."""
import numpy as np

from seismicrecordsjm.conditional_mean_spectrum import (
    correlation_baker_jayaram, cms_spectrum,
)
from seismicrecordsjm.near_fault_pulses import (
    PulseInput, mavroeidis_papageorgiou_pulse,
)


class TestCMS:
    def test_corr_T_self_uno(self):
        assert correlation_baker_jayaram(1.0, 1.0) == 1.0

    def test_corr_decae_con_separacion(self):
        c1 = correlation_baker_jayaram(0.5, 1.0)
        c2 = correlation_baker_jayaram(0.5, 3.0)
        assert c1 > c2

    def test_cms_pico_en_T_star(self):
        periods = np.linspace(0.1, 3.0, 30)
        sa = cms_spectrum(periods, T_star=1.0, Sa_star=8.0,
                            epsilon_star=1.5)
        idx_star = int(np.argmin(np.abs(periods - 1.0)))
        # Sa(T*) debe ser ≈ Sa_star (entre 6-9 m/s²)
        assert 5.0 < sa[idx_star] < 10.0


class TestPulse:
    def test_pulso_tiene_pico(self):
        r = mavroeidis_papageorgiou_pulse(PulseInput(Vp_m_per_s=1.0, fp_Hz=0.5))
        pico_v = float(np.max(np.abs(r.velocity_m_per_s)))
        assert 0.8 <= pico_v <= 1.0

    def test_aceleracion_no_vacia(self):
        r = mavroeidis_papageorgiou_pulse(PulseInput())
        assert r.acceleration_m_per_s2.size > 100
