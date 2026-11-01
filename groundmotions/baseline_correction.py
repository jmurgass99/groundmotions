"""Correccion de linea base por ajuste lineal de la cola de la velocidad.

Procedimiento (``park_otsuka``): resta la media de la aceleracion, integra
la velocidad (trapecios), ajusta una recta a la velocidad en la cola del
registro (desde ``t1_pct``·n) y resta su pendiente, constante, a la
aceleracion. Reduce la deriva de la velocidad; la velocidad final queda en
la ordenada en el origen de esa recta, no en cero, y el desplazamiento no se
corrige aparte.

La atribucion historica del nombre («Park & Otsuka», 1965 o 1995 segun el
modulo) no se ha podido contrastar con una publicacion: se conserva el
nombre de la funcion por compatibilidad, no como cita.
"""
from __future__ import annotations

from dataclasses import dataclass


def _mean(xs: list[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def remove_mean(acc: list[float]) -> list[float]:
    m = _mean(acc)
    return [a - m for a in acc]


def polyfit_linear(t: list[float], y: list[float]) -> tuple[float, float]:
    """Ajuste lineal y = a*t + b por minimos cuadrados (pure python)."""
    n = len(t)
    if n < 2:
        return 0.0, 0.0
    sx = sum(t)
    sy = sum(y)
    sxy = sum(ti * yi for ti, yi in zip(t, y))
    sx2 = sum(ti * ti for ti in t)
    den = n * sx2 - sx * sx
    if abs(den) < 1e-15:
        return 0.0, sy / n
    a = (n * sxy - sx * sy) / den
    b = (sy - a * sx) / n
    return a, b


def integrate_trapz(y: list[float], dt: float) -> list[float]:
    res = [0.0]
    for i in range(1, len(y)):
        res.append(res[-1] + 0.5 * (y[i] + y[i - 1]) * dt)
    return res


@dataclass(frozen=True)
class BaselineCorrectionResult:
    acc_corr: list[float]
    vel_corr: list[float]
    disp_corr: list[float]
    drift_v_initial: float
    drift_d_initial: float


def park_otsuka(acc: list[float], dt: float, t1_pct: float = 0.6) -> BaselineCorrectionResult:
    """Resta a la aceleracion la pendiente de la recta ajustada a la cola de la velocidad.

    ``acc`` y el resultado en las mismas unidades; ``t1_pct`` es la fraccion
    del registro donde empieza la cola ajustada. Ver el docstring del modulo.
    """
    n = len(acc)
    t = [i * dt for i in range(n)]
    acc0 = remove_mean(acc)
    vel = integrate_trapz(acc0, dt)
    disp = integrate_trapz(vel, dt)
    drift_v0 = vel[-1]
    drift_d0 = disp[-1]
    
    # Ajuste lineal sobre la cola de la velocidad (que equivale a un ajuste cuadrático en desplazamiento)
    # v_drift(t) = a_vel * t + b_vel -> a_drift(t) = a_vel (constante)
    i_split = int(t1_pct * n)
    a_vel, b_vel = polyfit_linear(t[i_split:], vel[i_split:])
    
    # Restamos la deriva de la aceleración física (segunda derivada del desplazamiento de deriva)
    acc_corr = [a - a_vel for a in acc0]
    
    # Integramos la aceleración corregida para obtener velocidad y desplazamiento estrictamente consistentes
    vel_corr = integrate_trapz(acc_corr, dt)
    disp_corr = integrate_trapz(vel_corr, dt)
    
    return BaselineCorrectionResult(acc_corr, vel_corr, disp_corr, drift_v0, drift_d0)


__all__ = ["polyfit_linear", "remove_mean", "integrate_trapz",
           "park_otsuka", "BaselineCorrectionResult"]
