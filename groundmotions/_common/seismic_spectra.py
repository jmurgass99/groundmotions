"""
Espectros sísmicos — 5 ramas normativas (EU, SG, US, CO, AU).

EU:  EN 1998-1 §3.2.2.2 (espectro elástico Tipo 1, η = 1) o §3.2.2.5
     (espectro de cálculo con rama 0–T_B de Ec. 3.13 y cota inferior β·a_g
     cuando ``design_spectrum_ec8=True``).
SG:  igual que EU.
US:  ASCE 7-16 §11.4 con F_a(S_S) y F_v(S_1) de las tablas 11.4-1 y 11.4-2.
     S_S, S_1 y T_L se dan con ``ss_g``, ``s1_g`` y ``TL_s``; sin S_S y S_1 se
     infieren de a_g (1,5·a_g y 0,6·a_g), solo para comparar formas.
CO:  NSR-10 §A.2.6.1 con F_a(A_a) y F_v(A_v) de las tablas A.2.4-3 y A.2.4-4 y
     T_L = 2,4·F_v. Si no se da ``av_g`` se toma A_v = A_a.
AU:  AS 1170.4-2007 §6.4, Ch(T) de la Tabla 6.4 por clase Ae-Ee (rampa hasta
     0,1 s, meseta, rama c/T hasta 1,5 s y rama d/T² después).

Devuelve Sa en m/s². Una clase de suelo desconocida lanza ValueError.
"""
from __future__ import annotations

import warnings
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
    av_g: float | None = None          # A_v de NSR-10 (solo CO); None = A_a
    ss_g: float | None = None          # S_S de ASCE 7 (solo US)
    s1_g: float | None = None          # S_1 de ASCE 7 (solo US)
    TL_s: float | None = None          # T_L de ASCE 7 (solo US)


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


# ASCE 7-16, tablas 11.4-1 (F_a según S_S) y 11.4-2 (F_v según S_1), con los
# valores que reproduce S. K. Ghosh Associates (tablas del IBC 2018 y Suplemento 1
# de ASCE 7-16); fuente secundaria, la norma no se ha consultado. ``None`` = la
# tabla publicada remite a §11.4.8 (estudio de sitio).
_ASCE7_SS = (0.25, 0.5, 0.75, 1.0, 1.25, 1.5)
_ASCE7_S1 = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6)
ASCE7_16_TABLE_11_4_1_FA: dict[str, tuple[float | None, ...]] = {
    "A": (0.8, 0.8, 0.8, 0.8, 0.8, 0.8),
    "B": (0.9, 0.9, 0.9, 0.9, 0.9, 0.9),
    "C": (1.3, 1.3, 1.2, 1.2, 1.2, 1.2),
    "D": (1.6, 1.4, 1.2, 1.1, 1.0, 1.0),
    "E": (2.4, 1.7, 1.3, None, None, None),
}
ASCE7_16_TABLE_11_4_2_FV: dict[str, tuple[float | None, ...]] = {
    "A": (0.8, 0.8, 0.8, 0.8, 0.8, 0.8),
    "B": (0.8, 0.8, 0.8, 0.8, 0.8, 0.8),
    "C": (1.5, 1.5, 1.5, 1.5, 1.5, 1.4),
    "D": (2.4, 2.2, 2.0, 1.9, 1.8, 1.7),
    "E": (4.2, None, None, None, None, None),
}


def _site_factor(x: float, xs: tuple[float, ...], row: tuple[float | None, ...],
                 label: str) -> float:
    """Interpolación lineal saturada; ValueError si toca una celda sin valor."""
    ys = [np.nan if y is None else y for y in row]
    x = min(max(x, xs[0]), xs[-1])
    i = min(int(np.searchsorted(xs, x, side="left")), len(xs) - 1)
    value = ys[i] if x == xs[i] else float(np.interp(x, xs[i - 1:i + 1], ys[i - 1:i + 1]))
    if np.isnan(value):
        raise ValueError(f"{label}: ASCE 7-16 §11.4.8 exige un estudio de sitio, no hay valor tabulado")
    return float(value)


def asce7_site_factors(ss_g: float, s1_g: float, soil: str) -> tuple[float, float]:
    """(F_a, F_v) de ASCE 7-16 interpolados en las tablas 11.4-1 y 11.4-2."""
    return (_site_factor(ss_g, _ASCE7_SS, ASCE7_16_TABLE_11_4_1_FA[soil], f"F_a, suelo {soil}, S_S = {ss_g:g} g"),
            _site_factor(s1_g, _ASCE7_S1, ASCE7_16_TABLE_11_4_2_FV[soil], f"F_v, suelo {soil}, S_1 = {s1_g:g} g"))


