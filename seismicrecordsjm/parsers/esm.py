"""
parsers/esm.py — ESM (Engineering Strong-Motion) ASCII parser.

The European ESM database (https://esm-db.eu/) distributes accelerograms
as ASCII files with ~55 header lines of ``KEY: value`` pairs followed by
one acceleration value per line, typically in **cm/s²**.

Common header keys parsed here:

  EVENT_NAME                  → metadata.event
  EVENT_DATE_YYYYMMDD         → kept in metadata.event suffix
  MAGNITUDE_W                 → metadata.Mw
  NETWORK / STATION_CODE      → metadata.station
  EPICENTRAL_DISTANCE_KM      → metadata.Rjb (used as proxy if Rjb absent)
  JOYNER_BOORE_DISTANCE_KM    → metadata.Rjb
  RUPTURE_DISTANCE_KM         → metadata.Rrup
  VS30_M/S                    → metadata.vs30
  FOCAL_MECHANISM             → metadata.faulting
  SAMPLING_INTERVAL_S         → dt
  NDATA                       → npts
  UNITS                       → unit of acceleration data

Notes
-----
The ESM ASCII spec evolves; if a field is missing it is silently
skipped. FIXME: verify the exact header keys against a current ESM
sample download — they are listed at https://esm-db.eu/#/products/format.
"""
from __future__ import annotations
from pathlib import Path
import numpy as np

from ..record import SeismicRecord, RecordMetadata

_G = 9.80665  # m/s²

_FAULT_MAP = {
    "SS": "strike-slip", "STRIKE-SLIP": "strike-slip", "SS-FAULT": "strike-slip",
    "TF": "reverse",     "REVERSE": "reverse",         "THRUST": "reverse",
    "NF": "normal",      "NORMAL": "normal",
    "OF": "oblique",     "OBLIQUE": "oblique",
}


def _to_g(value: float, unit: str) -> float:
    """Convert a sample value to g given an ESM unit string."""
    u = unit.strip().lower().replace(" ", "")
    if u in ("g",):
        return value
    if u in ("cm/s^2", "cm/s2", "gal"):
        return value / (_G * 100.0)
    if u in ("m/s^2", "m/s2"):
        return value / _G
    if u in ("mg",):
        return value * 1.0e-3
    # Default fallback: assume cm/s² (ESM standard)
    return value / (_G * 100.0)


def parse_esm(filepath: str | Path,
              metadata: RecordMetadata | None = None) -> SeismicRecord:
    """
    Parse an ESM (Engineering Strong-Motion) ASCII accelerogram.

    Returns
    -------
    SeismicRecord
        Acceleration converted to **g**.
    """
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"ESM file not found: {filepath}")

    text  = filepath.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()

    hdr: dict[str, str] = {}
    data_start = 0
    for i, ln in enumerate(lines):
        if ":" in ln:
            k, _, v = ln.partition(":")
            k = k.strip().upper()
            v = v.strip()
            if k and v:
                hdr[k] = v
                continue
        # First fully-numeric line marks the start of data
        stripped = ln.strip()
        if not stripped:
            continue
        try:
            float(stripped.split()[0])
            data_start = i
            break
        except ValueError:
            continue

    dt = float(hdr.get("SAMPLING_INTERVAL_S", hdr.get("SAMPLING_INTERVAL", 0)) or 0)
    if dt <= 0:
        raise ValueError(
            f"Missing or invalid SAMPLING_INTERVAL_S in ESM header: {filepath}"
        )

    npts_str = hdr.get("NDATA", hdr.get("NPTS", ""))
    try:
        npts = int(npts_str)
    except (TypeError, ValueError):
        npts = None

    unit = hdr.get("UNITS", "cm/s^2")

    raw: list[float] = []
    for ln in lines[data_start:]:
        parts = ln.split()
        if not parts:
            continue
        try:
            raw.extend(float(p) for p in parts)
        except ValueError:
            break
    if not raw:
        raise ValueError(f"No numeric data found in ESM file: {filepath}")
    if npts and len(raw) > npts:
        raw = raw[:npts]

    a_native = np.asarray(raw, dtype=float)
    a = np.array([_to_g(v, unit) for v in a_native], dtype=float)
    t = np.arange(a.size) * dt

    # ----- metadata --------------------------------------------------
    def _f(k: str, default: float = 0.0) -> float:
        try:
            return float(hdr.get(k, default))
        except (TypeError, ValueError):
            return default

    fm  = hdr.get("FOCAL_MECHANISM", "").upper().strip()
    rjb = _f("JOYNER_BOORE_DISTANCE_KM", _f("EPICENTRAL_DISTANCE_KM"))
    meta = metadata or RecordMetadata(
        name=filepath.stem,
        event=hdr.get("EVENT_NAME", "Unknown")
              + (f" ({hdr.get('EVENT_DATE_YYYYMMDD','')})"
                 if "EVENT_DATE_YYYYMMDD" in hdr else ""),
        station=f"{hdr.get('NETWORK','')}/{hdr.get('STATION_CODE','')}".strip("/"),
        Mw=_f("MAGNITUDE_W"),
        Rjb=rjb,
        Rrup=_f("RUPTURE_DISTANCE_KM", rjb),
        vs30=_f("VS30_M/S"),
        faulting=_FAULT_MAP.get(fm, "unknown"),
        PGA_g=float(np.max(np.abs(a))),
        database="ESM",
    )
    return SeismicRecord(time=t, accel=a, metadata=meta)
