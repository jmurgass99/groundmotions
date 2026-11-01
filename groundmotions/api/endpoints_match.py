"""Endpoint opcional ``POST /api/records/spectral-match``.

NO está montado en ``create_app()``: hay que llamar a
``register_spectral_match_endpoint(app)`` explícitamente. Usa
``spectral_matching.match_to_target``, que es un escalado uniforme (un único
factor), no un ajuste de la forma del espectro.

Sin ``from __future__ import annotations``: con anotaciones diferidas FastAPI
no podía resolver ``MatchPayload`` (clase local de la función), tomaba
``payload`` por un parámetro de consulta y respondía siempre 422.
"""
import numpy as np


def register_spectral_match_endpoint(app):
    from fastapi import HTTPException
    from pydantic import BaseModel, Field

    from ..spectral_matching import SpectralMatchInput, match_to_target

    class MatchPayload(BaseModel):
        accelerogram: list[float] = Field(..., min_length=10)
        dt_s: float = Field(..., gt=0)
        periods: list[float] = Field(..., min_length=2)
        target_Sa: list[float] = Field(..., min_length=2)
        damping: float = 0.05
        max_iterations: int = 5
        tolerance_rel: float = 0.10

    @app.post("/api/records/spectral-match")
    def spectral_match(payload: MatchPayload):
        if len(payload.periods) != len(payload.target_Sa):
            raise HTTPException(422, "periods y target_Sa misma longitud")
        r = match_to_target(SpectralMatchInput(
            accelerogram=np.array(payload.accelerogram),
            dt_s=payload.dt_s,
            periods=np.array(payload.periods),
            target_Sa=np.array(payload.target_Sa),
            damping=payload.damping,
            max_iterations=payload.max_iterations,
            tolerance_rel=payload.tolerance_rel,
        ))
        return {
            "scale_factor": r.scale_factor,
            "max_error": r.max_error,
            "iterations": r.iterations,
            "converged": r.converged,
            "achieved_Sa": r.achieved_Sa.tolist(),
            "scaled_accelerogram_head": r.scaled_accelerogram[:10].tolist(),
        }
