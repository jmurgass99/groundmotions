"""
seismicrecordsjm.parsers
========================
Parsers for accelerogram file formats:

  * AT2  — PEER NGA-West2 (`at2.py`)
  * CSV  — generic 2-column time/accel (`csv_parser.py`)
  * ESM  — Engineering Strong-Motion ASCII (`esm.py`)

All parsers return a :class:`seismicrecordsjm.record.SeismicRecord`
with acceleration expressed in **g**.
"""
from .at2 import parse_at2, write_at2
from .csv_parser import parse_csv
from .esm import parse_esm

__all__ = ["parse_at2", "write_at2", "parse_csv", "parse_esm"]
