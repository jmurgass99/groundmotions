"""
Procesamiento de señales sísmicas:
    - Filtros Butterworth pasa-alto/pasa-bajo
    - Corrección de línea base (Park-Otsuka 1965)
    - Espectro Newmark-Hall (1982)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np


def butterworth_filter(signal: np.ndarray, dt_s: float,
                         cutoff_Hz: float | tuple[float, float],
                         order: int = 4,
                         kind: Literal["lowpass", "highpass", "bandpass"] = "bandpass"
                         ) -> np.ndarray:
    """Filtra una señal sísmica. Requiere scipy.signal."""
    try:
        from scipy.signal import butter, filtfilt
    except ImportError as exc:
        raise RuntimeError("scipy.signal requerido") from exc

    nyq = 0.5 / dt_s
    if kind == "bandpass":
        if not isinstance(cutoff_Hz, tuple):
            raise ValueError("bandpass requiere tuple (low, high)")
        Wn = (cutoff_Hz[0] / nyq, cutoff_Hz[1] / nyq)
    else:
        if isinstance(cutoff_Hz, tuple):
            raise ValueError(f"{kind} requiere scalar")
        Wn = cutoff_Hz / nyq
    b, a = butter(order, Wn, btype=kind)
    return filtfilt(b, a, signal)


def baseline_correction(signal: np.ndarray, dt_s: float,
                          polynomial_order: int = 1) -> np.ndarray:
    """Corrige drift por integración doble (acel → vel → desp).

    Resta una recta (orden 1) o polinomio a la señal para forzar que
    la velocidad final sea aprox cero.
    """
    n = signal.size
    t = np.arange(n) * dt_s
    # Fit polynomial al velocity integrado
    vel = np.cumsum(signal) * dt_s
    poly = np.polyfit(t, vel, polynomial_order)
    drift_vel = np.polyval(poly, t)
    drift_acel = np.gradient(drift_vel, dt_s)
    return signal - drift_acel


def newmark_hall_spectrum(periods: np.ndarray,
                            PGA_g: float, PGV_cm_s: float,
                            PGD_cm: float,
                            damping: float = 0.05) -> np.ndarray:
    """Espectro tripartita Newmark-Hall (1982).

    Regiones por periodo:
        T < 0.03 s     → Sa ≈ PGA
        0.125 < T < 0.5 s → Sa = α_a · PGA · (T_max/T)^... (amplificación)
        0.5 < T < 4 s  → Sv = α_v · PGV (constante)
        T > 4 s        → Sd = α_d · PGD (constante)
    """
    g = 9.80665
    PGA = PGA_g * g  # m/s²
    PGV = PGV_cm_s / 100.0  # m/s
    PGD = PGD_cm / 100.0  # m

    # Factores de amplificación Newmark-Hall (5% damping, mediana)
    alpha_a = 2.12
    alpha_v = 1.65
    alpha_d = 1.39

    Sa = np.zeros_like(periods, dtype=float)
    for i, T in enumerate(periods):
        if T < 0.03:
            Sa[i] = PGA
        elif T < 0.125:
            # Transición lineal
            Sa[i] = PGA + (alpha_a * PGA - PGA) * (T - 0.03) / 0.095
        elif T < 0.5:
            Sa[i] = alpha_a * PGA  # región acel constante
        elif T < 4.0:
            # Velocidad constante: Sa = (2π/T) · Sv
            Sv = alpha_v * PGV
            Sa[i] = (2 * np.pi / T) * Sv
        else:
            # Desplazamiento constante: Sa = (2π/T)² · Sd
            Sd = alpha_d * PGD
            Sa[i] = (2 * np.pi / T) ** 2 * Sd
    return Sa


__all__ = ["butterworth_filter", "baseline_correction", "newmark_hall_spectrum"]
