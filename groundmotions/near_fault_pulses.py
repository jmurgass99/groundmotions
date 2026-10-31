"""
Generador de pulsos de velocidad (near-fault directivity) — Mavroeidis
& Papageorgiou (2003) wavelet.

v(t) = (Vp/2) · [1 + cos(2π·f_p·(t-t_o)/γ)] · cos(2π·f_p·(t-t_o)+ν)
con γ = número de ciclos significativos (1.5-2 típico).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class PulseInput:
    Vp_m_per_s: float = 1.0
    fp_Hz: float = 0.5
    n_cycles: float = 1.5            # γ
    phase_rad: float = 0.0           # ν
    duration_s: float = 10.0
    dt_s: float = 0.01


@dataclass(frozen=True)
class PulseResult:
    t_s: np.ndarray
    velocity_m_per_s: np.ndarray
    acceleration_m_per_s2: np.ndarray


def mavroeidis_papageorgiou_pulse(inp: PulseInput) -> PulseResult:
    t = np.arange(0, inp.duration_s + inp.dt_s, inp.dt_s)
    t0 = inp.duration_s / 2.0
    gamma = inp.n_cycles
    window = (gamma / (2 * inp.fp_Hz))
    tau = t - t0
    mask = np.abs(tau) <= window
    v = np.zeros_like(t)
    v[mask] = (inp.Vp_m_per_s / 2.0) * (
        1 + np.cos(2 * np.pi * inp.fp_Hz * tau[mask] / gamma)
    ) * np.cos(2 * np.pi * inp.fp_Hz * tau[mask] + inp.phase_rad)
    a = np.gradient(v, inp.dt_s)
    return PulseResult(t_s=t, velocity_m_per_s=v, acceleration_m_per_s2=a)


__all__ = ["PulseInput", "PulseResult", "mavroeidis_papageorgiou_pulse"]
