"""
Cross-correlation entre acelerogramas — detección de duplicados y
desfases temporales entre registros similares.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class CrossCorrResult:
    max_corr: float          # coeficiente máximo (-1 a 1)
    lag_samples: int         # lag en muestras
    lag_seconds: float
    is_duplicate: bool       # max_corr > 0.95
    is_similar: bool         # max_corr > 0.7


def cross_correlate(a: np.ndarray, b: np.ndarray, dt_s: float,
                     normalize: bool = True) -> CrossCorrResult:
    """Devuelve correlación + lag de máximo solapamiento."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    # Se recorta ANTES de normalizar. Antes se normalizaba cada señal con su
    # propia longitud y luego se recortaba: con longitudes distintas el
    # «coeficiente» salía fuera de [-1, 1] (El Centro frente a sus primeros
    # 25 s: +1,40).
    n = min(len(a), len(b))
    a, b = a[:n], b[:n]
    if normalize:
        a = (a - a.mean()) / max(a.std(), 1e-9)
        b = (b - b.mean()) / max(b.std(), 1e-9)
    corr = np.correlate(a, b, mode="full") / n
    lags = np.arange(-n + 1, n)
    idx = int(np.argmax(np.abs(corr)))
    return CrossCorrResult(
        max_corr=float(corr[idx]),
        lag_samples=int(lags[idx]),
        lag_seconds=float(lags[idx] * dt_s),
        is_duplicate=abs(corr[idx]) > 0.95,
        is_similar=abs(corr[idx]) > 0.7,
    )


__all__ = ["CrossCorrResult", "cross_correlate"]
