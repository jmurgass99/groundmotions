"""
Procesamiento de señales sísmicas:
    - Filtros Butterworth pasa-alto/pasa-bajo/pasa-banda (``scipy.signal``)
    - Corrección de línea base por ajuste polinómico de la velocidad
    - Espectro elástico de Newmark-Hall (1982) a partir de PGA, PGV y PGD
"""
from __future__ import annotations

from typing import Literal

import numpy as np


def butterworth_filter(signal: np.ndarray, dt_s: float,
                         cutoff_Hz: float | tuple[float, float],
                         order: int = 4,
                         kind: Literal["lowpass", "highpass", "bandpass"] = "bandpass"
                         ) -> np.ndarray:
    """Filtra una señal sísmica (Butterworth de fase cero, ``filtfilt``). Requiere scipy.signal."""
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
    """Corrige la deriva ajustando un polinomio a la velocidad integrada.

    Integra la aceleración (suma rectangular), ajusta por mínimos cuadrados
    un polinomio de grado ``polynomial_order`` a la velocidad en TODO el
    registro y resta a la aceleración la derivada de ese polinomio. Con
    grado 1 se resta una constante (la pendiente de la recta de velocidad).
    No anula la velocidad final exactamente ni corrige el desplazamiento.
    """
    n = signal.size
    t = np.arange(n) * dt_s
    # Fit polynomial al velocity integrado
    vel = np.cumsum(signal) * dt_s
    poly = np.polyfit(t, vel, polynomial_order)
    drift_vel = np.polyval(poly, t)
    drift_acel = np.gradient(drift_vel, dt_s)
    return signal - drift_acel


#: Coeficientes de amplificación de Newmark y Hall (1982): α = c + d·ln(ξ[%]).
#: Columnas (c, d) para la mediana (50 %) y la mediana más una desviación
#: típica (84,1 %). Con ξ = 5 % la mediana da α_A = 2,12, α_V = 1,65 y
#: α_D = 1,39. Fuente: Newmark y Hall (1982); coeficientes contrastados con una
#: reproducción docente en línea («Elastic design spectrum», brainkart.com).
#: El localizador en Chopra, *Dynamics of Structures* (§6.9), no se ha contrastado.
_NH_COEFFS = {
    50.0: {"A": (3.21, -0.68), "V": (2.31, -0.41), "D": (1.82, -0.27)},
    84.1: {"A": (4.38, -1.04), "V": (3.38, -0.67), "D": (2.73, -0.45)},
}
#: Periodos de transición de la construcción de Newmark-Hall [s]:
#: Sa = PGA hasta Ta = 1/33 s, rampa log-log hasta Tb = 1/8 s, y en
#: desplazamientos rampa log-log de α_D·PGD (Te = 10 s) a PGD (Tf = 33 s).
_NH_TA, _NH_TB, _NH_TE, _NH_TF = 1.0 / 33.0, 1.0 / 8.0, 10.0, 33.0


def newmark_hall_amplification(damping: float = 0.05,
                               percentile: float = 50.0) -> dict[str, float]:
    """Factores α_A, α_V, α_D de Newmark-Hall para un amortiguamiento dado.

    ``damping`` en fracción (0,05 = 5 %); ``percentile`` 50 (mediana) u 84,1.
    """
    if not damping > 0:
        raise ValueError("damping debe ser > 0 (ln de ξ en %)")
    try:
        coeffs = _NH_COEFFS[float(percentile)]
    except KeyError:
        raise ValueError(f"percentile debe ser 50 u 84.1, no {percentile!r}") from None
    xi_pct = 100.0 * damping
    return {k: c + d * float(np.log(xi_pct)) for k, (c, d) in coeffs.items()}


def newmark_hall_spectrum(periods: np.ndarray,
                            PGA_g: float, PGV_cm_s: float,
                            PGD_cm: float,
                            damping: float = 0.05,
                            percentile: float = 50.0) -> np.ndarray:
    """Espectro elástico de pseudo-aceleración de Newmark-Hall (1982) [m/s²].

    Construcción de Newmark y Hall (1982):

    * T ≤ 1/33 s: Sa = PGA; entre 1/33 y 1/8 s, recta en escala log-log
      hasta α_A·PGA.
    * 1/8 s ≤ T ≤ 10 s: Sa = mín(α_A·PGA, ω·α_V·PGV, ω²·α_D·PGD). Las
      esquinas T_c = 2π·α_V·PGV/(α_A·PGA) y T_d = 2π·α_D·PGD/(α_V·PGV)
      salen de las intersecciones, no son fijas.
    * 10 s < T < 33 s: S_d pasa en log-log de α_D·PGD a PGD; T ≥ 33 s: S_d = PGD.

    Antes las esquinas estaban fijas en 0,5 s y 4 s (el espectro saltaba en
    0,5 s cuando T_c ≠ 0,5 s), la rampa corta era lineal y ``damping`` no
    se usaba. Los factores α dependen de ``damping`` y ``percentile``
    (ver :func:`newmark_hall_amplification`).
    """
    g = 9.80665
    PGA = PGA_g * g          # m/s²
    PGV = PGV_cm_s / 100.0   # m/s
    PGD = PGD_cm / 100.0     # m
    alpha = newmark_hall_amplification(damping, percentile)
    a_A = alpha["A"] * PGA
    v_V = alpha["V"] * PGV
    d_D = alpha["D"] * PGD

    def _bounded(T: float) -> float:
        w = 2.0 * np.pi / T
        return min(a_A, w * v_V, w * w * d_D)

    periods = np.asarray(periods, dtype=float)
    Sa = np.zeros_like(periods, dtype=float)
    for i, T in enumerate(periods):
        if T <= _NH_TA:
            Sa[i] = PGA
        elif T < _NH_TB:
            s_b = _bounded(_NH_TB)
            x = np.log(T / _NH_TA) / np.log(_NH_TB / _NH_TA)
            Sa[i] = float(np.exp(np.log(PGA) + x * (np.log(s_b) - np.log(PGA))))
        elif T <= _NH_TE:
            Sa[i] = _bounded(T)
        else:
            w = 2.0 * np.pi / T
            if T >= _NH_TF:
                Sd = PGD
            else:
                d_e = _bounded(_NH_TE) / (2.0 * np.pi / _NH_TE) ** 2
                x = np.log(T / _NH_TE) / np.log(_NH_TF / _NH_TE)
                Sd = float(np.exp(np.log(d_e) + x * (np.log(PGD) - np.log(d_e))))
            Sa[i] = w * w * Sd
    return Sa


__all__ = ["butterworth_filter", "baseline_correction",
           "newmark_hall_amplification", "newmark_hall_spectrum"]
