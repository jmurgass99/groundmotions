"""
services/scaling.py — Servicio funcional de escalado espectral / pico.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Literal, Sequence

from ..exceptions import ScalingError

_LOG = logging.getLogger("seismicrecordsjm")

ScalingMethod = Literal["uniform", "peak"]


@dataclass(frozen=True)
class ScalingInput:
    """Entrada para :func:`compute_scale_factor`."""

    record: Any  # SeismicRecord
    target_T: Sequence[float]
    target_Sa: Sequence[float]
    T_low: float = 0.2
    T_high: float = 2.0
    SF_min: float = 0.25
    SF_max: float = 4.0
    method: ScalingMethod = "uniform"
    n_points: int = 50


@dataclass(frozen=True)
class ScalingResult:
    """Resultado del calculo del factor de escalado."""

    method: ScalingMethod
    SF: float
    SF_clipped: float
    within_limits: bool
    extras: dict


def compute_scale_factor(inp: ScalingInput) -> ScalingResult:
    """Calcula el factor de escalado segun el metodo solicitado.

    Lanza :class:`ScalingError` si el objetivo es invalido o el calculo
    es indeterminado (PGA cero, espectro nulo).
    """
    import numpy as np
    from ..scaling import SpectralScaler

    target_T = np.asarray(inp.target_T, dtype=float)
    target_Sa = np.asarray(inp.target_Sa, dtype=float)

    if target_T.size < 2 or target_Sa.size != target_T.size:
        raise ScalingError("target_T y target_Sa deben tener igual tamano >= 2")
    if inp.T_low <= 0 or inp.T_high <= inp.T_low:
        raise ScalingError("Rango [T_low, T_high] invalido")
    if not (inp.SF_min > 0 and inp.SF_max > inp.SF_min):
        raise ScalingError("Limites SF_min/SF_max invalidos")

    scaler = SpectralScaler(
        target_T=target_T,
        target_Sa=target_Sa,
        T_low=inp.T_low,
        T_high=inp.T_high,
        SF_min=inp.SF_min,
        SF_max=inp.SF_max,
    )

    _LOG.debug("compute_scale_factor method=%s T=[%g,%g]",
               inp.method, inp.T_low, inp.T_high)

    if inp.method == "uniform":
        d = scaler.scale_factor_uniform(inp.record, n_points=inp.n_points)
    elif inp.method == "peak":
        d = scaler.scale_factor_peak(inp.record)
    else:
        raise ScalingError(f"Metodo de escalado desconocido: {inp.method!r}")

    if "error" in d:
        raise ScalingError(d["error"])

    SF = float(d.get("SF", 1.0))
    SF_clipped = float(d.get("SF_clipped", SF))
    return ScalingResult(
        method=inp.method,
        SF=SF,
        SF_clipped=SF_clipped,
        within_limits=bool(d.get("within_limits", abs(SF - SF_clipped) < 1e-6)),
        extras={k: v for k, v in d.items() if k not in {"SF", "SF_clipped", "within_limits"}},
    )
