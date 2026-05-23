"""
catalogs/renadic.py — RENADIC (Universidad de Chile) Chilean ground motions.

The RENADIC strong-motion network (Red Nacional de Acelerografos,
DIC, Universidad de Chile) distributes Chilean accelerograms in a
plain DAT format with 4 columns separated by whitespace:

    time[s]   ax[g]   ay[g]   az[g]

Some files instead use ``a_NS  a_EW  a_UD`` ordering without time;
the parser supports both via the ``has_time`` flag.

Source URL : https://www.renadic.cl/
Reference  : Boroschek R., Soto P., Leon R. (2010), "Registros del
             Terremoto del Maule, Mw=8.8, 27 de febrero 2010",
             Informe RENADIC 10/05, Universidad de Chile.

Status     : 5 hard-coded records (Concepcion 2010, Llolleo 1985,
             Maule 2010 at Constitucion / Angol / Concepcion-Centro).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from ..record import RecordMetadata, SeismicRecord
from ._common import CatalogEntry


RENADIC_RECORDS: list[CatalogEntry] = [
    CatalogEntry(
        name="Concepcion_2010_CCSP_L",
        event="Maule 2010 (Concepcion centro)",
        station="Concepcion San Pedro de la Paz",
        Mw=8.8, Rrup_km=110.0, Vs30_m_s=350.0, PGA_g=0.65,
        faulting="reverse", year=2010, country="CL",
        database="RENADIC",
        note="Subducción interplaca Maule.",
    ),
    CatalogEntry(
        name="Llolleo_1985_N10E",
        event="Valparaiso 1985",
        station="Llolleo",
        Mw=7.8, Rrup_km=42.0, Vs30_m_s=380.0, PGA_g=0.669,
        faulting="reverse", year=1985, country="CL",
        database="RENADIC",
        note="Mar del Plata canónico — perfil firme.",
    ),
    CatalogEntry(
        name="Constitucion_2010_L",
        event="Maule 2010",
        station="Constitucion",
        Mw=8.8, Rrup_km=85.0, Vs30_m_s=550.0, PGA_g=0.64,
        faulting="reverse", year=2010, country="CL",
        database="RENADIC",
        note="Cerca de epicentro Maule.",
    ),
    CatalogEntry(
        name="Angol_2010_L",
        event="Maule 2010",
        station="Angol",
        Mw=8.8, Rrup_km=70.0, Vs30_m_s=400.0, PGA_g=0.93,
        faulting="reverse", year=2010, country="CL",
        database="RENADIC",
        note="PGA muy alto, daños severos.",
    ),
    CatalogEntry(
        name="ConcepcionCentro_2010_L",
        event="Maule 2010",
        station="Concepcion Centro",
        Mw=8.8, Rrup_km=109.0, Vs30_m_s=305.0, PGA_g=0.40,
        faulting="reverse", year=2010, country="CL",
        database="RENADIC",
        note="Suelo blando, valle Concepcion.",
    ),
]


def load_renadic_dat(path: str | Path,
                     entry: CatalogEntry | None = None,
                     has_time: bool = True,
                     component: int = 0) -> SeismicRecord:
    """Parse a RENADIC .DAT accelerogram.

    Parameters
    ----------
    path : path to the .dat file (whitespace-separated columns).
    entry : optional catalog metadata to attach.
    has_time : if True, the first column is time [s]; if False the
        file contains only acceleration columns and the time vector
        is reconstructed from ``dt`` inferred from the first two rows
        of an implicit sample index (then ``dt=0.005`` is assumed
        unless the file embeds a header line "DT=...").
    component : index of the acceleration column to load (0, 1 or 2)
        AFTER excluding the time column.
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"RENADIC .dat not found: {p}")

    rows: list[list[float]] = []
    dt_hint: float | None = None
    for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#") or ln.startswith("%"):
            if "DT" in ln.upper() and "=" in ln:
                try:
                    dt_hint = float(ln.split("=")[-1].split()[0])
                except ValueError:
                    pass
            continue
        parts = ln.split()
        try:
            rows.append([float(x) for x in parts])
        except ValueError:
            continue

    if not rows:
        raise ValueError(f"No numeric data in RENADIC file: {p}")

    arr = np.asarray(rows, dtype=float)
    if has_time:
        if arr.shape[1] < 2:
            raise ValueError("Expected at least 2 columns when has_time=True")
        t = arr[:, 0]
        accel_cols = arr[:, 1:]
        if component >= accel_cols.shape[1]:
            component = 0
        a = accel_cols[:, component]
    else:
        if component >= arr.shape[1]:
            component = 0
        a = arr[:, component]
        dt = dt_hint or 0.005
        t = np.arange(a.size) * dt

    meta = RecordMetadata(
        name=entry.name if entry else p.stem,
        event=entry.event if entry else "Unknown",
        station=entry.station if entry else "Unknown",
        Mw=entry.Mw if entry else 0.0,
        Rrup=entry.Rrup_km if entry else 0.0,
        Rjb=entry.Rrup_km if entry else 0.0,
        vs30=entry.Vs30_m_s if entry else 0.0,
        faulting=entry.faulting if entry else "unknown",
        PGA_g=float(np.max(np.abs(a))),
        database="RENADIC",
    )
    return SeismicRecord(time=t, accel=a, metadata=meta)


__all__ = ["RENADIC_RECORDS", "load_renadic_dat"]
