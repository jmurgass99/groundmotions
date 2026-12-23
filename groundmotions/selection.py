"""
selection.py — Automatic record selection from a metadata catalog.
"""
from __future__ import annotations
import numpy as np
from dataclasses import dataclass, field
from .record import SeismicRecord, RecordMetadata
# Re-export the canonical RecordFilter (defined in filter.py) so that legacy
# imports `from groundmotions.selection import RecordFilter` keep working.
from .filter import RecordFilter  # noqa: F401
from .duplicates import find_duplicates


class RecordSelector:
    """
    Select N records from a candidate pool based on spectral compatibility.

    Parameters
    ----------
    target_T : np.ndarray  target spectrum periods [s]
    target_Sa : np.ndarray  target Sa [g]
    T_low, T_high : float  period range for matching
    n_select : int  number of records to select
    """

    def __init__(self, target_T: np.ndarray, target_Sa: np.ndarray,
                 T_low: float = 0.2, T_high: float = 2.0,
                 n_select: int = 7) -> None:
        self.target_T  = np.asarray(target_T,  dtype=float)
        self.target_Sa = np.asarray(target_Sa, dtype=float)
        self.T_low     = T_low
        self.T_high    = T_high
        self.n_select  = n_select

    def _spectral_error(self, record: SeismicRecord,
                         SF: float = 1.0, n_pts: int = 30) -> float:
        """MSE between scaled record spectrum and target in range."""
        from .spectra import ResponseSpectrum
        from .scaling import SpectralScaler
        T_range = np.linspace(self.T_low, self.T_high, n_pts)
        rs = ResponseSpectrum(record.scale(SF), T_range, xi=0.05)
        Sa_tgt = np.interp(T_range, self.target_T, self.target_Sa)
        err = np.mean((rs.Sa - Sa_tgt)**2)
        return float(err)

    def select(self, candidates: list[SeismicRecord],
               filt: RecordFilter | None = None,
               auto_scale: bool = True) -> dict:
        """
        Select the best N records from candidates.

        Parameters
        ----------
        candidates : list of SeismicRecord
        filt : RecordFilter | None  pre-filter on metadata
        auto_scale : bool  compute SF for each candidate before scoring

        Returns
        -------
        dict with selected records, SFs, and selection scores.
        """
        from .scaling import SpectralScaler

        scaler = SpectralScaler(self.target_T, self.target_Sa,
                                self.T_low, self.T_high)
        pool = []
        for rec in candidates:
            # Apply metadata filter
            if filt and not filt.matches(rec.metadata):
                continue

            # Compute scale factor
            within_limits = True
            if auto_scale:
                sf_result = scaler.scale_factor_uniform(rec)
                if "error" in sf_result:
                    # §8.12 (B51): no convertir {"SF": 1.0, "error": "Zero spectrum"}
                    # en un candidato escalado con SF=1.0 silencioso.
                    continue
                SF = float(sf_result["SF_clipped"])
                within_limits = bool(sf_result.get("within_limits", True))
            else:
                SF = 1.0

            err = self._spectral_error(rec, SF=SF)
            pool.append({
                "record": rec,
                "SF": SF,
                "within_limits": within_limits,
                "error": err,
            })

        # Sort by spectral error (best match first)
        pool.sort(key=lambda x: x["error"])
        # Un registro repetido no cuenta como otro acelerograma del lote.
        dup = find_duplicates([item["record"] for item in pool])
        selected = [it for i, it in enumerate(pool) if i not in dup][:self.n_select]

        return {
            "n_candidates_before_filter": len(candidates),
            "n_after_filter": len(pool),
            "n_selected": len(selected),
            "duplicates_skipped": [
                {"name": pool[i]["record"].metadata.name,
                 "duplicate_of": pool[j]["record"].metadata.name}
                for i, j in dup.items()],
            "selected": [
                {
                    "name": item["record"].metadata.name,
                    "SF": round(item["SF"], 4),
                    "within_limits": item["within_limits"],
                    "spectral_error": round(item["error"], 6),
                    "Mw": item["record"].metadata.Mw,
                    "Rjb_km": item["record"].metadata.Rjb,
                    "vs30_ms": item["record"].metadata.vs30,
                    "PGA_g": round(item["record"].PGA(), 4),
                }
                for item in selected
            ],
            "records": [item["record"] for item in selected],
            "SFs": [item["SF"] for item in selected],
        }
