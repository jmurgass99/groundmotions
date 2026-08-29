"""
Wrapper de espectros normativos para SeismicRecordsJm — usa la base
compartida `_platform.codes.seismic_spectra`.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np


def design_spectrum(code: str, ag_g: float,
                     periods: np.ndarray | None = None,
                     soil_class: str = "B",
                     importance: float = 1.0,
                     R_or_q: float = 1.0) -> dict:
    """Devuelve {'periods', 'Sa_m_per_s2', 'code'}."""
    try:
        candidates = [
            Path(__file__).resolve().parents[3] / "apps" / "_platform",
            Path(__file__).resolve().parents[2] / "apps" / "_platform",
            Path(__file__).resolve().parents[2],
        ]
        for p in candidates:
            if p.exists() and str(p) not in sys.path:
                sys.path.insert(0, str(p))
        from _platform.codes.seismic_spectra import (  # type: ignore
            SpectrumInput, multi_code_spectrum,
        )
    except ImportError as exc:
        raise RuntimeError(
            "_platform.codes no disponible en el workspace"
        ) from exc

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
