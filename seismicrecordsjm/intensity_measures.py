# -*- coding: utf-8 -*-
"""Medidas de intensidad de movimientos sismicos.

  - Intensidad de Arias  Ia = (pi/2g)·∫ a(t)^2 dt   (Arias 1970)
  - Husid + duracion significativa D5-95 / D5-75 (Trifunac & Brady 1975)
  - CAV = ∫ |a(t)| dt   (velocidad absoluta acumulada, EPRI)
  - a_rms en la ventana significativa

Entrada: serie de aceleracion (en g o m/s2) y paso de tiempo dt (s). Si la
aceleracion esta en g, pasar ``g_units=True`` para convertir internamente.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Sequence, Tuple

_G = 9.81  # m/s2


def _to_ms2(accel: Sequence[float], g_units: bool) -> List[float]:
    return [a * _G for a in accel] if g_units else list(accel)


def arias_intensity(accel: Sequence[float], dt: float, g_units: bool = True) -> float:
    """Intensidad de Arias Ia (m/s). Ia = (pi/2g)·∫a^2 dt (trapezoidal)."""
    a = _to_ms2(accel, g_units)
    integ = _trapz([x * x for x in a], dt)
    return math.pi / (2.0 * _G) * integ


def husid(accel: Sequence[float], dt: float, g_units: bool = True) -> List[float]:
    """Funcion de Husid normalizada H(t) en [0,1] (energia acumulada de Arias)."""
    a = _to_ms2(accel, g_units)
    sq = [x * x for x in a]
    cum = _cumtrapz(sq, dt)
    total = cum[-1] if cum else 0.0
    if total <= 0:
        return [0.0 for _ in cum]
    return [c / total for c in cum]


def significant_duration(accel: Sequence[float], dt: float,
                         lo: float = 0.05, hi: float = 0.95,
                         g_units: bool = True) -> float:
    """Duracion significativa D(lo-hi) (s): intervalo entre los umbrales de Husid."""
    h = husid(accel, dt, g_units)
    t_lo = _crossing_time(h, dt, lo)
    t_hi = _crossing_time(h, dt, hi)
    return max(t_hi - t_lo, 0.0)


def cav(accel: Sequence[float], dt: float, g_units: bool = True) -> float:
    """Velocidad absoluta acumulada CAV = ∫|a| dt (m/s)."""
    a = _to_ms2(accel, g_units)
    return _trapz([abs(x) for x in a], dt)


def arms_significant(accel: Sequence[float], dt: float, g_units: bool = True) -> float:
    """Aceleracion RMS en la ventana significativa D5-95 (m/s2)."""
    a = _to_ms2(accel, g_units)
    h = husid(accel, dt, g_units)
    i_lo = _crossing_index(h, 0.05)
    i_hi = _crossing_index(h, 0.95)
    window = a[i_lo:i_hi + 1]
    if not window:
        return 0.0
    return math.sqrt(sum(x * x for x in window) / len(window))


# --- utilidades de integracion ---

def _trapz(y: List[float], dt: float) -> float:
    if len(y) < 2:
        return 0.0
    return dt * (sum(y) - 0.5 * (y[0] + y[-1]))


def _cumtrapz(y: List[float], dt: float) -> List[float]:
    out = [0.0]
    acc = 0.0
    for i in range(1, len(y)):
        acc += 0.5 * (y[i] + y[i - 1]) * dt
        out.append(acc)
    return out


def _crossing_index(h: List[float], level: float) -> int:
    for i, v in enumerate(h):
        if v >= level:
            return i
    return len(h) - 1


def _crossing_time(h: List[float], dt: float, level: float) -> float:
    return _crossing_index(h, level) * dt


__all__ = [
    "arias_intensity", "husid", "significant_duration", "cav", "arms_significant",
]
