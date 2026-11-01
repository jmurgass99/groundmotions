"""Separación Semántica -> Malla Espectral (SpectralGridMapping) para GroundMotions.

Mapea bandas espectrales semánticas (`band_to_periods`) y pasos del registro sísmico
(`record_to_substeps`) a un mallado discreto de osciladores SDOF y subpasos de Newmark,
preservando la aceleración espectral Sa(T), velocidad pseudo-espectral Sv(T), desplazamiento
Sd(T) e intensidad de Arias Ia al densificar la malla de periodos.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

import numpy as np

from .record import SeismicRecord
from .spectra import ResponseSpectrum


@dataclass(frozen=True)
class SemanticSpectralBand:
    id: str
    T_start_s: float
    T_end_s: float


@dataclass
class SpectralGridMapping:
    """Mapeo Banda Espectral Semántica -> Periodos Discretos."""
    band_to_periods: Dict[str, List[int]] = field(default_factory=dict)
    period_to_band: Dict[int, str] = field(default_factory=dict)
    record_to_substeps: Dict[str, List[int]] = field(default_factory=dict)


@dataclass
class SpectralNode:
    index: int
    band_id: str
    period_s: float
    omega_rad_s: float
    Sa_g: float
    Sv_m_s: float
    Sd_m: float


def build_spectral_grid_mesh(
    record: SeismicRecord | None = None,
    bands: List[SemanticSpectralBand] | None = None,
    periods_per_band: int = 15,
    damping_ratio: float = 0.05,
) -> Tuple[List[SpectralNode], SpectralGridMapping, Dict[str, float]]:
    """Subdivide cada banda espectral en `periods_per_band` puntos y calcula el espectro elástico."""
    if record is None:
        record = SeismicRecord.synthetic(PGA_g=0.32, duration=8.0, dt=0.01)

    if bands is None:
        bands = [
            SemanticSpectralBand("SHORT_PERIOD", 0.05, 0.25),
            SemanticSpectralBand("PLATEAU", 0.25, 0.80),
            SemanticSpectralBand("VELOCITY_SENSITIVE", 0.80, 2.00),
            SemanticSpectralBand("LONG_PERIOD", 2.00, 4.00),
        ]

    div = max(2, int(periods_per_band))
    mapping = SpectralGridMapping()
    nodes: List[SpectralNode] = []
    all_T: List[float] = []

    for b in bands:
        mapping.band_to_periods[b.id] = []
        t_vals = np.linspace(b.T_start_s, b.T_end_s, div)
        for t in t_vals:
            idx = len(all_T)
            all_T.append(float(t))
            mapping.band_to_periods[b.id].append(idx)
            mapping.period_to_band[idx] = b.id

    t_arr = np.array(all_T)
    rs = ResponseSpectrum(record, t_arr, xi=damping_ratio)
    sa = rs.Sa
    sd = rs.Sd

    for idx, t in enumerate(all_T):
        omega = (2.0 * np.pi) / t
        sa_val = float(sa[idx])
        sd_val = float(sd[idx])
        sv_val = omega * sd_val
        band_id = mapping.period_to_band[idx]
        nodes.append(
            SpectralNode(
                index=idx,
                band_id=band_id,
                period_s=t,
                omega_rad_s=omega,
                Sa_g=sa_val,
                Sv_m_s=sv_val,
                Sd_m=sd_val,
            )
        )

    mapping.record_to_substeps["SYNTHETIC_SIGNAL"] = list(range(len(record.accel)))

    # Intensidad de Arias
    dt = record.dt
    arias_ia = float((np.pi / (2.0 * 9.80665)) * np.sum((record.accel * 9.80665) ** 2) * dt)

    summary = {
        "pga_g": float(record.PGA()),
        "arias_Ia_m_s": arias_ia,
        "max_Sa_g": float(np.max(sa)),
        "T_peak_Sa_s": float(all_T[int(np.argmax(sa))]),
        "total_periods": float(len(nodes)),
    }
    return nodes, mapping, summary
