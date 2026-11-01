"""
services/spectrum.py — Servicio funcional para el calculo de espectros de
respuesta elasticos a partir de un acelerograma.
"""
from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field
from typing import Any, Sequence

from ..exceptions import RecordError

_LOG = logging.getLogger("groundmotions")
log = logging.getLogger("groundmotions.spectrum")


@dataclass(frozen=True)
class SpectrumInput:
    """Entrada para :func:`compute_spectrum`."""

    record: Any  # SeismicRecord
    T_array: Sequence[float] | None = None
    T_min: float = 0.05
    T_max: float = 4.0
    n_T: int = 100
    xi: float = 0.05


@dataclass(frozen=True)
class SpectrumResult:
    """Resultado del calculo del espectro."""

    T: list[float]
    Sa_g: list[float]
    Sd_m: list[float]
    xi: float
    PGA_g: float
    Sa_max_g: float
    T_at_Sa_max: float


def _periods(inp: SpectrumInput) -> list[float]:
    import numpy as np
    if inp.T_array is not None:
        return list(np.asarray(inp.T_array, dtype=float))
    if inp.n_T < 2:
        raise RecordError("n_T debe ser >= 2")
    if inp.T_min <= 0 or inp.T_max <= inp.T_min:
        raise RecordError("T_min > 0 y T_max > T_min requeridos")
    return list(np.linspace(inp.T_min, inp.T_max, inp.n_T))


def compute_spectrum(inp: SpectrumInput) -> SpectrumResult:
    """Calcula el espectro de respuesta elastico (Newmark-beta lineal).

    Si el numero de periodos es muy grande la integracion es costosa;
    el logger emite una advertencia para registros largos.
    """
    import numpy as np
    from ..spectra import ResponseSpectrum

    T = _periods(inp)
    if len(T) > 200 and len(inp.record.accel) > 2000:
        _LOG.warning(
            "compute_spectrum: %d periodos x %d puntos puede ser lento",
            len(T), len(inp.record.accel),
        )

    rs = ResponseSpectrum(inp.record, np.asarray(T, dtype=float), xi=inp.xi)
    Sa = np.asarray(rs.Sa, dtype=float)
    Sd = np.asarray(rs.Sd, dtype=float)
    idx_max = int(np.argmax(Sa)) if Sa.size else 0
    return SpectrumResult(
        T=[float(t) for t in T],
        Sa_g=[float(v) for v in Sa],
        Sd_m=[float(v) for v in Sd],
        xi=float(inp.xi),
        PGA_g=float(inp.record.PGA()),
        Sa_max_g=float(Sa[idx_max]) if Sa.size else 0.0,
        T_at_Sa_max=float(T[idx_max]) if Sa.size else 0.0,
    )


# ============================================================================
# Pipeline build_response_spectrum — Newmark-beta SDOF iterado sobre T_range.
# Basado en HW1 UPC (Murgas Jesus deliverable 1): El Centro + L'Aquila.
# ============================================================================


@dataclass(frozen=True)
class ResponseSpectrumInput:
    """Inputs para generar el espectro de respuesta desde un time-history."""

    record_accel: tuple[float, ...]    # m/s^2 (NO g!)
    dt: float                           # s
    T_range: tuple[float, ...]          # periodos en s a evaluar
    damping_ratio: float = 0.05         # xi tipico 5%
    substep: bool = False               # si True, subdivide dt hasta h <= T/50 con interpolacion lineal


@dataclass(frozen=True)
class ResponseSpectrumResult:
    """Espectros Sa/Sv/Sd/PSa/PSv para el record."""

    T: tuple[float, ...]                # s
    Sa: tuple[float, ...]               # m/s^2 (max abs aceleracion TOTAL)
    Sv: tuple[float, ...]               # m/s
    Sd: tuple[float, ...]               # m
    PSa: tuple[float, ...]              # pseudo-aceleracion omega^2 * Sd
    PSv: tuple[float, ...]              # pseudo-velocidad omega * Sd
    notes: list[str] = field(default_factory=list)


