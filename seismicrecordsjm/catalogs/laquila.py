"""
catalogs/laquila.py — L'Aquila 2009 (Italy) record loader.

Mainshock metadata:
    * Event     : L'Aquila (Abruzzo), 6 April 2009 01:32 UTC
    * Magnitude : Mw 6.3
    * Mechanism : Normal faulting
    * Station   : AQK (AQU network), Rrup = 4.6 km, Vs30 = 717 m/s

Source URL : https://esm-db.eu/  (Engineering Strong-Motion DB)
Reference  : Luzi L. et al. (2020), "Engineering Strong-Motion
             Database (ESM) flatfile", INGV. doi:10.13127/esm.2

Status     : Metadata-only catalog + synthetic placeholder.
             Real waveform must be downloaded from ESM as .ascii
             and loaded via :func:`load_laquila`.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from ..parsers.esm import parse_esm
from ..record import RecordMetadata, SeismicRecord
from ._common import CatalogEntry


LAQUILA_2009 = CatalogEntry(
    name="LAquila_2009_AQK_EW",
    event="L'Aquila 2009-04-06",
    station="AQK",
    Mw=6.3,
    Rrup_km=4.6,
    Vs30_m_s=717.0,
    PGA_g=0.330,
    faulting="normal",
    year=2009,
    country="IT",
    database="ESM (INGV)",
    note="Mainshock near-fault record used in UPC HW1.",
)


def load_laquila(path: str | Path | None = None) -> SeismicRecord:
    """Load the L'Aquila AQK record.

    If ``path`` points to an ESM .ascii file, it is parsed; otherwise
    a deterministic *synthetic* placeholder is returned with the
    correct PGA (0.33 g) and Mw=6.3 metadata so downstream code can
    be exercised without distributing the copyrighted waveform.
    """
    if path is not None and Path(path).exists():
        rec = parse_esm(path)
        # Overwrite/augment metadata with the catalog values
        m = rec.metadata
        m.event = LAQUILA_2009.event
        m.station = LAQUILA_2009.station
        m.Mw = LAQUILA_2009.Mw
        m.Rrup = LAQUILA_2009.Rrup_km
        m.Rjb = LAQUILA_2009.Rrup_km
        m.vs30 = LAQUILA_2009.Vs30_m_s
        m.faulting = LAQUILA_2009.faulting
        m.database = LAQUILA_2009.database
        return rec

    # Synthetic placeholder — modulated white noise scaled to PGA.
    rng = np.random.default_rng(2009)
    dt = 0.005
    duration = 20.0
    n = int(duration / dt) + 1
    t = np.linspace(0.0, duration, n)
    env = np.where(t < 3.0, t / 3.0, np.exp(-(t - 3.0) * 0.20))
    noise = rng.standard_normal(n)
    a = noise * env
    a = a * LAQUILA_2009.PGA_g / float(np.max(np.abs(a)))

    meta = RecordMetadata(
        name=LAQUILA_2009.name,
        event=LAQUILA_2009.event,
        station=LAQUILA_2009.station,
        Mw=LAQUILA_2009.Mw,
        Rjb=LAQUILA_2009.Rrup_km,
        Rrup=LAQUILA_2009.Rrup_km,
        vs30=LAQUILA_2009.Vs30_m_s,
        faulting=LAQUILA_2009.faulting,
        PGA_g=LAQUILA_2009.PGA_g,
        database=LAQUILA_2009.database + " (synthetic placeholder)",
    )
    return SeismicRecord(time=t, accel=a, metadata=meta)


__all__ = ["LAQUILA_2009", "load_laquila"]
