"""Detección de registros repetidos en un lote.

La media de un lote supone acelerogramas distintos: el mismo registro repetido,
aunque lleve otro factor de escala o el signo cambiado, no añade información y
pesa doble. Dos registros son el mismo si sus formas de onda normalizadas
coinciden o si el máximo de su correlación cruzada, normalizada por la energía
total de cada uno, llega a ``MIN_CORRELATION``: así se reconocen también las
copias recortadas, filtradas, remuestreadas o desplazadas.

El umbral es de este paquete, no de una norma. En nueve registros reales, entre
registros distintos (incluidas las dos horizontales de una estación) el máximo
fue 0,41; las copias recortadas a D5-95 dan 0,95 y las filtradas a 0,1-25 Hz
más de 0,99 en ocho de ellos. Se escapan las copias que pierden más del 19 % de
la energía, como un filtrado fuerte de un registro con mucha alta frecuencia.
"""
from __future__ import annotations

import numpy as np
from scipy.signal import fftconvolve

#: Diferencia máxima entre formas normalizadas (cubre el redondeo de AT2 y CSV).
_TOL = 1e-4

#: Correlación a partir de la cual dos registros se consideran el mismo.
MIN_CORRELATION = 0.90


def _centred(rec, dt: float) -> np.ndarray:
    """Aceleración sin media, interpolada linealmente a ``dt``."""
    a = np.asarray(rec.accel, dtype=float)
    if not np.isclose(rec.dt, dt, rtol=1e-6):
        n = int(round((a.size - 1) * rec.dt / dt)) + 1
        a = np.interp(np.arange(n) * dt, np.arange(a.size) * rec.dt, a)
    return a - a.mean()


def max_correlation(a, b) -> float:
    """Máximo de |correlación cruzada| para cualquier retardo, entre 0 y 1."""
    dt = min(a.dt, b.dt)
    x, y = _centred(a, dt), _centred(b, dt)
    norm = float(np.sqrt((x @ x) * (y @ y)))
    if norm == 0.0:
        return 0.0
    return float(np.max(np.abs(fftconvolve(x, y[::-1])))) / norm


def is_same_record(a, b) -> bool:
    """True si ``b`` es ``a`` escalado, recortado, filtrado o remuestreado."""
    return same_waveform(a, b) or max_correlation(a, b) >= MIN_CORRELATION


def same_waveform(a, b) -> bool:
    """True si ``b`` es ``a`` multiplicado por una constante, con el mismo Δt."""
    x, y = a.accel, b.accel
    if x.size != y.size or x.size == 0 or not np.isclose(a.dt, b.dt, rtol=1e-6):
        return False
    i = int(np.argmax(np.abs(x)))
    if x[i] == 0.0 or y[i] == 0.0:
        return not x.any() and not y.any()
    return bool(np.max(np.abs(x / x[i] - y / y[i])) < _TOL)


def find_duplicates(records: list) -> dict[int, int]:
    """{índice del repetido: índice de su primera aparición}."""
    unique: list[int] = []
    out: dict[int, int] = {}
    for i, rec in enumerate(records):
        first = next((j for j in unique if is_same_record(records[j], rec)), None)
        if first is None:
            unique.append(i)
        else:
            out[i] = first
    return out


__all__ = ["MIN_CORRELATION", "max_correlation", "is_same_record", "same_waveform", "find_duplicates"]
