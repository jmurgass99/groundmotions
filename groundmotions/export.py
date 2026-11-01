"""
export.py — Export selected/scaled records and selection reports.

Supported targets:
  * CSV  — ``time_s,accel_g`` columns (Newmark-ready).
  * AT2  — PEER-compatible (importable in SAP2000/ETABS).
  * JSON — full metadata + arrays (lossless serialization).
  * Report — Markdown summary of a selection with EC8/ASCE checks.
"""
from __future__ import annotations
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np

from .record import SeismicRecord
from .parsers.at2 import write_at2


# ---------------------------------------------------------------------
# Single-record exporters
# ---------------------------------------------------------------------
def to_csv(record: SeismicRecord, filepath: str | Path) -> Path:
    """Write ``time_s,accel_g`` CSV."""
    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)
    data = np.column_stack([record.time, record.accel])
    np.savetxt(filepath, data, delimiter=",",
               header="time_s,accel_g", comments="", fmt="%.7e")
    return filepath


def to_at2(record: SeismicRecord, filepath: str | Path) -> Path:
    """Write PEER-format .AT2 file (see :func:`parsers.at2.write_at2`)."""
    return write_at2(record, filepath)


def to_json(record: SeismicRecord, filepath: str | Path,
            include_arrays: bool = True) -> Path:
    """Serialize record + metadata to JSON."""
    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "metadata":     asdict(record.metadata),
        "scale_factor": record.scale_factor,
        "dt":           record.dt,
        "duration":     record.duration,
        "PGA_g":        record.PGA(),
    }
    if include_arrays:
        payload["time_s"]  = record.time.tolist()
        payload["accel_g"] = record.accel.tolist()
    filepath.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return filepath


# ---------------------------------------------------------------------
# Batch / report
# ---------------------------------------------------------------------
def export_batch(records: list[SeismicRecord],
                 SFs: list[float],
                 out_dir: str | Path,
                 formats: tuple[str, ...] = ("csv", "at2", "json")) -> dict:
    """
    Export a list of scaled records to *out_dir* in the chosen formats.

    Returns a dict mapping each record name to the list of written files.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    log: dict[str, list[str]] = {}
    for rec, SF in zip(records, SFs):
        scaled = rec.scale(SF)
        name = scaled.metadata.name or "record"
        files = []
        if "csv" in formats:
            files.append(str(to_csv(scaled, out_dir / f"{name}.csv")))
        if "at2" in formats:
            files.append(str(to_at2(scaled, out_dir / f"{name}.AT2")))
        if "json" in formats:
            files.append(str(to_json(scaled, out_dir / f"{name}.json",
                                     include_arrays=False)))
        log[name] = files
    return log


def _fmt(value: float | None, spec: str) -> str:
    """Formatea un metadato numérico; «—» si es desconocido (None)."""
    return "—" if value is None else format(value, spec)


def selection_report(records: list[SeismicRecord],
                     SFs: list[float],
                     filepath: str | Path,
                     validation: dict | None = None,
                     title: str = "Seismic Record Selection") -> Path:
    """
    Write a Markdown summary of a selection (one table row per record
    plus an optional validation block).
    """
    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"# {title}", ""]
    lines.append(f"Number of records: **{len(records)}**\n")
    lines.append(
        "| # | Name | Event | Mw | Rjb (km) | Vs30 (m/s) | PGA (g) | SF | "
        "Scaled PGA (g) |"
    )
    lines.append("|---|------|-------|----|----------|------------|---------|----|---------------|")
    for i, (rec, SF) in enumerate(zip(records, SFs), 1):
        m = rec.metadata
        # Mw, Rjb y vs30 valen None cuando no se conocen (un AT2 sin catálogo):
        # antes `{m.Mw:.2f}` lanzaba TypeError con cualquier registro leído.
        lines.append(
            f"| {i} | {m.name} | {m.event} | {_fmt(m.Mw, '.2f')} | "
            f"{_fmt(m.Rjb, '.1f')} | {_fmt(m.vs30, '.0f')} | "
            f"{rec.PGA():.3f} | {SF:.3f} | {rec.PGA() * SF:.3f} |"
        )
    if validation:
        lines.append("\n## Normative validation\n")
        for k, v in validation.items():
            lines.append(f"- **{k}**: {v}")
    filepath.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return filepath


__all__ = ["to_csv", "to_at2", "to_json", "export_batch", "selection_report"]
