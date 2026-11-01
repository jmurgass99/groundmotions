"""
catalogs/upc_hw1.py — Records and metadata used in UPC HW1.

The Universitat Politècnica de Catalunya course
"Earthquake Engineering" (M.Sc. Structural & Construction Engineering)
HW1 typically asks students to compute response spectra for three
acelerograms scaled to specific PGAs (~0.2 g, ~0.3 g, ~0.4 g).

The three records used here are stylised representatives of the
HW1 set; the original waveforms are private (provided by the course
as a MATLAB .mat). We synthesise modulated white-noise stand-ins
with the same PGA, duration and dt so that pipeline tests can run
without redistributing copyrighted material.

Source URL : https://etsab.upc.edu/ (course internal)
Reference  : UPC EE course HW1, "Linear-elastic response spectra".

Status     : Metadata + synthetic placeholders. Replace the .npy /
             .dat with the official waveform to obtain reference
             numerical results.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from ..record import RecordMetadata, SeismicRecord
from ._common import CatalogEntry


HW1_RECORDS: list[CatalogEntry] = [
    CatalogEntry(
        name="HW1_R1_low",
        event="HW1 record 1 (low PGA)",
        station="UPC-HW1-R1",
        Mw=6.0, Rrup_km=20.0, Vs30_m_s=360.0, PGA_g=0.20,
        faulting="strike-slip", year=0, country="ES",
        database="UPC HW1",
        note="Synthetic stand-in (~0.20 g).",
    ),
    CatalogEntry(
        name="HW1_R2_med",
        event="HW1 record 2 (medium PGA)",
        station="UPC-HW1-R2",
        Mw=6.5, Rrup_km=15.0, Vs30_m_s=300.0, PGA_g=0.30,
        faulting="reverse", year=0, country="ES",
        database="UPC HW1",
        note="Synthetic stand-in (~0.30 g).",
    ),
    CatalogEntry(
        name="HW1_R3_high",
        event="HW1 record 3 (high PGA)",
        station="UPC-HW1-R3",
        Mw=7.0, Rrup_km=8.0, Vs30_m_s=270.0, PGA_g=0.40,
        faulting="reverse", year=0, country="ES",
        database="UPC HW1",
        note="Synthetic stand-in (~0.40 g).",
    ),
]


def _synthetic(seed: int, pga: float,
               duration: float = 20.0, dt: float = 0.01) -> SeismicRecord:
    rng = np.random.default_rng(seed)
    n = int(duration / dt) + 1
    t = np.linspace(0.0, duration, n)
    env = np.where(t < 3.0, t / 3.0, np.exp(-(t - 3.0) * 0.15))
    noise = rng.standard_normal(n)
    a = noise * env
    a = a * pga / float(np.max(np.abs(a)))
    return SeismicRecord(
        time=t, accel=a,
        metadata=RecordMetadata(PGA_g=float(np.max(np.abs(a)))),
    )


def load_hw1_record(index: int, path: str | Path | None = None) -> SeismicRecord:
    """Return one of the three HW1 records.

    Parameters
    ----------
    index : 0, 1 or 2 (matching ``HW1_RECORDS``).
    path  : optional path to a real PEER .AT2 file. With ``path=None`` a
            synthetic placeholder (modulated white noise) is generated with
            the catalog PGA and flagged in ``metadata.database``. A path
            that does not exist raises ``FileNotFoundError`` (before, it
            silently returned the synthetic placeholder).
    """
    if not 0 <= index < len(HW1_RECORDS):
        raise IndexError(
            f"HW1 record index must be 0..{len(HW1_RECORDS) - 1}, got {index}"
        )
    entry = HW1_RECORDS[index]

    if path is not None:
        if not Path(path).exists():
            raise FileNotFoundError(f"HW1 record file not found: {path}")
        from ..parsers.at2 import parse_at2
        return parse_at2(path)

    seeds = (101, 202, 303)
    rec = _synthetic(seed=seeds[index], pga=entry.PGA_g)
    rec.metadata.name = entry.name
    rec.metadata.event = entry.event
    rec.metadata.station = entry.station
    rec.metadata.Mw = entry.Mw
    rec.metadata.Rrup = entry.Rrup_km
    rec.metadata.Rjb = None   # el catálogo solo trae Rrup (Rjb <= Rrup)
    rec.metadata.vs30 = entry.Vs30_m_s
    rec.metadata.faulting = entry.faulting
    rec.metadata.PGA_g = entry.PGA_g
    rec.metadata.database = entry.database + " (synthetic placeholder)"
    return rec


__all__ = ["HW1_RECORDS", "load_hw1_record"]
