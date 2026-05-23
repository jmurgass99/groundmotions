"""
services/records.py — Servicio funcional de parseo y generacion de registros.

Encapsula la carga de acelerogramas (AT2, CSV) y la generacion de un
registro sintetico, devolviendo dataclasses inmutables (`RecordResult`).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from ..exceptions import ParseError

_LOG = logging.getLogger("seismicrecordsjm")

RecordFormat = Literal["at2", "csv", "synthetic"]


@dataclass(frozen=True)
class RecordParseInput:
    """Entrada para :func:`parse_record`."""

    filepath: str | Path | None = None
    fmt: RecordFormat = "at2"
    # Opciones para CSV
    time_col: int = 0
    accel_col: int = 1
    skip_rows: int = 1
    delimiter: str = ","
    # Opciones para sintetico
    duration: float = 20.0
    dt: float = 0.01
    PGA_g: float = 0.15
    seed: int = 42


@dataclass(frozen=True)
class RecordResult:
    """Resultado del parseo de un registro."""

    name: str
    npts: int
    dt: float
    duration: float
    PGA_g: float
    PGV_ms: float
    D595_s: float
    fmt: RecordFormat
    record: Any = field(repr=False)  # SeismicRecord


def _to_result(record, fmt: RecordFormat) -> RecordResult:
    return RecordResult(
        name=record.metadata.name,
        npts=int(len(record.accel)),
        dt=float(record.dt),
        duration=float(record.duration),
        PGA_g=float(record.PGA()),
        PGV_ms=float(record.PGV()),
        D595_s=float(record.D595()),
        fmt=fmt,
        record=record,
    )


def parse_record(inp: RecordParseInput) -> RecordResult:
    """Parsea un acelerograma segun ``inp.fmt``.

    Lanza :class:`ParseError` si el formato no es soportado o el
    contenido del archivo es invalido.
    """
    from ..record import SeismicRecord

    fmt = inp.fmt.lower()  # type: ignore[assignment]
    _LOG.debug("parse_record fmt=%s path=%s", fmt, inp.filepath)

    if fmt == "synthetic":
        rec = SeismicRecord.synthetic(
            duration=inp.duration, dt=inp.dt,
            PGA_g=inp.PGA_g, seed=inp.seed,
        )
        return _to_result(rec, "synthetic")

    if inp.filepath is None:
        raise ParseError(f"filepath requerido para fmt={fmt!r}")

    path = Path(inp.filepath)
    try:
        if fmt == "at2":
            from ..parsers import parse_at2
            rec = parse_at2(path)
        elif fmt == "csv":
            rec = SeismicRecord.from_csv(
                path,
                time_col=inp.time_col,
                accel_col=inp.accel_col,
                skip_rows=inp.skip_rows,
                delimiter=inp.delimiter,
            )
        else:
            raise ParseError(f"Formato no soportado: {fmt!r}")
    except FileNotFoundError:
        raise
    except ValueError as exc:  # backward-compat: parsers existentes alzan ValueError
        if isinstance(exc, ParseError):
            raise
        raise ParseError(str(exc)) from exc

    return _to_result(rec, fmt)  # type: ignore[arg-type]


def synthetic_record(
    duration: float = 20.0,
    dt: float = 0.01,
    PGA_g: float = 0.15,
    seed: int = 42,
) -> RecordResult:
    """Atajo para generar un registro sintetico via la API funcional."""
    return parse_record(RecordParseInput(
        fmt="synthetic", duration=duration, dt=dt, PGA_g=PGA_g, seed=seed,
    ))
