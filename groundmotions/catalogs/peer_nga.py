"""
catalogs/peer_nga.py — PEER NGA-West2 top selections.

A small hard-coded subset of well-known ground motions from the
PEER NGA-West2 database (https://ngawest2.berkeley.edu/). The
catalog stores *metadata only*: time-history files (.at2) are not
redistributed and must be downloaded by the user from PEER under
their license agreement.

Source URL : https://ngawest2.berkeley.edu/
Reference  : Ancheta T. et al. (2014), "NGA-West2 Database",
             Earthquake Spectra 30(3), 989-1005.

Status     : 5 of top 30 records seeded (Northridge, Loma Prieta,
             El Centro / Imperial Valley, Kobe, Chi-Chi).
"""
from __future__ import annotations

from pathlib import Path

from ..parsers.at2 import parse_at2
from ..record import RecordMetadata, SeismicRecord
from ._common import CatalogEntry


PEER_NGA_TOP: list[CatalogEntry] = [
    CatalogEntry(
        name="RSN1086_NORTHR_SYL360",
        event="Northridge-01",
        station="Sylmar - Olive View Med FF",
        Mw=6.69, Rrup_km=5.30, Vs30_m_s=440.5, PGA_g=0.604,
        faulting="reverse", year=1994, country="US",
        database="PEER NGA-West2",
        note="Strong near-fault pulse, Sylmar.",
    ),
    CatalogEntry(
        name="RSN752_LOMAP_CAP000",
        event="Loma Prieta",
        station="Capitola",
        Mw=6.93, Rrup_km=15.20, Vs30_m_s=288.6, PGA_g=0.529,
        faulting="oblique", year=1989, country="US",
        database="PEER NGA-West2",
        note="Classic Bay Area strong motion.",
    ),
    CatalogEntry(
        name="RSN6_IMPVALL_I-ELC180",
        event="Imperial Valley-02 (El Centro)",
        station="El Centro Array #9",
        Mw=6.95, Rrup_km=6.09, Vs30_m_s=213.4, PGA_g=0.281,
        faulting="strike-slip", year=1940, country="US",
        database="PEER NGA-West2",
        note="Canonical El Centro NS component (PEER RSN 6).",
    ),
    CatalogEntry(
        name="RSN1119_KOBE_TAK000",
        event="Kobe",
        station="Takatori",
        Mw=6.90, Rrup_km=1.47, Vs30_m_s=256.0, PGA_g=0.611,
        faulting="strike-slip", year=1995, country="JP",
        database="PEER NGA-West2",
        note="Near-fault forward directivity pulse.",
    ),
    CatalogEntry(
        name="RSN1244_CHICHI_CHY101-N",
        event="Chi-Chi",
        station="CHY101",
        Mw=7.62, Rrup_km=9.94, Vs30_m_s=258.9, PGA_g=0.353,
        faulting="reverse", year=1999, country="TW",
        database="PEER NGA-West2",
        note="Large magnitude, soft soil.",
    ),
]


def load_peer_at2(path: str | Path,
                  entry: CatalogEntry | None = None) -> SeismicRecord:
    """Load a PEER ``.at2`` file and (optionally) attach catalog metadata.

    Parameters
    ----------
    path : path to the user-downloaded .at2
    entry : optional :class:`CatalogEntry` whose metadata will be
            attached to the returned :class:`SeismicRecord`.
    """
    if entry is None:
        return parse_at2(path)
    meta = RecordMetadata(
        name=entry.name,
        event=entry.event,
        station=entry.station,
        Mw=entry.Mw,
        # El catálogo solo trae Rrup; Rjb <= Rrup siempre, así que copiarlo
        # sobrestima Rjb y puede excluir registros de campo cercano. Se deja
        # desconocido (mismo criterio que RENADIC).
        Rjb=None,
        Rrup=entry.Rrup_km,
        vs30=entry.Vs30_m_s,
        faulting=entry.faulting,
        PGA_g=entry.PGA_g,
        database=entry.database,
    )
    return parse_at2(path, metadata=meta)


def get_entry(name: str) -> CatalogEntry | None:
    """Lookup a catalog entry by canonical name (case-insensitive)."""
    target = name.lower().strip()
    for e in PEER_NGA_TOP:
        if e.name.lower() == target:
            return e
    return None


__all__ = ["PEER_NGA_TOP", "CatalogEntry", "load_peer_at2", "get_entry"]
