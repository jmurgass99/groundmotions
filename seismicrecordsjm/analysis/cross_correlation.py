"""
Cross-correlation entre registros sismicos para deteccion de duplicados.

Calcula el coeficiente de correlacion cruzada normalizado entre dos
``SeismicRecord`` y permite buscar duplicados en una lista de registros.

Metodo
------
Correlacion cruzada normalizada via ``numpy.correlate`` (mode='full'),
normalizada por la energia de ambas senales (sqrt(sum(a^2)*sum(b^2))).
Cuando los registros tienen distinto dt, el de mayor dt se interpola
al dt mas fino antes de correlacionar.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from seismicrecordsjm.record import SeismicRecord


def _resample_to_dt(accel: np.ndarray, dt_old: float,
                    dt_new: float) -> np.ndarray:
    """Interpola linealmente *accel* de *dt_old* a *dt_new*."""
    n_old = len(accel)
    t_old = np.arange(n_old) * dt_old
    duration = t_old[-1]
    t_new = np.arange(0, duration + dt_new * 0.5, dt_new)
    return np.interp(t_new, t_old, accel)


def cross_correlate(record_a: "SeismicRecord",
                    record_b: "SeismicRecord") -> float:
    """Coeficiente de correlacion cruzada normalizado (0--1).

    Parameters
    ----------
    record_a, record_b : SeismicRecord
        Registros a comparar.

    Returns
    -------
    float
        Maximo valor absoluto de la correlacion cruzada normalizada,
        en el rango [0, 1].  1.0 indica senales identicas (o escaladas /
        invertidas).
    """
    a = np.asarray(record_a.accel, dtype=float)
    b = np.asarray(record_b.accel, dtype=float)

    dt_a = record_a.dt
    dt_b = record_b.dt

    # Si los dt difieren, interpolar al dt mas fino.
    if not np.isclose(dt_a, dt_b, rtol=1e-6):
        dt_fine = min(dt_a, dt_b)
        a = _resample_to_dt(a, dt_a, dt_fine)
        b = _resample_to_dt(b, dt_b, dt_fine)

    # Recortar a la longitud comun mas corta.
    n = min(len(a), len(b))
    a = a[:n]
    b = b[:n]

    # Quitar media (correlacion de Pearson).
    a = a - a.mean()
    b = b - b.mean()

    # Energia.
    energy_a = float(np.sum(a ** 2))
    energy_b = float(np.sum(b ** 2))
    denom = np.sqrt(energy_a * energy_b)

    if denom < 1e-15:
        return 0.0

    corr = np.correlate(a, b, mode="full") / denom
    return float(np.max(np.abs(corr)))


def find_duplicates(
    records: list["SeismicRecord"],
    threshold: float = 0.95,
) -> list[tuple[int, int, float]]:
    """Encuentra pares duplicados en una lista de registros.

    Parameters
    ----------
    records : list[SeismicRecord]
        Lista de registros a comparar.
    threshold : float
        Umbral de correlacion para considerar duplicado (default 0.95).

    Returns
    -------
    list[tuple[int, int, float]]
        Lista de tuplas ``(indice_a, indice_b, coeficiente)`` donde
        ``coeficiente >= threshold``.
    """
    duplicates: list[tuple[int, int, float]] = []
    n = len(records)
    for i in range(n):
        for j in range(i + 1, n):
            coeff = cross_correlate(records[i], records[j])
            if coeff >= threshold:
                duplicates.append((i, j, coeff))
    return duplicates


__all__ = ["cross_correlate", "find_duplicates"]
