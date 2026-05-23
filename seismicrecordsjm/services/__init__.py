"""
seismicrecordsjm.services
=========================
Servicios funcionales (input dataclass -> funcion pura -> result dataclass)
para los flujos principales de la libreria:

* :mod:`records`  — parseo de acelerogramas (AT2/CSV/sintetico).
* :mod:`spectrum` — calculo de espectros de respuesta elasticos.
* :mod:`scaling`  — escalado espectral / pico a un objetivo.
* :mod:`selection` — seleccion de un set compatible con un objetivo.
"""
from .records import (
    RecordParseInput, RecordResult, parse_record, synthetic_record,
)
from .spectrum import (
    SpectrumInput, SpectrumResult, compute_spectrum,
    ResponseSpectrumInput, ResponseSpectrumResult, build_response_spectrum,
)
from .scaling import (
    ScalingInput, ScalingResult, compute_scale_factor,
)
from .selection import (
    SelectionInput, SelectionResult, select_records,
)

__all__ = [
    "RecordParseInput", "RecordResult", "parse_record", "synthetic_record",
    "SpectrumInput", "SpectrumResult", "compute_spectrum",
    "ResponseSpectrumInput", "ResponseSpectrumResult", "build_response_spectrum",
    "ScalingInput", "ScalingResult", "compute_scale_factor",
    "SelectionInput", "SelectionResult", "select_records",
]
