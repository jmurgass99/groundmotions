"""
parsers/csv_parser.py — Generic CSV / ASCII columnar accelerogram parser.

Auto-detects:
  * Delimiter (`,`, `;`, whitespace, `\t`)
  * Number of header rows

The unit of the acceleration column is NOT detected: it is the ``unit``
argument (``g`` by default; ``mg``, ``m/s2``, ``m/s²``, ``cm/s2``,
``cm/s²``, ``gal``). An unknown unit raises ``ValueError`` instead of
being read as g.

The file must contain (at minimum) a time column and an acceleration
column. Optionally a single column is also supported, in which case a
``dt`` must be supplied.
"""
from __future__ import annotations
from pathlib import Path
import numpy as np

from ..record import SeismicRecord, RecordMetadata

_G = 9.80665  # m/s² (standard gravity)

_UNIT_TO_G = {
    "g":      1.0,
    "mg":     1.0e-3,
    "m/s2":   1.0 / _G,
    "m/s^2":  1.0 / _G,
    "m/s**2": 1.0 / _G,
    "cm/s2":  1.0 / (_G * 100.0),
    "cm/s^2": 1.0 / (_G * 100.0),
    "gal":    1.0 / (_G * 100.0),  # 1 gal = 1 cm/s²
    "cm/s/s": 1.0 / (_G * 100.0),
    "m/s/s":  1.0 / _G,
}


def _sniff_delimiter(sample: str) -> str:
    """Return the most likely column delimiter for a text sample."""
    candidates = [",", ";", "\t"]
    counts = {d: sample.count(d) for d in candidates}
    best = max(counts, key=counts.get)
    if counts[best] == 0:
        return None  # whitespace-delimited
    return best


def _detect_header_rows(lines: list[str], delim: str | None) -> int:
    """Return the index of the first numeric data row."""
    for i, ln in enumerate(lines):
        ln = ln.strip()
        if not ln or ln.startswith(("#", "%", "//")):
            continue
        parts = ln.split(delim) if delim else ln.split()
        try:
            [float(p) for p in parts[:2]]
            return i
        except ValueError:
            continue
    return 0


def _normalize_unit(unit: str) -> float:
    """Return multiplicative factor to convert to g."""
    u = unit.strip().lower().replace(" ", "").replace("²", "2")
    if u in _UNIT_TO_G:
        return _UNIT_TO_G[u]
    # Antes: cualquier unidad no reconocida se leía como g. «m/s²» (con el
    # superíndice que usa este mismo docstring) multiplicaba la aceleración
    # por 9,81 sin aviso. Una unidad desconocida es un dato que falta.
    raise ValueError(
        f"Unidad de aceleración no reconocida: {unit!r}. "
        f"Admitidas: {sorted(_UNIT_TO_G)} (también con '²')."
    )


def parse_csv(filepath: str | Path,
              time_col: int = 0,
              accel_col: int = 1,
              unit: str = "g",
              dt: float | None = None,
              metadata: RecordMetadata | None = None,
              delimiter: str | None = None) -> SeismicRecord:
    """
    Parse a CSV/ASCII columnar accelerogram file.

    Parameters
    ----------
    filepath : str | Path
    time_col : int
        Column index for time [s]. Ignored if the file has only one
        numeric column (provide ``dt`` instead).
    accel_col : int
        Column index for acceleration.
    unit : str
        Unit of the acceleration column: ``g`` (default), ``m/s2``,
        ``cm/s2``, ``gal``, ``mg``.
    dt : float, optional
        Time step [s]. Required for single-column files.
    metadata : RecordMetadata, optional
    delimiter : str, optional
        Force a delimiter. By default, auto-detected.

    Returns
    -------
    SeismicRecord
        Acceleration is always returned in **g**.
    """
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"CSV file not found: {filepath}")

    text  = filepath.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()

    sample = "\n".join(lines[:20])
    delim  = delimiter if delimiter is not None else _sniff_delimiter(sample)
    skip   = _detect_header_rows(lines, delim)

    # numpy needs a non-None delimiter to fall back to whitespace
    data = np.loadtxt(filepath, delimiter=delim if delim else None,
                      skiprows=skip)
    if data.ndim == 1:
        # Single column: dt is mandatory
        if dt is None:
            raise ValueError(
                "Single-column accelerogram requires explicit `dt`."
            )
        a = data.astype(float)
        t = np.arange(a.size) * dt
    else:
        t = data[:, time_col].astype(float)
        a = data[:, accel_col].astype(float)

    a = a * _normalize_unit(unit)  # convert to g

    meta = metadata or RecordMetadata(
        name=filepath.stem,
        PGA_g=float(np.max(np.abs(a))),
        database="CSV",
    )
    return SeismicRecord(time=t, accel=a, metadata=meta)