def _us_spectrum(periods: np.ndarray, inp: SpectrumInput) -> np.ndarray:
    """ASCE 7-16 §11.4 dividido por R/I_e, sin las cotas mínimas de C_s de §12.8.1.1.

    Con ``ss_g`` y ``s1_g`` (mapas del USGS) es el espectro de diseño del sitio.
    Sin ellos se infieren de a_g (S_S = 1,5·a_g, S_1 = 0,6·a_g): solo sirve para
    comparar formas. Sin ``TL_s`` no hay rama 1/T², que queda del lado seguro.
    """
    if (inp.ss_g is None) != (inp.s1_g is None):
        raise ValueError("ss_g y s1_g se dan juntos")
    Ss_g = 1.5 * inp.ag_g if inp.ss_g is None else inp.ss_g
    S1_g = 0.6 * inp.ag_g if inp.s1_g is None else inp.s1_g
    if inp.TL_s is not None and inp.TL_s <= 0:
        raise ValueError("TL_s debe ser > 0")
    soil = _soil(inp, ASCE7_16_TABLE_11_4_1_FA)
    Fa, Fv = asce7_site_factors(Ss_g, S1_g, soil)
    if soil == "D" and S1_g >= 0.2:
        warnings.warn("ASCE 7-16 §11.4.8: suelo D con S_1 >= 0,2 g exige estudio de sitio salvo excepción; "
                      "el espectro usa F_v tabulado sin el aumento de la excepción", UserWarning, stacklevel=4)
    SDS = (2/3) * Fa * Ss_g
    SD1 = (2/3) * Fv * S1_g
    Ts = SD1 / max(SDS, 1e-9)
    T0 = 0.2 * Ts
    TL = np.inf if inp.TL_s is None else inp.TL_s
    Sa = np.zeros_like(periods, dtype=float)
    for i, T in enumerate(periods):
        if T <= T0 and T0 > 0:
            val = 0.4 * SDS + 0.6 * SDS * T / T0
        elif T <= Ts:
            val = SDS
        elif T <= TL:
            val = SD1 / T
        else:
            val = SD1 * TL / (T * T)
        # I_e entra dividiendo a R: Cs = S_DS/(R/I_e). Antes se ignoraba.
        Sa[i] = val * inp.importance * 9.80665 / inp.R_or_q
    return Sa


# AS 1170.4-2007 Tabla 6.4 — Ch(T) por clase de sitio:
#   (rampa 0 < T <= 0.1 s: a + b·T,  meseta, c / T hasta 1.5 s,  d / T² para T > 1.5 s)
AS1170_4_TABLE_6_4: dict[str, tuple[float, float, float, float, float]] = {
    #      a     b      meseta  c      d
    "Ae": (0.8, 15.5, 2.35, 0.704, 1.056),
    "Be": (1.0, 19.4, 2.94, 0.88, 1.32),
    "Ce": (1.3, 23.8, 3.68, 1.25, 1.874),
    "De": (1.1, 25.8, 3.68, 1.98, 2.97),
    "Ee": (1.1, 25.8, 3.68, 3.08, 4.62),
}


def as1170_4_spectral_shape(T: float, site_class: str) -> float:
    """Ch(T) de la Tabla 6.4 de AS 1170.4-2007 (clases Ae-Ee)."""
    if site_class not in AS1170_4_TABLE_6_4:
        raise ValueError(
            f"Clase de sitio {site_class!r} no válida para AS 1170.4: use una de {sorted(AS1170_4_TABLE_6_4)}"
        )
    a, b, plateau, c, d = AS1170_4_TABLE_6_4[site_class]
    if T <= 0.1:
        return a + b * max(T, 0.0)
    if T <= 1.5:
        return min(plateau, c / T)
    return d / (T * T)


def _au_spectrum(periods: np.ndarray, inp: SpectrumInput) -> np.ndarray:
    """AS 1170.4 §6.4 — Sa = kp·Z·Ch(T)·I·g / R con Ch(T) de la Tabla 6.4."""
    site_class = inp.soil_class if inp.soil_class in AS1170_4_TABLE_6_4 else         {"A": "Ae", "B": "Be", "C": "Ce", "D": "De", "E": "Ee"}.get(inp.soil_class, inp.soil_class)
    if site_class not in AS1170_4_TABLE_6_4:
        raise ValueError(
            f"soil_class {inp.soil_class!r} no válida para AU: "
            f"use una de {sorted(AS1170_4_TABLE_6_4)} o A..E"
        )
    kp = 1.0                        # factor de probabilidad (periodo de retorno de 500 años)
    Sa = np.zeros_like(periods, dtype=float)
    for i, T in enumerate(periods):
        Cs = kp * inp.ag_g * as1170_4_spectral_shape(float(T), site_class) * inp.importance
        Sa[i] = Cs * 9.80665 / inp.R_or_q
    return Sa


