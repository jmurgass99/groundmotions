"""Tests espectros multi-código wrapper."""
import pytest

from seismicrecordsjm.spectra_codes import design_spectrum, list_supported_codes


def test_5_codes_listed():
    assert set(list_supported_codes()) == {"EU", "AU", "SG", "US", "CO"}


def test_eu_spectrum():
    r = design_spectrum("EU", ag_g=0.3, soil_class="B")
    assert len(r["Sa_m_per_s2"]) == len(r["periods"])
    assert all(s > 0 for s in r["Sa_m_per_s2"])


def test_us_co_diferentes():
    r_us = design_spectrum("US", ag_g=0.4)
    r_co = design_spectrum("CO", ag_g=0.4)
    # NSR-10 amplifica diferente que ASCE 7
    assert r_us["Sa_m_per_s2"] != r_co["Sa_m_per_s2"]


def test_au():
    r = design_spectrum("AU", ag_g=0.2, soil_class="Ce")
    assert "Sa_m_per_s2" in r
