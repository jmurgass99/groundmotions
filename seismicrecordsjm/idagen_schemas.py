"""Esquemas Pydantic v2 - IDAGenJm (Modulo 3, Track A).

Genera (SOLO TEXTO) un script de OpenSeesPy que realiza un Incremental Dynamic
Analysis (IDA): para cada registro sismico y cada factor de escala de intensidad,
construye/recicla el modelo y lanza un analisis transitorio. NO ejecuta OpenSees.
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SDOFModel(BaseModel):
    """Parametros de un oscilador de 1 GDL (SDOF) para el IDA por defecto."""

    model_config = ConfigDict(extra="forbid")

    mass: float = Field(..., gt=0.0, description="Masa [t o kg coherente]")
    k: float = Field(..., gt=0.0, description="Rigidez lateral [kN/m coherente]")
    zeta: float = Field(0.05, ge=0.0, lt=1.0, description="Fraccion de amortiguamiento critico")


class IDAGenIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Opcion A: snippet de model-builder propio (texto, se inserta tal cual).
    model_snippet: str | None = Field(
        None,
        description="Codigo Python OpenSeesPy del model-builder (se inserta literal). "
        "Si se da, tiene prioridad sobre 'sdof'.",
    )
    # Opcion B: SDOF parametrico (se genera el builder automaticamente).
    sdof: SDOFModel | None = Field(None, description="Parametros SDOF si no se da snippet.")

    records: list[str] = Field(..., min_length=1, description="Nombres de los registros (ficheros de aceleracion).")
    scale_factors: list[float] = Field(..., min_length=1, description="Factores de escala de intensidad.")

    dt: float = Field(0.01, gt=0.0, description="Paso de integracion del analisis transitorio [s].")
    npts: int = Field(2000, ge=1, description="Numero de pasos por analisis transitorio.")
    gm_dt: float = Field(0.01, gt=0.0, description="dt del registro sismico [s].")
    g: float = Field(9.81, gt=0.0, description="Aceleracion de la gravedad (factor de unidades del timeSeries).")

    @model_validator(mode="after")
    def _check(self) -> "IDAGenIn":
        if self.model_snippet is None and self.sdof is None:
            raise ValueError("Debe darse 'model_snippet' o 'sdof'.")
        if len(set(self.records)) != len(self.records):
            raise ValueError("Nombres de registros duplicados.")
        for sf in self.scale_factors:
            if sf <= 0.0:
                raise ValueError(f"Factor de escala no positivo: {sf}.")
        return self


class IDAGenOut(BaseModel):
    script: str                  # script OpenSeesPy completo (texto)
    n_records: int
    n_scales: int
    n_analyses: int              # = n_records * n_scales
    n_ops_calls: int             # numero de llamadas ops.* en el script


__all__ = ["SDOFModel", "IDAGenIn", "IDAGenOut"]
