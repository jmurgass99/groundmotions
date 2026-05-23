"""
visualization.py — Matplotlib helpers for accelerogram inspection.

All functions return the created ``matplotlib.figure.Figure`` so the
caller can either ``fig.savefig(...)`` or display it interactively.
``matplotlib`` is imported lazily so the rest of the library remains
usable in headless environments where matplotlib is not installed.
"""
from __future__ import annotations
from typing import Iterable
import numpy as np

from .record import SeismicRecord
from .spectra import ResponseSpectrum


def _mpl():
    try:
        import matplotlib.pyplot as plt
        return plt
    except ImportError as exc:  # pragma: no cover
        raise ImportError(
            "matplotlib is required for seismicrecordsjm.visualization"
        ) from exc


# ---------------------------------------------------------------------
# Time-history plots
# ---------------------------------------------------------------------
def plot_time_history(record: SeismicRecord, ax=None, **kwargs):
    """Plot a single accelerogram (accel in g vs time in s)."""
    plt = _mpl()
    if ax is None:
        fig, ax = plt.subplots(figsize=(9, 3))
    else:
        fig = ax.figure
    ax.plot(record.time, record.accel,
            label=record.metadata.name, **kwargs)
    ax.set_xlabel("Time [s]")
    ax.set_ylabel("Acceleration [g]")
    ax.axhline(0, color="0.6", lw=0.5)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right", fontsize=8)
    return fig


def plot_time_histories_stacked(records: Iterable[SeismicRecord],
                                SFs: list[float] | None = None,
                                share_axis: bool = True):
    """Vertically stack the (optionally scaled) accelerograms."""
    plt = _mpl()
    records = list(records)
    n = len(records)
    if n == 0:
        raise ValueError("No records provided")
    SFs = SFs or [1.0] * n
    fig, axes = plt.subplots(n, 1, figsize=(9, 1.6 * n),
                             sharex=share_axis, sharey=share_axis)
    if n == 1:
        axes = [axes]
    for ax, rec, SF in zip(axes, records, SFs):
        scaled = rec.scale(SF)
        ax.plot(scaled.time, scaled.accel, lw=0.8)
        ax.axhline(0, color="0.6", lw=0.5)
        ax.set_ylabel(f"{rec.metadata.name}\n[g]", fontsize=8)
        ax.grid(True, alpha=0.3)
    axes[-1].set_xlabel("Time [s]")
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------
# Spectrum plots
# ---------------------------------------------------------------------
def plot_spectra(records: list[SeismicRecord],
                 SFs: list[float] | None = None,
                 target_T: np.ndarray | None = None,
                 target_Sa: np.ndarray | None = None,
                 T_low: float | None = None, T_high: float | None = None,
                 xi: float = 0.05,
                 n_T: int = 100,
                 show_mean: bool = True,
                 show_band: bool = True):
    """
    Plot individual scaled spectra + mean vs. target spectrum.

    Parameters
    ----------
    records : list[SeismicRecord]
    SFs : list[float], optional   scale factors (default all 1.0)
    target_T, target_Sa : optional target elastic spectrum (EC8 / MCER)
    T_low, T_high : float         shade the scaling band [0.2T1, 2T1]
    """
    plt = _mpl()
    SFs = SFs or [1.0] * len(records)

    T_max = 4.0
    if target_T is not None:
        T_max = max(T_max, float(np.max(target_T)))
    T = np.linspace(0.02, T_max, n_T)

    fig, ax = plt.subplots(figsize=(8, 5))

    all_Sa = []
    for rec, SF in zip(records, SFs):
        rs = ResponseSpectrum(rec.scale(SF), T, xi=xi)
        ax.plot(T, rs.Sa, color="0.7", lw=0.7, alpha=0.9)
        all_Sa.append(rs.Sa)

    if all_Sa and show_mean:
        mean = np.mean(all_Sa, axis=0)
        ax.plot(T, mean, color="C0", lw=2.2, label="Mean of scaled records")
        if show_band:
            mn = np.min(all_Sa, axis=0)
            mx = np.max(all_Sa, axis=0)
            ax.fill_between(T, mn, mx, color="C0", alpha=0.12,
                            label="Min–max envelope")

    if target_T is not None and target_Sa is not None:
        Se = np.interp(T, target_T, target_Sa)
        ax.plot(T, Se, color="C3", lw=2.0, label="Target Se(T)")
        ax.plot(T, 0.9 * Se, color="C3", lw=1.0, ls="--",
                label="0.9·Se(T)  (EC8 floor)")

    if T_low is not None and T_high is not None:
        ax.axvspan(T_low, T_high, color="orange", alpha=0.12,
                   label=f"Scaling band [{T_low:.2f}, {T_high:.2f}] s")

    ax.set_xlabel("Period T [s]")
    ax.set_ylabel("Sa [g]")
    ax.set_xlim(0, T_max)
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(fontsize=9, loc="upper right")
    fig.tight_layout()
    return fig


__all__ = ["plot_time_history", "plot_time_histories_stacked", "plot_spectra"]
