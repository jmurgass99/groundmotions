"""
Espectros de diseño EN 1998-1 (Eurocode 8) Tipo 1 y Tipo 2.

Implementa Sa(T) según §3.2.2.2 — elástico horizontal — para suelos
A, B, C, D, E.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np


# Parámetros §3.2.2.2 Tabla 3.2 y 3.3
_PARAMS_TYPE1 = {
    "A": dict(S=1.0,  TB=0.15, TC=0.4, TD=2.0),
    "B": dict(S=1.2,  TB=0.15, TC=0.5, TD=2.0),
    "C": dict(S=1.15, TB=0.20, TC=0.6, TD=2.0),
    "D": dict(S=1.35, TB=0.20, TC=0.8, TD=2.0),
    "E": dict(S=1.4,  TB=0.15, TC=0.5, TD=2.0),
}

_PARAMS_TYPE2 = {
    "A": dict(S=1.0,  TB=0.05, TC=0.25, TD=1.2),
    "B": dict(S=1.35, TB=0.05, TC=0.25, TD=1.2),
    "C": dict(S=1.5,  TB=0.10, TC=0.25, TD=1.2),
    "D": dict(S=1.8,  TB=0.10, TC=0.30, TD=1.2),
    "E": dict(S=1.6,  TB=0.05, TC=0.25, TD=1.2),
}


@dataclass(frozen=True)
class EC8SpectrumInput:
    ag_g: float                                  # PGA (g)
    soil_class: Literal["A", "B", "C", "D", "E"] = "B"
    spectrum_type: Literal[1, 2] = 1
    damping_correction_eta: float = 1.0          # η = √(10/(5+ζ%))
    importance_factor: float = 1.0


def Sa_EC8(T: float, inp: EC8SpectrumInput) -> float:
    """Espectro de respuesta elástico horizontal EN 1998-1 §3.2.2.2."""
    params = _PARAMS_TYPE1 if inp.spectrum_type == 1 else _PARAMS_TYPE2
    if inp.soil_class not in params:
        raise ValueError(f"soil_class debe ser {list(params)}")
    p = params[inp.soil_class]
    S, TB, TC, TD = p["S"], p["TB"], p["TC"], p["TD"]
    ag = inp.ag_g * 9.80665 * inp.importance_factor
    eta = inp.damping_correction_eta

    if 0 <= T < TB:
        return ag * S * (1.0 + (T / TB) * (eta * 2.5 - 1.0))
    if TB <= T <= TC:
        return ag * S * eta * 2.5
    if TC < T <= TD:
        return ag * S * eta * 2.5 * (TC / T)
    return ag * S * eta * 2.5 * (TC * TD / (T * T))


def spectrum_array(periods: np.ndarray, inp: EC8SpectrumInput) -> np.ndarray:
    return np.array([Sa_EC8(float(T), inp) for T in periods])


__all__ = ["EC8SpectrumInput", "Sa_EC8", "spectrum_array"]