def _newmark_sdof(ag, dt: float, omega: float, xi: float,
                  beta: float = 0.25, gamma: float = 0.5,
                  substep: bool = False):
    """Newmark-beta SDOF de masa unitaria.

    Resuelve: u_ddot + 2*xi*omega*u_dot + omega^2*u = -ag(t)
    Returns: (Sd, Sv, Sa) — maximos absolutos de desp., vel., accel TOTAL.
    """
    import numpy as np

    if substep and omega > 0:
        T_val = 2.0 * math.pi / omega
        n_sub = max(1, int(math.ceil(dt / (T_val / 50.0) - 1e-9)))
        if n_sub > 1:
            t_old = np.arange(len(ag)) * dt
            h = dt / n_sub
            t_new = np.arange(0.0, float(t_old[-1]) + 0.5 * h, h)
            ag = np.interp(t_new, t_old, ag)
            dt = h

    n = len(ag)
    m = 1.0
    c = 2.0 * xi * omega * m
    k = omega ** 2 * m

    u = np.zeros(n)
    v = np.zeros(n)
    a = np.zeros(n)
    a[0] = -ag[0]  # u_dot=0, u=0 inicialmente

    a0 = m / (beta * dt ** 2) + gamma * c / (beta * dt)
    a1 = m / (beta * dt) + (gamma / beta - 1.0) * c
    a2 = m * (0.5 / beta - 1.0) + dt * (0.5 * gamma / beta - 1.0) * c
    keff = k + a0

    for i in range(1, n):
        peff = -m * ag[i] + a0 * u[i - 1] + a1 * v[i - 1] + a2 * a[i - 1]
        u[i] = peff / keff
        v[i] = (
            (gamma / (beta * dt)) * (u[i] - u[i - 1])
            + (1.0 - gamma / beta) * v[i - 1]
            + dt * (1.0 - 0.5 * gamma / beta) * a[i - 1]
        )
        a[i] = (
            (u[i] - u[i - 1]) / (beta * dt ** 2)
            - v[i - 1] / (beta * dt)
            - (0.5 / beta - 1.0) * a[i - 1]
        )

    Sd = float(np.max(np.abs(u)))
    Sv = float(np.max(np.abs(v)))
    Sa = float(np.max(np.abs(a + ag)))  # accel TOTAL
    return Sd, Sv, Sa


def build_response_spectrum(inp: ResponseSpectrumInput) -> ResponseSpectrumResult:
    """Pipeline completo: itera Newmark SDOF para cada T en T_range."""
    import numpy as np

    ag = np.asarray(inp.record_accel, dtype=float)
    if len(ag) < 10:
        raise ValueError("record_accel debe tener al menos 10 puntos")
    if inp.dt <= 0:
        raise ValueError("dt debe ser > 0")

    T = np.asarray(inp.T_range, dtype=float)
    if np.any(T <= 0):
        raise ValueError("T_range debe contener solo valores > 0")

    omega = 2.0 * np.pi / T
    n_T = len(T)
    Sd = np.zeros(n_T)
    Sv = np.zeros(n_T)
    Sa = np.zeros(n_T)

    log.debug(
        "Computing response spectrum for %d periods (dt=%.4f, xi=%.3f)",
        n_T, inp.dt, inp.damping_ratio,
    )

    for i, w in enumerate(omega):
        Sd[i], Sv[i], Sa[i] = _newmark_sdof(
            ag, inp.dt, w, inp.damping_ratio, substep=inp.substep
        )

    PSa = omega ** 2 * Sd
    PSv = omega * Sd
    return ResponseSpectrumResult(
        T=tuple(float(t) for t in T),
        Sa=tuple(float(s) for s in Sa),
        Sv=tuple(float(s) for s in Sv),
        Sd=tuple(float(s) for s in Sd),
        PSa=tuple(float(s) for s in PSa),
        PSv=tuple(float(s) for s in PSv),
        notes=[
            "Newmark-beta gamma=0.5, beta=0.25 (unconditionally stable)",
            f"xi = {inp.damping_ratio * 100:.1f}%",
            f"{n_T} periodos evaluados, max |Sa| = {float(np.max(Sa)):.3f} m/s^2",
        ],
    )
