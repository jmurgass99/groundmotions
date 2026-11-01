"""
Wrapper de espectros por norma para GroundMotions — usa la copia
vendorizada `groundmotions._common.seismic_spectra` (ver allí qué rama
reproduce la norma y cuál es una aproximación).
"""
from __future__ import annotations

import numpy as np


def design_spectrum(code: str, ag_g: float,
                     periods: np.ndarray | None = None,
                     soil_class: str = "B",
                     importance: float = 1.0,
                     R_or_q: float = 1.0) -> dict:
    """Devuelve {'periods', 'Sa_m_per_s2', 'code'}.

    Sa en m/s², ya dividido por ``R_or_q`` (con q > 1 en EU/SG es Se/q, no el
    espectro de cálculo de EN 1998-1 §3.2.2.5). Solo Tipo 1 y η = 1.
    """
    from ._common.seismic_spectra import SpectrumInput, multi_code_spectrum

    if periods is None:
        periods = np.linspace(0.05, 4.0, 80)
    sa = multi_code_spectrum(periods, SpectrumInput(
        code=code, ag_g=ag_g, soil_class=soil_class,
        importance=importance, R_or_q=R_or_q,
    ))
    return {
        "periods": periods.tolist(),
        "Sa_m_per_s2": sa.tolist(),
        "code": code,
    }


def list_supported_codes() -> list[str]:
    return ["EU", "AU", "SG", "US", "CO"]


__all__ = ["design_spectrum", "list_supported_codes"]
