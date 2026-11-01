"""
api/app.py — Endpoint REST (FastAPI) para GroundMotions.

Endpoints expuestos:

* ``GET  /api/records/info``      — version y metadatos del paquete.
* ``POST /api/records/spectrum``  — calcula el espectro de un registro
  (acepta un registro sintetico o serie de aceleraciones).
* ``POST /api/records/scale``     — factor de escalado a un espectro objetivo.
* ``POST /api/records/select``    — seleccion de N registros candidatos.

Las dependencias FastAPI/Pydantic son *lazy* y opcionales (extra ``api``).
"""
from __future__ import annotations

from typing import Any, Literal

try:  # pragma: no cover - import guard
    from fastapi import APIRouter, FastAPI, HTTPException
    from pydantic import BaseModel, Field
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "FastAPI no esta instalado. Instala con: pip install groundmotions[api]"
    ) from exc

from ..exceptions import RecordError, ParseError, ScalingError, SelectionError
from ..services import (
    RecordParseInput, parse_record, synthetic_record,
    SpectrumInput, compute_spectrum,
    ScalingInput, compute_scale_factor,
    SelectionInput, select_records,
)


# ---------------------------------------------------------------------------
# Esquemas Pydantic
# ---------------------------------------------------------------------------
class RecordSource(BaseModel):
    """Origen del registro: sintetico o vector explicito."""

    kind: Literal["synthetic", "series"] = "synthetic"
    duration: float = 20.0
    dt: float = 0.01
    PGA_g: float = 0.15
    seed: int = 42
    accel_g: list[float] | None = None  # solo si kind="series"


class SpectrumRequest(BaseModel):
    record: RecordSource
    T_min: float = Field(0.05, gt=0)
    T_max: float = Field(4.0, gt=0)
    n_T: int = Field(100, ge=2, le=2000)
    xi: float = Field(0.05, gt=0, lt=1)


class ScaleRequest(BaseModel):
    record: RecordSource
    target_T: list[float]
    target_Sa: list[float]
    T_low: float = 0.2
    T_high: float = 2.0
    SF_min: float = 0.25
    SF_max: float = 4.0
    method: Literal["uniform", "peak"] = "uniform"


class CandidateMeta(BaseModel):
    """Candidato SINTETICO (ruido blanco modulado) con los metadatos dados.

    Mw, Rjb y vs30 son opcionales: si no se envian quedan desconocidos
    (None) y el filtro no los usa. Antes valian 6.5 / 20 km / 360 m/s por
    defecto, de modo que un candidato sin datos pasaba los filtros como si
    los cumpliera.
    """
    Mw: float | None = None
    Rjb: float | None = None
    vs30: float | None = None
    seed: int = 42
    PGA_g: float = 0.20


class SelectRequest(BaseModel):
    candidates: list[CandidateMeta]
    target_T: list[float]
    target_Sa: list[float]
    T_low: float = 0.2
    T_high: float = 2.0
    n_select: int = 3
    Mw_min: float = 0.0
    Mw_max: float = 10.0


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _build_record(src: RecordSource):
    from ..record import SeismicRecord, RecordMetadata
    import numpy as np

    if src.kind == "synthetic":
        return SeismicRecord.synthetic(
            duration=src.duration, dt=src.dt,
            PGA_g=src.PGA_g, seed=src.seed,
        )
    if not src.accel_g:
        raise HTTPException(status_code=400,
                            detail="accel_g requerido si kind='series'")
    a = np.asarray(src.accel_g, dtype=float)
    t = np.arange(a.size) * src.dt
    return SeismicRecord(time=t, accel=a,
                         metadata=RecordMetadata(name="api-series"))


# ---------------------------------------------------------------------------
# Router (mountable en gateway)
# ---------------------------------------------------------------------------
def create_router() -> APIRouter:
    """Devuelve el APIRouter con los endpoints. Mountable en gateway."""
    router = APIRouter()

    @router.get("/api/records/info")
    def info() -> dict[str, Any]:
        from .. import __version__
        return {
            "package": "groundmotions",
            "version": __version__,
            "endpoints": [
                "/api/records/info",
                "/api/records/spectrum",
                "/api/records/scale",
                "/api/records/select",
            ],
        }

    @router.post("/api/records/spectrum")
    def spectrum(req: SpectrumRequest) -> dict[str, Any]:
        try:
            rec = _build_record(req.record)
            res = compute_spectrum(SpectrumInput(
                record=rec,
                T_min=req.T_min, T_max=req.T_max,
                n_T=req.n_T, xi=req.xi,
            ))
        except RecordError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {
            "T": res.T, "Sa_g": res.Sa_g, "Sd_m": res.Sd_m,
            "xi": res.xi, "PGA_g": res.PGA_g,
            "Sa_max_g": res.Sa_max_g, "T_at_Sa_max": res.T_at_Sa_max,
        }

    @router.post("/api/records/scale")
    def scale(req: ScaleRequest) -> dict[str, Any]:
        try:
            rec = _build_record(req.record)
            res = compute_scale_factor(ScalingInput(
                record=rec,
                target_T=req.target_T, target_Sa=req.target_Sa,
                T_low=req.T_low, T_high=req.T_high,
                SF_min=req.SF_min, SF_max=req.SF_max,
                method=req.method,
            ))
        except ScalingError as exc:
            raise HTTPException(status_code=400, detail=f"ScalingError: {exc}") from exc
        except RecordError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {
            "method": res.method,
            "SF": res.SF, "SF_clipped": res.SF_clipped,
            "within_limits": res.within_limits,
            "extras": res.extras,
        }

    @router.post("/api/records/select")
    def select(req: SelectRequest) -> dict[str, Any]:
        from ..record import SeismicRecord, RecordMetadata
        try:
            recs = []
            for c in req.candidates:
                r = SeismicRecord.synthetic(PGA_g=c.PGA_g, seed=c.seed)
                r.metadata.Mw = c.Mw
                r.metadata.Rjb = c.Rjb
                r.metadata.vs30 = c.vs30
                recs.append(r)
            res = select_records(SelectionInput(
                candidates=recs,
                target_T=req.target_T, target_Sa=req.target_Sa,
                T_low=req.T_low, T_high=req.T_high,
                n_select=req.n_select,
                Mw_min=req.Mw_min, Mw_max=req.Mw_max,
            ))
        except SelectionError as exc:
            raise HTTPException(status_code=400, detail=f"SelectionError: {exc}") from exc
        except RecordError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {
            "n_candidates": res.n_candidates,
            "n_after_filter": res.n_after_filter,
            "n_selected": res.n_selected,
            "selected": res.selected,
            "SFs": res.SFs,
        }

    return router


# ---------------------------------------------------------------------------
# Aplicacion
# ---------------------------------------------------------------------------
def create_app(include_spectral_match: bool = False) -> FastAPI:
    """Construye la app FastAPI standalone.

    Si ``include_spectral_match=True``, monta también ``POST /api/records/spectral-match``
    vía ``register_spectral_match_endpoint(app)``.
    """
    from .. import __version__

    app = FastAPI(
        title="GroundMotions API",
        description="Seleccion y escalado de registros sismicos",
        version=__version__,
    )
    app.include_router(create_router())
    if include_spectral_match:
        from .endpoints_match import register_spectral_match_endpoint
        register_spectral_match_endpoint(app)
    return app


app = create_app()
