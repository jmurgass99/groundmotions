"""
validation.py — Normative validation of scaled record sets.

EC8 §3.2.3.1:  at least 3 records, mean Sa ≥ 0.9 × Se(T) in [0.2T1, 2T1]
ASCE 7-22 §16.2: at least 11 records, mean ≥ MCER in [0.2T1, 2T1]
"""
from __future__ import annotations
import numpy as np
from dataclasses import dataclass


@dataclass
class EC8Validator:
    """
    Validate a set of scaled records against EC8 §3.2.3.1 criteria.

    Parameters
    ----------
    T1 : float  fundamental period of the structure [s]
    target_T : np.ndarray  target spectrum periods [s]
    target_Se : np.ndarray  target elastic spectrum Sa [g]
    xi : float  damping ratio (default 0.05)
    """
    T1: float
    target_T: np.ndarray
    target_Se: np.ndarray
    xi: float = 0.05

    def __post_init__(self) -> None:
        self.target_T  = np.asarray(self.target_T,  dtype=float)
        self.target_Se = np.asarray(self.target_Se, dtype=float)
        self.T_low  = max(0.2 * self.T1, 0.05)
        self.T_high = min(2.0 * self.T1, 4.0)

    def validate(self, records: list, SFs: list[float],
                 n_check: int = 50) -> dict:
        """
        Check EC8 §3.2.3.1 requirements for a set of scaled records.

        Criteria:
        1. n_records ≥ 3
        2. Mean scaled Sa(T) ≥ 0.9 × Se(T) for all T in [0.2T1, 2T1]
        3. (Optional) No individual Sa(T) < 0.5 × Se(T)

        Returns
        -------
        dict with per-criterion results and overall pass/fail.
        """
        from .spectra import ResponseSpectrum

        n = len(records)
        T_range = np.linspace(self.T_low, self.T_high, n_check)
        Se_range = np.interp(T_range, self.target_T, self.target_Se)

        # Compute scaled spectra
        all_Sa = []
        for rec, SF in zip(records, SFs):
            rec_scaled = rec.scale(SF)
            rs = ResponseSpectrum(rec_scaled, T_range, xi=self.xi)
            all_Sa.append(rs.Sa)

        Sa_matrix = np.array(all_Sa)
        Sa_mean   = np.mean(Sa_matrix, axis=0) if n > 0 else np.zeros_like(T_range)

        # Criterion 1: n_records
        cr1_ok = n >= 3
        n_required = 3

        # Criterion 2: mean ≥ 0.9 × Se(T)
        min_ratio_mean = float(np.min(Sa_mean / Se_range)) if np.any(Se_range > 0) else 0
        cr2_ok = min_ratio_mean >= 0.90

        # Criterion 3: individual ≥ 0.5 × Se(T)
        min_ratio_individual = float(np.min(Sa_matrix / Se_range)) if n > 0 else 0
        cr3_ok = min_ratio_individual >= 0.50

        # Overall. Solo los OBLIGATORIOS: EN 1998-1 §3.2.3.1 exige el minimo de
        # registros y el 90 % de la media; el 50 % individual es una
        # recomendacion, como declaran el docstring de este metodo ("3.
        # (Optional)") y el README del paquete. Excluirlo es deliberado.
        #
        # Lo que faltaba era decirlo EN LA SALIDA: la clave se llama
        # `all_criteria_ok` y agrega dos de los tres criterios que el propio
        # diccionario publica. Quien leyera `cr3_individual_50pct_ok: False`
        # junto a `all_criteria_ok: True` no tenia forma de saber si eso era
        # correcto o un fallo. Ningun veredicto cambia; la distincion pasa de un
        # README a los datos.
        overall_ok = cr1_ok and cr2_ok

        # T where mean falls below 0.9×Se
        deficit_T = T_range[Sa_mean < 0.9 * Se_range].tolist()

        return {
            "code": "EC8 §3.2.3.1",
            "T1": self.T1,
            "T_range": [self.T_low, self.T_high],
            "n_records": n,
            "n_required": n_required,
            "cr1_n_records_ok": cr1_ok,
            "cr2_mean_90pct_ok": cr2_ok,
            "cr2_min_ratio": round(min_ratio_mean, 4),
            "cr3_individual_50pct_ok": cr3_ok,
            "cr3_min_ratio_individual": round(min_ratio_individual, 4),
            "deficit_periods": [round(t, 3) for t in deficit_T[:10]],
            "all_criteria_ok": overall_ok,
            "all_criteria_ok_scope": "mandatory_only",
            "mandatory_criteria": ("cr1_n_records_ok", "cr2_mean_90pct_ok"),
            "advisory_criteria": ("cr3_individual_50pct_ok",),
            "advisory_ok": cr3_ok,
            "recommendation": (
                "7 records recommended for using mean (not max) responses"
                if n < 7 else "Using mean responses (≥7 records)"
            ),
        }


@dataclass
class ASCE7Validator:
    """
    Validate a set of scaled records against ASCE 7-22 §16.2.

    Requires ≥11 scaled pairs; mean Sa ≥ MCER in [0.2T1, 2T1].

    Parameters
    ----------
    T1 : float  fundamental period [s]
    target_T : np.ndarray  MCER spectrum periods [s]
    target_Sa_mcer : np.ndarray  MCER spectrum Sa [g]
    """
    T1: float
    target_T: np.ndarray
    target_Sa_mcer: np.ndarray

    def __post_init__(self) -> None:
        self.target_T = np.asarray(self.target_T, dtype=float)
        self.target_Sa_mcer = np.asarray(self.target_Sa_mcer, dtype=float)
        self.T_low  = max(0.2 * self.T1, 0.05)
        self.T_high = min(2.0 * self.T1, 4.0)

    def validate(self, records: list, SFs: list[float],
                 n_check: int = 50) -> dict:
        """
        Check ASCE 7-22 §16.2.3 requirements.

        Criterion: Mean Sa ≥ MCER over [0.2T1, 2T1]
        """
        from .spectra import ResponseSpectrum

        n = len(records)
        T_range = np.linspace(self.T_low, self.T_high, n_check)
        Sa_mcer = np.interp(T_range, self.target_T, self.target_Sa_mcer)

        all_Sa = []
        for rec, SF in zip(records, SFs):
            rs = ResponseSpectrum(rec.scale(SF), T_range, xi=0.05)
            all_Sa.append(rs.Sa)

        Sa_matrix = np.array(all_Sa) if all_Sa else np.zeros((1, n_check))
        Sa_mean   = np.mean(Sa_matrix, axis=0)

        min_ratio = float(np.min(Sa_mean / Sa_mcer)) if np.any(Sa_mcer > 0) else 0
        cr_mean_ok = min_ratio >= 1.0
        cr_n_ok    = n >= 11

        return {
            "code": "ASCE 7-22 §16.2",
            "T1": self.T1,
            "T_range": [self.T_low, self.T_high],
            "n_records": n,
            "n_required": 11,
            "cr1_n_records_ok": cr_n_ok,
            "cr2_mean_ge_mcer_ok": cr_mean_ok,
            "cr2_min_ratio": round(min_ratio, 4),
            "all_criteria_ok": cr_n_ok and cr_mean_ok,
        }
