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
  JOYNER_BOORE_DISTANCE_KM    → metadata.Rjb
  RUPTURE_DISTANCE_KM         → metadata.Rrup
  VS30_M/S                    → metadata.vs30
  FOCAL_MECHANISM             → metadata.faulting
  SAMPLING_INTERVAL_S         → dt
  NDATA                       → npts
  UNITS                       → unit of acceleration data

Notes
-----
A missing seismological field (Mw, Rjb, Rrup, vs30) is left as ``None``
(unknown); no proxy is used (epicentral distance is not Rjb, Rjb is not
Rrup). A missing UNITS key means cm/s² (the ESM default); an unrecognised
one raises ``ParseError``, as does a DATA_TYPE other than acceleration or a
peak that disagrees with the header PGA_CM/S^2. The header keys were checked
against two files of the Turkish AFAD archive, which use the same DYNA 1.2
header; no file downloaded from ESM itself has been checked.
"""
from __future__ import annotations
from pathlib import Path
import numpy as np

from ..exceptions import ParseError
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
    if u in ("cm/s^2", "cm/s2", "cm/s²", "gal", "cm/sn2", "cm/sn^2"):
        return value / (_G * 100.0)
    if u in ("m/s^2", "m/s2", "m/s²"):
        return value / _G
    if u in ("mg",):
        return value * 1.0e-3
    raise ParseError(f"Unrecognised UNITS in ESM header: {unit!r}")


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

    data_type = hdr.get("DATA_TYPE", "ACCELERATION").upper()
    if not data_type.startswith("ACC"):
        raise ParseError(f"DATA_TYPE is {data_type!r}, not acceleration: {filepath}")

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
    if npts and len(raw) < npts:
        raise ParseError(
            f"Truncated ESM file: header declares NDATA={npts} but only "
            f"{len(raw)} values were read: {filepath}"
        )
    if npts and len(raw) > npts:
        raw = raw[:npts]

    a_native = np.asarray(raw, dtype=float)
    a = np.array([_to_g(v, unit) for v in a_native], dtype=float)
    t = np.arange(a.size) * dt

    # ----- metadata --------------------------------------------------
    # Un campo ausente o ilegible es None (desconocido), nunca 0.0: Mw = 0 y
    # vs30 = 0 son imposibles y Rjb/Rrup = 0 significa «sobre la rotura».
    # Tampoco se usan sustitutos: la distancia epicentral no es Rjb y Rjb no
    # es Rrup (Rjb <= Rrup siempre).
    def _f(k: str) -> float | None:
        try:
            return float(hdr[k])
        except (KeyError, TypeError, ValueError):
            return None

    pga_hdr = _f("PGA_CM/S^2")
    if pga_hdr:
        pga = float(np.max(np.abs(a))) * _G * 100.0
        if abs(pga - abs(pga_hdr)) > 0.02 * abs(pga_hdr):
            raise ParseError(
                f"Peak of the data ({pga:.4g} cm/s²) disagrees with the header "
                f"PGA_CM/S^2 ({pga_hdr:g}): wrong UNITS or altered file: {filepath}"
            )

    fm  = hdr.get("FOCAL_MECHANISM", "").upper().strip()
    meta = metadata or RecordMetadata(
        name=filepath.stem,
        event=hdr.get("EVENT_NAME", "Unknown")
              + (f" ({hdr.get('EVENT_DATE_YYYYMMDD','')})"
                 if "EVENT_DATE_YYYYMMDD" in hdr else ""),
        station=f"{hdr.get('NETWORK','')}/{hdr.get('STATION_CODE','')}".strip("/"),
        Mw=_f("MAGNITUDE_W"),
        Rjb=_f("JOYNER_BOORE_DISTANCE_KM"),
        Rrup=_f("RUPTURE_DISTANCE_KM"),
        vs30=_f("VS30_M/S"),
        faulting=_FAULT_MAP.get(fm, "unknown"),
        PGA_g=float(np.max(np.abs(a))),
        database="ESM",
    )
    return SeismicRecord(time=t, accel=a, metadata=meta)
