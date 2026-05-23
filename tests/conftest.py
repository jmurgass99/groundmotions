"""
conftest.py — Fixtures comunes para SeismicRecordsJm.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

# Asegura que el paquete sea importable cuando se corre desde la raiz.
sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def rng_seed_42() -> np.random.Generator:
    """Generador numpy reproducible (seed=42)."""
    return np.random.default_rng(42)


@pytest.fixture
def synthetic_record():
    """Registro sintetico estandar (PGA=0.20g, dt=0.01, 20 s)."""
    from seismicrecordsjm.record import SeismicRecord
    return SeismicRecord.synthetic(duration=20.0, dt=0.01,
                                   PGA_g=0.20, seed=42)


@pytest.fixture
def ec8_target_spectrum():
    """Espectro EC8 simplificado (T, Sa)."""
    T = np.linspace(0.01, 4.0, 200)
    ag, S, TB, TC, TD = 0.20, 1.2, 0.15, 0.5, 2.0
    Sa = np.zeros_like(T)
    for i, t in enumerate(T):
        if t < TB:
            Sa[i] = ag * S * (1 + t / TB * (2.5 - 1))
        elif t < TC:
            Sa[i] = ag * S * 2.5
        elif t < TD:
            Sa[i] = ag * S * 2.5 * TC / t
        else:
            Sa[i] = ag * S * 2.5 * TC * TD / t**2
    return T, Sa