# NSR-10 Título A, tablas A.2.4-3 (F_a según A_a) y A.2.4-4 (F_v según A_v).
# Leídas en el Decreto Final 2010-01-13 publicado por la Sociedad Colombiana de
# Geotecnia. Las columnas extremas son «<= 0,1» y «>= 0,5»; entre columnas la
# norma permite interpolar linealmente (A.2.4.5.5 y A.2.4.5.6).
_NSR10_A = (0.1, 0.2, 0.3, 0.4, 0.5)
NSR10_TABLE_A_2_4_3_FA: dict[str, tuple[float, ...]] = {
    "A": (0.8, 0.8, 0.8, 0.8, 0.8),
    "B": (1.0, 1.0, 1.0, 1.0, 1.0),
    "C": (1.2, 1.2, 1.1, 1.0, 1.0),
    "D": (1.6, 1.4, 1.2, 1.1, 1.0),
    "E": (2.5, 1.7, 1.2, 0.9, 0.9),
}
NSR10_TABLE_A_2_4_4_FV: dict[str, tuple[float, ...]] = {
    "A": (0.8, 0.8, 0.8, 0.8, 0.8),
    "B": (1.0, 1.0, 1.0, 1.0, 1.0),
    "C": (1.7, 1.6, 1.5, 1.4, 1.3),
    "D": (2.4, 2.0, 1.8, 1.6, 1.5),
    "E": (3.5, 3.2, 2.8, 2.4, 2.4),
}


def nsr10_site_factors(Aa: float, Av: float, soil: str) -> tuple[float, float]:
    """(F_a, F_v) de NSR-10; ``np.interp`` satura en las columnas extremas."""
    return (float(np.interp(Aa, _NSR10_A, NSR10_TABLE_A_2_4_3_FA[soil])),
            float(np.interp(Av, _NSR10_A, NSR10_TABLE_A_2_4_4_FV[soil])))


def _co_spectrum(periods: np.ndarray, inp: SpectrumInput) -> np.ndarray:
    """NSR-10 §A.2.6.1, ecuaciones A.2.6-1 a A.2.6-7 (Sa en m/s², dividido por R).

    La rampa T < T_0 (A.2.6.1.3) la norma solo la admite en análisis dinámico
    para periodos distintos del fundamental; aquí se aplica siempre.
    """
    soil = _soil(inp, NSR10_TABLE_A_2_4_3_FA)
    Aa = inp.ag_g
    Av = Aa if inp.av_g is None else inp.av_g
    Fa, Fv = nsr10_site_factors(Aa, Av, soil)
    SDS = 2.5 * Aa * Fa * inp.importance
    SD1 = 1.2 * Av * Fv * inp.importance
    Tc = SD1 / max(SDS, 1e-9)
    T0 = 0.1 * Av * Fv / max(Aa * Fa, 1e-9)   # Ec. A.2.6-6
    TL = 2.4 * Fv                             # Ec. A.2.6-4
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
    if inp.av_g is not None and inp.code != "CO":
        raise ValueError(f"av_g solo se usa en NSR-10 (CO), no en {inp.code}")
    if inp.code != "US" and (inp.ss_g, inp.s1_g, inp.TL_s) != (None, None, None):
        raise ValueError(f"ss_g, s1_g y TL_s solo se usan en ASCE 7 (US), no en {inp.code}")
    if inp.code in ("EU", "SG"):
        return _eu_sg_spectrum(periods, inp)
    if inp.code == "US":
        return _us_spectrum(periods, inp)
    if inp.code == "AU":
        return _au_spectrum(periods, inp)
    if inp.code == "CO":
        return _co_spectrum(periods, inp)
    raise ValueError(f"Código '{inp.code}' no soportado")


__all__ = ["AS1170_4_TABLE_6_4", "ASCE7_16_TABLE_11_4_1_FA", "ASCE7_16_TABLE_11_4_2_FV",
           "asce7_site_factors", "NSR10_TABLE_A_2_4_3_FA", "NSR10_TABLE_A_2_4_4_FV",
           "nsr10_site_factors", "SpectrumCode", "SpectrumInput", "as1170_4_spectral_shape", "multi_code_spectrum"]
