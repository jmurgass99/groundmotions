# -*- coding: utf-8 -*-
"""Medidas de intensidad sismica (Arias, duracion significativa, CAV)."""
import math

import pytest

from seismicrecordsjm.intensity_measures import (
    arias_intensity,
    cav,
    husid,
    significant_duration,
)

_G = 9.81


def _sine_record(amp_g=0.3, f=2.0, dur=20.0, dt=0.01):
    n = int(dur / dt)
    return [amp_g * math.sin(2 * math.pi * f * i * dt) for i in range(n)], dt


class TestArias:
    def test_positiva(self):
        a, dt = _sine_record()
        assert arias_intensity(a, dt) > 0

    def test_escala_cuadratica(self):
        a, dt = _sine_record(amp_g=0.3)
        a2 = [2.0 * x for x in a]
        # Ia ~ a^2 -> escalar accel x2 cuadruplica Ia.
        assert arias_intensity(a2, dt) == pytest.approx(4.0 * arias_intensity(a, dt), rel=1e-6)


class TestHusidDuration:
    def test_husid_monotono_0_a_1(self):
        a, dt = _sine_record()
        h = husid(a, dt)
        assert h[0] == 0.0
        assert h[-1] == pytest.approx(1.0, abs=1e-9)
        assert all(b >= a_ - 1e-12 for a_, b in zip(h, h[1:]))

    def test_duracion_significativa_menor_que_total(self):
        a, dt = _sine_record(dur=20.0)
        d595 = significant_duration(a, dt, 0.05, 0.95)
        assert 0 < d595 < 20.0
        # D5-75 <= D5-95
        d575 = significant_duration(a, dt, 0.05, 0.75)
        assert d575 <= d595


class TestCAV:
    def test_cav_positivo(self):
        a, dt = _sine_record()
        assert cav(a, dt) > 0
