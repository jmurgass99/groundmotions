"""
services/selection.py — Servicio funcional de seleccion de registros.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Sequence

from ..exceptions import SelectionError

_LOG = logging.getLogger("groundmotions")


@dataclass(frozen=True)
class SelectionInput:
    """Entrada para :func:`select_records`."""

    candidates: Sequence[Any]  # list[SeismicRecord]
    target_T: Sequence[float]
    target_Sa: Sequence[float]
    T_low: float = 0.2
    T_high: float = 2.0
    n_select: int = 7
    auto_scale: bool = True
    # Filtros opcionales sobre metadata
    Mw_min: float = 0.0
    Mw_max: float = 10.0
    Rjb_min: float = 0.0
    Rjb_max: float = 500.0
    vs30_min: float = 0.0
    vs30_max: float = 3000.0
    faulting: list[str] | None = None


@dataclass(frozen=True)
class SelectionResult:
    """Resultado de la seleccion."""

    n_candidates: int
    n_after_filter: int
    n_selected: int
    selected: list[dict]
    SFs: list[float]
    records: list[Any] = field(repr=False)
    duplicates_skipped: list[dict] = field(default_factory=list)


def select_records(inp: SelectionInput) -> SelectionResult:
    """Selecciona los N registros con mejor coincidencia espectral."""
    from ..selection import RecordSelector
    from ..filter import RecordFilter
    import numpy as np

    if inp.n_select <= 0:
        raise SelectionError("n_select debe ser > 0")
    if len(inp.candidates) == 0:
        raise SelectionError("La lista de candidatos esta vacia")

    target_T = np.asarray(inp.target_T, dtype=float)
    target_Sa = np.asarray(inp.target_Sa, dtype=float)
    if target_T.size < 2 or target_Sa.size != target_T.size:
        raise SelectionError("target_T y target_Sa invalidos")

    selector = RecordSelector(
        target_T=target_T,
        target_Sa=target_Sa,
        T_low=inp.T_low,
        T_high=inp.T_high,
        n_select=inp.n_select,
    )
    filt = RecordFilter(
        Mw_min=inp.Mw_min, Mw_max=inp.Mw_max,
        Rjb_min=inp.Rjb_min, Rjb_max=inp.Rjb_max,
        vs30_min=inp.vs30_min, vs30_max=inp.vs30_max,
        faulting=inp.faulting,
    )
    _LOG.debug("select_records n_candidates=%d n_select=%d",
               len(inp.candidates), inp.n_select)

    raw = selector.select(list(inp.candidates), filt=filt,
                          auto_scale=inp.auto_scale)
    return SelectionResult(
        n_candidates=raw["n_candidates_before_filter"],
        n_after_filter=raw["n_after_filter"],
        n_selected=raw["n_selected"],
        selected=raw["selected"],
        SFs=[float(s) for s in raw["SFs"]],
        records=raw["records"],
        duplicates_skipped=raw["duplicates_skipped"],
    )
