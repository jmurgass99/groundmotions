"""
integration/seismodyn_bridge.py — Puente con DynamicsJm para IDA.

Convierte un conjunto de :class:`SeismicRecord` (registros escalados) en
un diccionario de entradas e intenta delegar en
``seismodyn.services.analysis.run_ida``. En caso contrario se ofrece un
*fallback analitico* que calcula la medida de intensidad Sa(T1) de cada
registro escalado — no un IDA.

Limite conocido: la firma actual de seismodyn es
``run_ida(ShearBuildingInput, record_accel, dt, ...)`` y este puente le pasa
un unico diccionario sin acelerogramas, asi que con seismodyn instalado la
llamada falla, se registra un aviso y se usa igualmente el fallback
(``used_dynamicsjm=False``).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Sequence

from ..exceptions import DependencyError

_LOG = logging.getLogger("groundmotions")


@dataclass(frozen=True)
class IDABridgeInput:
    """Entrada para :func:`build_ida_inputs`."""

    records: Sequence[Any]  # list[SeismicRecord]
    SFs: Sequence[float]
    T1: float
    xi: float = 0.05
    im_type: str = "Sa_T1"  # intensity measure: Sa(T1) por defecto


@dataclass(frozen=True)
class IDABridgeResult:
    """Resultado del puente (con o sin ejecucion real)."""

    n_records: int
    T1: float
    intensities: list[float]  # IM por registro
    used_dynamicsjm: bool
    extras: dict = field(default_factory=dict)


def _has_dynamicsjm() -> bool:
    try:  # pragma: no cover - depende del entorno
        import importlib
        importlib.import_module("seismodyn.services.analysis")
        return True
    except Exception:
        return False


def build_ida_inputs(inp: IDABridgeInput) -> dict:
    """Construye el diccionario de inputs aceptado por DynamicsJm.

    No ejecuta nada; util para inspeccion / serializacion.
    """
    if len(inp.records) != len(inp.SFs):
        raise DependencyError("records y SFs deben tener igual longitud")
    return {
        "T1": float(inp.T1),
        "xi": float(inp.xi),
        "im_type": inp.im_type,
        "records": [
            {
                "name": getattr(r.metadata, "name", f"rec{i}"),
                "SF": float(sf),
                "dt": float(r.dt),
                "npts": int(len(r.accel)),
            }
            for i, (r, sf) in enumerate(zip(inp.records, inp.SFs))
        ],
    }


def _intensity_Sa_T1(record, SF: float, T1: float, xi: float) -> float:
    """Sa(T1) del registro escalado (fallback analitico)."""
    import numpy as np
    from ..spectra import ResponseSpectrum
    rs = ResponseSpectrum(record.scale(SF), np.array([T1]), xi=xi)
    return float(rs.Sa[0])


def run_ida_via_dynamicsjm(inp: IDABridgeInput) -> IDABridgeResult:
    """Ejecuta IDA delegando en DynamicsJm si esta disponible.

    Si DynamicsJm no esta instalado, se calcula un fallback analitico
    basado en ``Sa(T1)`` (sin time-history NLTHA real).
    """
    if len(inp.records) != len(inp.SFs):
        raise DependencyError("records y SFs deben tener igual longitud")

    if _has_dynamicsjm():  # pragma: no cover - solo si el paquete existe
        try:
            from seismodyn.services.analysis import run_ida  # type: ignore
            payload = build_ida_inputs(inp)
            _LOG.info("Delegando IDA en seismodyn.services.analysis.run_ida")
            raw = run_ida(payload)
            return IDABridgeResult(
                n_records=len(inp.records),
                T1=float(inp.T1),
                intensities=list(raw.get("intensities", [])),
                used_dynamicsjm=True,
                extras=dict(raw),
            )
        except Exception as exc:
            _LOG.warning("run_ida fallo (%s); usando fallback analitico", exc)

    # Fallback analitico
    ims = [
        _intensity_Sa_T1(r, sf, inp.T1, inp.xi)
        for r, sf in zip(inp.records, inp.SFs)
    ]
    return IDABridgeResult(
        n_records=len(inp.records),
        T1=float(inp.T1),
        intensities=ims,
        used_dynamicsjm=False,
        extras={"note": "fallback Sa(T1) — DynamicsJm no disponible"},
    )


__all__ = [
    "IDABridgeInput", "IDABridgeResult",
    "build_ida_inputs", "run_ida_via_dynamicsjm",
]
