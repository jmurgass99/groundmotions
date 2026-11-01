"""
Espectros sísmicos — 5 ramas normativas (EU, SG, US, CO, AU).

EU:  EN 1998-1 §3.2.2.2 (espectro elástico Tipo 1, η = 1) o §3.2.2.5
     (espectro de cálculo con rama 0–T_B de Ec. 3.13 y cota inferior β·a_g
     cuando ``design_spectrum_ec8=True``).
SG:  igual que EU.
US:  forma de ASCE 7-22 §11.4 con S_S = 1,5·a_g y S_1 = 0,6·a_g inferidos,
     F_a/F_v por clase de suelo.
CO:  forma de NSR-10 §A.2.6 con A_v = A_a, F_a/F_v por clase y T_L = 4 s.
AU:  AS 1170.4 §6.4 Tabla 6.4 continua (rampa 0–0.1 s hasta meseta 3.3·Ch,
     meseta hasta T_1 = 2.75/3.3 = 0.833 s, rama 1/T hasta 1.5 s y rama 1/T²
     para T > 1.5 s).

Devuelve Sa en m/s². Una clase de suelo desconocida lanza ValueError.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np


SpectrumCode = Literal["EU", "AU", "SG", "US", "CO"]


@dataclass(frozen=True)
class SpectrumInput:
    code: SpectrumCode
    ag_g: float                    # PGA (g)
    soil_class: str = "B"          # A-E (EU/SG/US) o Ae-Ee/A-E (AU) o A-E (CO)
    importance: float = 1.0
    R_or_q: float = 1.0            # R (US/CO/AU) o q (EU/SG)
    Mw: float = 7.5                # AU usa M_w en spectrum hazard
    design_spectrum_ec8: bool = False  # Si True en EU/SG, aplica EN 1998-1 §3.2.2.5 (cota beta*ag)
    beta_ec8: float = 0.20             # Factor de límite inferior EN 1998-1 §3.2.2.5(4)P


def _soil(inp: SpectrumInput, table: dict) -> str:
    """Clase de suelo validada."""
    if inp.soil_class not in table:
        raise ValueError(
            f"soil_class {inp.soil_class!r} no válida para {inp.code}: "
            f"use una de {sorted(table)}"
        )
    return inp.soil_class


def _eu_sg_spectrum(periods: np.ndarray, inp: SpectrumInput,
                      type1: bool = True) -> np.ndarray:
    """EN 1998-1 Type 1/2, Tabla 3.2/3.3 (§3.2.2.2 elástico o §3.2.2.5 diseño)."""
    params_t1 = {
        "A": (1.0, 0.15, 0.4, 2.0), "B": (1.2, 0.15, 0.5, 2.0),
        "C": (1.15, 0.20, 0.6, 2.0), "D": (1.35, 0.20, 0.8, 2.0),
        "E": (1.4, 0.15, 0.5, 2.0),
    }
    S, TB, TC, TD = params_t1[_soil(inp, params_t1)]
    ag = inp.ag_g * 9.80665 * inp.importance
    q = max(float(inp.R_or_q), 1e-9)
    Sa = np.zeros_like(periods, dtype=float)
    if inp.design_spectrum_ec8:
        # EN 1998-1 §3.2.2.5 Ec. (3.13)–(3.16)
        floor_sa = inp.beta_ec8 * ag
        for i, T in enumerate(periods):
            if T < TB:
                Sa[i] = ag * S * (2.0 / 3.0 + (T / TB) * (2.5 / q - 2.0 / 3.0))
            elif T <= TC:
                Sa[i] = ag * S * (2.5 / q)
            elif T <= TD:
                Sa[i] = max(ag * S * (2.5 / q) * (TC / T), floor_sa)
            else:
                Sa[i] = max(ag * S * (2.5 / q) * (TC * TD / (T * T)), floor_sa)
        return Sa

    for i, T in enumerate(periods):
        if T < TB:
            val = ag * S * (1.0 + (T / TB) * (1.5))
        elif T <= TC:
            val = ag * S * 2.5
        elif T <= TD:
            val = ag * S * 2.5 * (TC / T)
        else:
            val = ag * S * 2.5 * (TC * TD / (T * T))
        Sa[i] = val / q
    return Sa


def _us_spectrum(periods: np.ndarray, inp: SpectrumInput) -> np.ndarray:
    """ASCE 7-22 §11.4 simplificado."""
    Ss_g = 1.5 * inp.ag_g          # aproximación si no se conoce Ss
    S1_g = 0.6 * inp.ag_g
    Fa_table = {"A": 0.8, "B": 1.0, "C": 1.2, "D": 1.4, "E": 1.7}
    Fv_table = {"A": 0.8, "B": 1.0, "C": 1.5, "D": 1.9, "E": 2.4}
    soil = _soil(inp, Fa_table)
    Fa = Fa_table[soil]
    Fv = Fv_table[soil]
    SDS = (2/3) * Fa * Ss_g
    SD1 = (2/3) * Fv * S1_g
    Ts = SD1 / max(SDS, 1e-9)
    T0 = 0.2 * Ts
    Sa = np.zeros_like(periods, dtype=float)
    for i, T in enumerate(periods):
        if T <= T0 and T0 > 0:
            val = 0.4 * SDS + 0.6 * SDS * T / T0
        elif T <= Ts:
            val = SDS
        else:
            val = SD1 / T
        Sa[i] = val * 9.80665 / inp.R_or_q
    return Sa


def _au_spectrum(periods: np.ndarray, inp: SpectrumInput) -> np.ndarray:
    """AS 1170.4 §6.4 Tabla 6.4 — Sa = kp · Z · Ch(T) · I / R."""
    Ch_table = {"Ae": 0.8, "Be": 1.0, "Ce": 1.3, "De": 1.6, "Ee": 1.9}
    site_class = inp.soil_class if inp.soil_class.endswith("e") else \
                 {"A": "Ae", "B": "Be", "C": "Ce", "D": "De", "E": "Ee"}.get(
                     inp.soil_class, ""
                 )
    if site_class not in Ch_table:
        raise ValueError(
            f"soil_class {inp.soil_class!r} no válida para AU: "
            f"use una de {sorted(Ch_table)} o A..E"
        )
    Ch = Ch_table[site_class]
    kp = 1.0                        # probability factor (500 año=1)
    plateau = 3.3 * Ch
    Sa = np.zeros_like(periods, dtype=float)
    for i, T in enumerate(periods):
        if T < 0.1:
            spectral = Ch * (0.8 + 2.5 * (T / 0.1))
        elif T <= 1.5:
            spectral = min(plateau, 2.75 * Ch / max(T, 0.1))
        else:
            spectral = 2.75 * Ch * (1.5 / max(T, 1e-9)) / max(T, 1e-9)
        Cs = kp * inp.ag_g * spectral * inp.importance
        Sa[i] = Cs * 9.80665 / inp.R_or_q
    return Sa


def _co_spectrum(periods: np.ndarray, inp: SpectrumInput) -> np.ndarray:
    """NSR-10 §A.2.6 — espectro de diseño Sa = α·Aa·Fa·I"""
    Fa_table = {"A": 0.8, "B": 1.0, "C": 1.2, "D": 1.5, "E": 1.7}
    Fv_table = {"A": 0.8, "B": 1.0, "C": 1.5, "D": 2.0, "E": 2.5}
    soil = _soil(inp, Fa_table)
    Fa = Fa_table[soil]
    Fv = Fv_table[soil]
    Aa = inp.ag_g
    Av = Aa
    SDS = 2.5 * Aa * Fa * inp.importance
    SD1 = 1.2 * Av * Fv * inp.importance
    Tc = SD1 / max(SDS, 1e-9)
    T0 = 0.2 * Tc
    TL = 4.0  # transición a largo periodo (NSR-10 A.2.6.1.3)
    Sa = np.zeros_like(periods, dtype=float)
    for i, T in enumerate(periods):
        if T <= T0 and T0 > 0:
            val = SDS * (0.4 + 0.6 * T / T0)
        elif T <= Tc:
            val = SDS
        elif T <= TL:
            val = SD1 / T
        else:
            val = SD1 * TL / (T * T)
        Sa[i] = val * 9.80665 / inp.R_or_q
    return Sa


def multi_code_spectrum(periods: np.ndarray, inp: SpectrumInput) -> np.ndarray:
    """Despacha al espectro del código solicitado.

    Returns Sa(T) en m/s² (reducido por R o q).
    """
    periods = np.asarray(periods, dtype=float)
    if inp.code in ("EU", "SG"):
        return _eu_sg_spectrum(periods, inp)
    if inp.code == "US":
        return _us_spectrum(periods, inp)
    if inp.code == "AU":
        return _au_spectrum(periods, inp)
    if inp.code == "CO":
        return _co_spectrum(periods, inp)
    raise ValueError(f"Código '{inp.code}' no soportado")


__all__ = ["SpectrumCode", "SpectrumInput", "multi_code_spectrum"]
