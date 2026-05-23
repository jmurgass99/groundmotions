"""
seismicrecordsjm.catalogs
=========================
Curated catalogs of well-known accelerograms from public databases.

Each module exposes:
  * a small list of hard-coded :class:`CatalogEntry` records with the
    seismological metadata (Mw, Rrup, Vs30, ...) — **no waveforms**;
  * a ``load_*`` helper to parse the corresponding native file format
    once the user downloads the real record (see docs/datasets/*.md
    for source URLs).

The catalogs are intentionally minimal (5 records per dataset). They
are intended as seeds for record selection workflows, not as a
distribution of copyrighted ground motions.
"""
from .peer_nga import PEER_NGA_TOP, CatalogEntry, load_peer_at2
from .renadic import RENADIC_RECORDS, load_renadic_dat
from .laquila import LAQUILA_2009, load_laquila
from .upc_hw1 import HW1_RECORDS, load_hw1_record

__all__ = [
    "CatalogEntry",
    "PEER_NGA_TOP",
    "load_peer_at2",
    "RENADIC_RECORDS",
    "load_renadic_dat",
    "LAQUILA_2009",
    "load_laquila",
    "HW1_RECORDS",
    "load_hw1_record",
]
