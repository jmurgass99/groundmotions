"""
Conditional Mean Spectrum (CMS) — Baker (2011), versión simplificada.

``correlation_baker_jayaram`` es el modelo de correlación de Baker &
Jayaram (2008) para ρ(ln Sa(T_i), ln Sa(T*)).

``cms_spectrum`` NO usa una ley de atenuación (GMPE): supone una mediana
ln Sa(T) PLANA, igual en todos los periodos, ln Sa* − ε·σ, y una σ_lnSa
única. El resultado, Sa*·exp(−ε·σ·(1 − ρ)), es la «campana» que la
correlación dibuja alrededor de T*, no la forma espectral de un escenario.
Para un CMS real hace falta la mediana y la σ del GMPE en cada periodo.
"""
from __future__ import annotations

from math import log

import numpy as np


def correlation_baker_jayaram(T1: float, T2: float) -> float:
    """Modelo Baker-Jayaram 2008 para ρ(ln Sa(T1), ln Sa(T2)).

    Ec. 18 del paper original.
    """
    if T1 == T2:
        return 1.0
    T_min = min(T1, T2)
    T_max = max(T1, T2)
    C1 = 1.0 - np.cos(
        np.pi / 2.0 - 0.366 * np.log(T_max / max(T_min, 0.109))
    )
    if T_max < 0.2:
        C2 = 1.0 - 0.105 * (1 - 1.0 / (1 + np.exp(100 * T_max - 5))) * (
            (T_max - T_min) / (T_max - 0.0099)
        )
    else:
        C2 = 0.0
    if T_max < 0.109:
        C3 = C2
    else:
        C3 = C1
    C4 = C1 + 0.5 * (np.sqrt(C3) - C3) * (
        1 + np.cos(np.pi * T_min / 0.109)
    )
    if T_max < 0.109:
        return float(C2)
    if T_min > 0.109:
        return float(C1)
    if T_max < 0.2:
        return float(min(C2, C4))
    return float(C4)


def cms_spectrum(periods: np.ndarray, T_star: float,
                  Sa_star: float, epsilon_star: float = 1.5,
                  sigma_lnSa: float = 0.65) -> np.ndarray:
    """Construye el CMS objetivo.

    Args:
        periods: array de períodos a evaluar
        T_star: período condicionante
        Sa_star: Sa(T*) objetivo (m/s²)
        epsilon_star: ε(T*) (típico 1-2 para hazard de baja prob.)
        sigma_lnSa: σ(ln Sa) — desviación estándar del GMPE (~0.6-0.7)
    """
    periods = np.asarray(periods, dtype=float)
    sa = np.zeros_like(periods)
    for i, T in enumerate(periods):
        rho = correlation_baker_jayaram(T, T_star)
        # Espectro mediano asumido proporcional a Sa* (escala simple);
        # versión completa requiere GMPE para mediana a cada T.
        ln_median = np.log(Sa_star) - epsilon_star * sigma_lnSa
        sa[i] = float(np.exp(
            ln_median + rho * epsilon_star * sigma_lnSa
        ))
    return sa


__all__ = ["correlation_baker_jayaram", "cms_spectrum"]
