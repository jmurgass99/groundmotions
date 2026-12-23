"""Detección de registros repetidos en un lote.

La media de un lote supone acelerogramas distintos: el mismo registro repetido,
aunque lleve otro factor de escala o el signo cambiado, no añade información y
pesa doble. Se comparan las formas de onda normalizadas por su pico; no se
detectan copias recortadas, filtradas o remuestreadas (para eso está
:func:`groundmotions.cross_correlation.cross_correlate`).
"""
from __future__ import annotations

import numpy as np

#: Diferencia máxima entre formas normalizadas (cubre el redondeo de AT2 y CSV).
_TOL = 1e-4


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
        first = next((j for j in unique if same_waveform(records[j], rec)), None)
        if first is None:
            unique.append(i)
        else:
            out[i] = first
    return out


__all__ = ["same_waveform", "find_duplicates"]
