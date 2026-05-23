"""Bridge SeismicRecordsJm -> DynamicsJm: ejecucion batch de IDA (Incremental Dynamic Analysis)."""
from __future__ import annotations

import warnings
from dataclasses import dataclass


@dataclass(frozen=True)
class IDAConfig:
    record_ids: tuple[str, ...]
    IM_levels_g: tuple[float, ...]
    T_struct_s: float = 1.0
    xi: float = 0.05


@dataclass(frozen=True)
class IDAPoint:
    record_id: str
    IM_g: float
    EDP_drift_pct: float


def run_ida_batch(cfg: IDAConfig, model_fn=None) -> list[IDAPoint]:
    """Corre IDA. Si model_fn no se entrega, usa estimacion ATC-58."""
    if model_fn is None:
        try:
            from dynamicsjm.ida import default_sdof_model
            model_fn = default_sdof_model
        except ImportError:
            warnings.warn("DynamicsJm no disponible - usando ATC-58 simplificado")
            model_fn = lambda im, T: im * 100.0 / 9.81 * T  # noqa: E731
    pts: list[IDAPoint] = []
    for rid in cfg.record_ids:
        for im in cfg.IM_levels_g:
            edp = model_fn(im, cfg.T_struct_s)
            pts.append(IDAPoint(rid, im, edp))
    return pts


def collapse_fragility(pts: list[IDAPoint], drift_limit: float = 3.0) -> dict:
    """Curva de fragilidad lognormal aproximada (% collapses by IM bin)."""
    from collections import defaultdict
    bins: dict[float, list[bool]] = defaultdict(list)
    for p in pts:
        bins[p.IM_g].append(p.EDP_drift_pct > drift_limit)
    return {im: sum(v) / len(v) for im, v in bins.items()}


__all__ = ["IDAConfig", "IDAPoint", "run_ida_batch", "collapse_fragility"]
