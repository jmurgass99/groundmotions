"""
Wrapper de espectros por norma para GroundMotions — usa la copia
vendorizada `groundmotions._common.seismic_spectra`.
"""
from __future__ import annotations

import numpy as np


def design_spectrum(
    code: str,
    ag_g: float,
    periods: np.ndarray | None = None,
    soil_class: str = "B",
    importance: float = 1.0,
    R_or_q: float = 1.0,
    design_spectrum_ec8: bool = False,
    beta_ec8: float = 0.20,
    av_g: float | None = None,
) -> dict:
    """Devuelve {'periods', 'Sa_m_per_s2', 'code'}.

    Sa en m/s². Si ``design_spectrum_ec8=True`` en EU/SG, aplica las ecuaciones
    del espectro de cálculo EN 1998-1 §3.2.2.5 con cota inferior ``beta_ec8 * a_g``.
    ``av_g`` es el A_v de NSR-10 (solo ``code="CO"``); sin él se toma A_v = A_a.
    """
    from ._common.seismic_spectra import SpectrumInput, multi_code_spectrum

    if periods is None:
        periods = np.linspace(0.05, 4.0, 80)
    sa = multi_code_spectrum(periods, SpectrumInput(
        code=code, ag_g=ag_g, soil_class=soil_class,
        importance=importance, R_or_q=R_or_q,
        design_spectrum_ec8=design_spectrum_ec8,
        beta_ec8=beta_ec8, av_g=av_g,
    ))
    return {
        "periods": periods.tolist(),
        "Sa_m_per_s2": sa.tolist(),
        "code": code,
    }


def list_supported_codes() -> list[str]:
    return ["EU", "AU", "SG", "US", "CO"]


__all__ = ["design_spectrum", "list_supported_codes"]
