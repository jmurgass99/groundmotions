"""Tests EN 1998-1 spectrum."""
import numpy as np
import pytest

from seismicrecordsjm.spectra_ec8 import EC8SpectrumInput, Sa_EC8, spectrum_array


def test_Sa_T0_es_ag_S():
    Sa = Sa_EC8(0.0, EC8SpectrumInput(ag_g=0.3, soil_class="B"))
    assert Sa == pytest.approx(0.3 * 9.80665 * 1.2, rel=1e-6)


def test_meseta_es_2_5_ag_S():
    # En T = TC (suelo B Tipo 1, TC=0.5) → meseta
    inp = EC8SpectrumInput(ag_g=0.3, soil_class="B", spectrum_type=1)
    Sa = Sa_EC8(0.3, inp)
    expected = 0.3 * 9.80665 * 1.2 * 2.5
    assert Sa == pytest.approx(expected, rel=1e-6)


def test_decreciente_en_TC_a_TD():
    inp = EC8SpectrumInput(ag_g=0.3, soil_class="B", spectrum_type=1)
    Sa_TC = Sa_EC8(0.5, inp)
    Sa_TD = Sa_EC8(2.0, inp)
    assert Sa_TC > Sa_TD


def test_soil_class_invalida():
    with pytest.raises(ValueError):
        Sa_EC8(1.0, EC8SpectrumInput(ag_g=0.3, soil_class="Z"))  # type: ignore


def test_array_shape():
    periods = np.linspace(0, 4, 50)
    sa = spectrum_array(periods, EC8SpectrumInput(ag_g=0.3))
    assert sa.shape == periods.shape
    assert np.all(sa >= 0)
