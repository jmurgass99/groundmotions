"""
Escalado uniforme hacia un espectro objetivo (``match_to_target``).

A pesar del nombre del módulo, NO es un ajuste espectral: multiplica el
acelerograma entero por la mediana del cociente Sa_objetivo/Sa_registro
en los periodos dados. No cambia la forma del espectro ni el contenido en
frecuencia; tras la primera iteración la mediana vale 1 y las siguientes
no mejoran nada, así que ``converged`` solo indica si la forma del registro
ya cabía en la tolerancia. Sa sale de ``ResponseSpectrum``
(subpasos hasta T/50), en las unidades del acelerograma.

Para un ajuste que cambia la forma del espectro (ganancia en el dominio de
la frecuencia) usa :func:`groundmotions.matching.spectral_match`; para un
ajuste por ondículas de producción, RspMatch o equivalente.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

import numpy as np

from .record import SeismicRecord
from .spectra import ResponseSpectrum


@dataclass(frozen=True)
class SpectralMatchInput:
    accelerogram: np.ndarray
    dt_s: float
    periods: np.ndarray
    target_Sa: np.ndarray
    damping: float = 0.05
    max_iterations: int = 5
    tolerance_rel: float = 0.10


@dataclass(frozen=True)
class SpectralMatchResult:
    scaled_accelerogram: np.ndarray
    scale_factor: float
    max_error: float
    iterations: int
    converged: bool
    achieved_Sa: np.ndarray


def _compute_Sa(ag: np.ndarray, dt: float, periods: np.ndarray,
                 zeta: float) -> np.ndarray:
    """Pseudo-Sa con ``ResponseSpectrum``, en las unidades del acelerograma."""
    ag = np.asarray(ag, dtype=float)
    record = SeismicRecord(np.arange(ag.size) * dt, ag)
    return ResponseSpectrum(record, periods, xi=zeta).Sa


def match_to_target(inp: SpectralMatchInput) -> SpectralMatchResult:
    """Escala uniformemente por la mediana de Sa_objetivo/Sa (ver docstring del módulo)."""
    ag = np.asarray(inp.accelerogram, dtype=float)
    scale = 1.0
    Sa = _compute_Sa(ag, inp.dt_s, inp.periods, inp.damping)
    last_err = 1.0
    iters = 0
    for k in range(inp.max_iterations):
        iters = k + 1
        # Ratio promedio en el rango de periodos
        ratios = inp.target_Sa / np.where(Sa > 0, Sa, 1e-9)
        new_scale = float(np.median(ratios))
        scale *= new_scale
        ag = ag * new_scale
        Sa = _compute_Sa(ag, inp.dt_s, inp.periods, inp.damping)
        err = float(np.max(np.abs(Sa - inp.target_Sa) / np.maximum(inp.target_Sa, 1e-9)))
        last_err = err
        if err < inp.tolerance_rel:
            return SpectralMatchResult(
                scaled_accelerogram=ag, scale_factor=scale, max_error=err,
                iterations=iters, converged=True, achieved_Sa=Sa,
            )
    return SpectralMatchResult(
        scaled_accelerogram=ag, scale_factor=scale, max_error=last_err,
        iterations=iters, converged=False, achieved_Sa=Sa,
    )


__all__ = ["SpectralMatchInput", "SpectralMatchResult", "match_to_target"]
