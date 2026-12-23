"""
validation.py — Normative validation of scaled record sets.

EN 1998-1 §3.2.3.1.2(4) — three mandatory conditions:
  (a) at least 3 accelerograms;
  (b) mean of the zero-period spectral accelerations (PGA) of the
      individual records ≥ a_g·S;
  (c) in [0.2T1, 2T1], mean 5 %-damped spectrum ≥ 0.9 × Se(T).
  The "no individual spectrum below 0.5 × Se" check is published as
  advisory only: it is not one of the EC8 conditions.

ASCE 7-16/7-22 ch. 16 ask for ≥ 11 pairs and an average of the
maximum-direction (RotD100) spectra not below 90 % of the target over
the period range. ``ASCE7Validator`` does NOT reproduce that procedure:
it works with single-component spectra and requires 100 % of the target
over [0.2T1, 2T1] (a stricter screening check, see its docstring).
"""
from __future__ import annotations
import numpy as np
from dataclasses import dataclass

from .duplicates import find_duplicates


def _period_range(T1: float, target_T: np.ndarray) -> tuple[float, float]:
    """[0,2T1; 2T1] completo. Antes se recortaba a [0,05; 4] s y un lote que
    incumplía por encima de 4 s salía «ok»."""
    lo, hi = 0.2 * T1, 2.0 * T1
    if target_T.min() > lo + 1e-9 or target_T.max() < hi - 1e-9:
        raise ValueError(
            f"El espectro objetivo ({target_T.min():g}-{target_T.max():g} s) no cubre "
            f"el rango de comprobación [0,2T1; 2T1] = [{lo:g}; {hi:g}] s"
        )
    return lo, hi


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
    agS_g : float | None  design a_g·S [g] for condition (b). If None it is
        read from the target: Se(T=0) when the target starts at T = 0,
        otherwise the straight line through the first two target points
        extrapolated to T = 0 (exact on the 0–T_B branch of EN 1998-1).
    """
    T1: float
    target_T: np.ndarray
    target_Se: np.ndarray
    xi: float = 0.05
    agS_g: float | None = None

    def __post_init__(self) -> None:
        self.target_T  = np.asarray(self.target_T,  dtype=float)
        self.target_Se = np.asarray(self.target_Se, dtype=float)
        self.T_low, self.T_high = _period_range(self.T1, self.target_T)

    def _agS(self) -> tuple[float, str]:
        """a_g·S [g] para la condición (b) y de dónde sale."""
        if self.agS_g is not None:
            return float(self.agS_g), "argumento agS_g"
        T, Se = self.target_T, self.target_Se
        if T[0] <= 0.0 or T.size < 2:
            return float(np.interp(0.0, T, Se)), "Se(T=0) del espectro objetivo"
        slope = (Se[1] - Se[0]) / (T[1] - T[0])
        return (float(Se[0] - slope * T[0]),
                "extrapolación lineal a T=0 de los dos primeros puntos del objetivo")

    def validate(self, records: list, SFs: list[float],
                 n_check: int = 50) -> dict:
        """
        Check EC8 §3.2.3.1 requirements for a set of scaled records.

        Criteria:
        1. n_records ≥ 3, counting DISTINCT waveforms      (mandatory)
        2. Mean scaled Sa(T) ≥ 0.9 × Se(T) for all T in [0.2T1, 2T1]  (mandatory)
        3. (Optional) No individual Sa(T) < 0.5 × Se(T)    (advisory)
        4. Mean PGA of the scaled records ≥ a_g·S          (mandatory)

        A repeated waveform (same record, whatever its scale factor) also
        fails the set through ``no_duplicates_ok``: it is weighted twice in
        the mean. This is a requirement of this package, not EC8 wording.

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
        duplicates = find_duplicates(records)
        n_unique = n - len(duplicates)
        cr1_ok = n_unique >= 3
        n_required = 3

        # Criterion 2: mean ≥ 0.9 × Se(T)
        min_ratio_mean = float(np.min(Sa_mean / Se_range)) if np.any(Se_range > 0) else 0
        cr2_ok = min_ratio_mean >= 0.90

        # Criterion 3: individual ≥ 0.5 × Se(T)
        min_ratio_individual = float(np.min(Sa_matrix / Se_range)) if n > 0 else 0
        cr3_ok = min_ratio_individual >= 0.50

        # Criterion 4 (EN 1998-1 §3.2.3.1.2(4)b): la media de las aceleraciones
        # de periodo cero (PGA) de los registros escalados no puede ser menor
        # que a_g·S. Faltaba: un lote podía cumplir el 90 % en [0,2T1; 2T1] con
        # una PGA media muy por debajo de la del emplazamiento y salir «ok».
        agS, agS_source = self._agS()
        mean_pga = (float(np.mean([rec.PGA() * SF for rec, SF in zip(records, SFs)]))
                    if n > 0 else 0.0)
        cr4_ok = n > 0 and mean_pga >= agS

        # Overall. Solo los OBLIGATORIOS: EN 1998-1 §3.2.3.1.2(4) exige el
        # minimo de registros, la PGA media >= a_g·S y el 90 % de la media en
        # [0,2T1; 2T1]; el 50 % individual no es una condicion de EC8 y se
        # publica como recomendacion. Excluirlo es deliberado.
        #
        # La salida dice cuales son cuales (`mandatory_criteria`,
        # `advisory_criteria`): quien lea `cr3_individual_50pct_ok: False`
        # junto a `all_criteria_ok: True` sabe que es correcto.
        overall_ok = cr1_ok and cr2_ok and cr4_ok and not duplicates

        # T where mean falls below 0.9×Se
        deficit_T = T_range[Sa_mean < 0.9 * Se_range].tolist()

        return {
            "code": "EC8 §3.2.3.1.2",
            "T1": self.T1,
            "T_range": [self.T_low, self.T_high],
            "n_records": n,
            "n_unique_records": n_unique,
            "n_required": n_required,
            "no_duplicates_ok": not duplicates,
            "duplicate_records": [
                {"index": i, "duplicate_of": j} for i, j in duplicates.items()],
            "cr1_n_records_ok": cr1_ok,
            "cr2_mean_90pct_ok": cr2_ok,
            "cr2_min_ratio": round(min_ratio_mean, 4),
            "cr3_individual_50pct_ok": cr3_ok,
            "cr3_min_ratio_individual": round(min_ratio_individual, 4),
            "cr4_mean_pga_ok": bool(cr4_ok),
            "cr4_mean_pga_g": round(mean_pga, 4),
            "cr4_agS_g": round(agS, 4),
            "cr4_agS_source": agS_source,
            "deficit_periods": [round(t, 3) for t in deficit_T[:10]],
            "all_criteria_ok": bool(overall_ok),
            "all_criteria_ok_scope": "mandatory_only",
            "mandatory_criteria": ("cr1_n_records_ok", "cr2_mean_90pct_ok",
                                   "cr4_mean_pga_ok"),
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
    Screening check of a scaled record set inspired by ASCE 7-22 ch. 16.

    What it checks: ≥ 11 records and mean single-component Sa ≥ 100 % of
    the target (MCER) in [0.2T1, 2T1].
    What ASCE 7-16/7-22 ask (secondary sources, see README): ≥ 11 PAIRS
    and the average of the maximum-direction (RotD100) spectra not below
    90 % of the target over the period range of §16.2. Since RotD100 ≥ any
    single component, passing this check implies passing the 90 %
    condition, but failing it does not prove the suite fails the standard.
    The exact period range of the standard is not reproduced.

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
        self.T_low, self.T_high = _period_range(self.T1, self.target_T)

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
        duplicates = find_duplicates(records)
        cr_n_ok    = n - len(duplicates) >= 11

        return {
            "code": "ASCE 7-22 §16.2",
            "T1": self.T1,
            "T_range": [self.T_low, self.T_high],
            "n_records": n,
            "n_unique_records": n - len(duplicates),
            "n_required": 11,
            "no_duplicates_ok": not duplicates,
            "cr1_n_records_ok": cr_n_ok,
            "cr2_mean_ge_mcer_ok": cr_mean_ok,
            "cr2_min_ratio": round(min_ratio, 4),
            "all_criteria_ok": cr_n_ok and cr_mean_ok and not duplicates,
            "scope": ("screening: single-component mean >= 100 % of target; "
                      "the standard uses RotD100 of pairs >= 90 %"),
        }
