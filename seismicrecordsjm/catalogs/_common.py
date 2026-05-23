"""Common dataclass for hardcoded catalog metadata (no waveform)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CatalogEntry:
    """Metadata-only catalog entry — waveform loaded on demand."""
    name: str
    event: str
    station: str
    Mw: float
    Rrup_km: float
    Vs30_m_s: float
    PGA_g: float
    faulting: str = "unknown"
    year: int = 0
    country: str = "??"
    database: str = "unknown"
    note: str = ""


__all__ = ["CatalogEntry"]
