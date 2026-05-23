"""
scaling.py — Spectral scaling methods for ground motion records.

Methods:
  1. Uniform Scale Factor (SF): minimize SRSS error in [T1_low, T1_high]
  2. Mean spectrum matching: EC8 §3.2.3.1 criterion
"""
from __future__ import annotations
import numpy as np
from dataclasses import dataclass


@dataclass
class SpectralScaler:
    """
    Compute scale factors to match a target spectrum.

    Parameters
    ----------
    target_T : np.ndarray    periods of the target spectrum [s]
    target_Sa : np.ndarray   target Sa values [g]
    T_low : float            lower period of scaling range [s]
    T_high : float           upper period of scaling range [s]
    SF_min : float           minimum allowable scale factor (default 0.25)
    SF_max : float           maximum allowable scale factor (default 4.0)
    """
    target_T:  np.ndarray
    target_Sa: np.ndarray
    T_low:  float = 0.2
    T_high: float = 2.0
    SF_min: float = 0.25
    SF_max: float = 4.0

    def __post_init__(self) -> None:
        self.target_T  = np.asarray(self.target_T,  dtype=float)
        self.target_Sa = np.asarray(self.target_Sa, dtype=float)

    def _target_at_range(self, T_range: np.ndarray) -> np.ndarray:
        """Interpolate target spectrum at given periods."""
        return np.interp(T_range, self.target_T, self.target_Sa)

    def scale_factor_uniform(self, record, n_points: int = 50) -> dict:
        """
        Compute uniform scale factor SF such that the scaled spectrum
        minimizes the mean squared error vs. target in [T_low, T_high].

        SF = Σ(Sa_target · Sa_record) / Σ(Sa_record²)   (least squares)

        Parameters
        ----------
        record : SeismicRecord

        Returns
        -------
        dict with SF, clipped_SF, and quality metric.
        """
        from .spectra import ResponseSpectrum
        T_range = np.linspace(self.T_low, self.T_high, n_points)

        rs = ResponseSpectrum(record, T_range, xi=0.05)
        Sa_rec = rs.Sa                               # [g]
        Sa_tgt = self._target_at_range(T_range)      # [g]

        # Least-squares SF
        denom = np.sum(Sa_rec**2)
        if denom < 1e-12:
            return {"SF": 1.0, "error": "Zero spectrum"}

        SF = np.sum(Sa_tgt * Sa_rec) / denom
        SF_clipped = float(np.clip(SF, self.SF_min, self.SF_max))

        # Quality metric: ratio of mean scaled Sa to mean target Sa
        Sa_scaled_mean = np.mean(Sa_rec * SF_clipped)
        Sa_target_mean = np.mean(Sa_tgt)
        ratio = Sa_scaled_mean / Sa_target_mean if Sa_target_mean > 0 else 0

        return {
            "SF": round(float(SF), 4),
            "SF_clipped": round(SF_clipped, 4),
            "within_limits": abs(SF - SF_clipped) < 1e-6,
            "mean_ratio": round(ratio, 4),
            "T_low": self.T_low,
            "T_high": self.T_high,
        }

    def scale_factor_peak(self, record) -> dict:
        """
        Simple peak scaling: SF = PGA_target / PGA_record.
        Fast but less accurate than spectral matching.
        """
        PGA_tgt = float(np.interp(0.0, self.target_T, self.target_Sa))
        if PGA_tgt <= 0:
            # Use value at T→0 (spectral plateau)
            PGA_tgt = float(self.target_Sa[0])
        PGA_rec = record.PGA()
        if PGA_rec == 0:
            return {"SF": 1.0, "error": "Zero PGA"}
        SF = PGA_tgt / PGA_rec
        SF_clipped = float(np.clip(SF, self.SF_min, self.SF_max))
        return {
            "SF": round(SF, 4),
            "SF_clipped": round(SF_clipped, 4),
            "PGA_target_g": round(PGA_tgt, 4),
            "PGA_record_g": round(PGA_rec, 4),
        }

    def mean_scaled_spectrum(self, records: list,
                              SFs: list[float],
                              n_points: int = 100) -> dict:
        """
        Compute mean of the scaled spectra over the scaling range.

        Parameters
        ----------
        records : list of SeismicRecord
        SFs : list of scale factors (same order as records)
        n_points : int

        Returns
        -------
        dict with T, Sa_mean, Sa_min, Sa_max [g]
        """
        from .spectra import ResponseSpectrum
        T_range = np.linspace(self.T_low, self.T_high, n_points)
        all_Sa  = []
        for rec, SF in zip(records, SFs):
            rec_scaled = rec.scale(SF)
            rs = ResponseSpectrum(rec_scaled, T_range, xi=0.05)
            all_Sa.append(rs.Sa)

        Sa_matrix = np.array(all_Sa)  # [n_records, n_T]
        Sa_mean   = np.mean(Sa_matrix, axis=0)
        Sa_min    = np.min(Sa_matrix,  axis=0)
        Sa_max    = np.max(Sa_matrix,  axis=0)

        return {
            "T": T_range.tolist(),
            "Sa_mean_g": Sa_mean.tolist(),
            "Sa_min_g":  Sa_min.tolist(),
            "Sa_max_g":  Sa_max.tolist(),
            "n_records": len(records),
        }
