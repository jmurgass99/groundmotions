"""
SeismicRecordsJm — Seismic Ground Motion Selection and Scaling
==============================================================
Selects and scales accelerograms per EC8, ASCE 7-22, NSR-10.

Usage
-----
>>> from seismicrecordsjm import SeismicRecord, SpectralScaler, EC8Validator
>>> record = SeismicRecord.from_at2("ElCentro.AT2")
>>> scaler = SpectralScaler(target_spectrum, T_range=(0.2, 2.0))
>>> SF = scaler.scale_factor(record)
"""
from .record import SeismicRecord, RecordMetadata
from .spectra import ResponseSpectrum
from .scaling import SpectralScaler
from .selection import RecordSelector
from .validation import EC8Validator, ASCE7Validator
from .filter import (
    RecordFilter, apply_filter,
    arias_intensity, significant_duration_D595,
)
from .database import (
    LocalDatabase, PEERDatabase, ESMDatabase, CESMDDatabase,
    CACHE_ROOT, ensure_cache,
)
from .parsers import parse_at2, parse_csv, parse_esm, write_at2
from . import export, visualization
from .services.spectrum import (
    ResponseSpectrumInput, ResponseSpectrumResult, build_response_spectrum,
)
from .exceptions import (
    RecordError, ParseError, ScalingError, SelectionError,
    CodeError, DependencyError,
)

__all__ = [
    "SeismicRecord", "RecordMetadata",
    "ResponseSpectrum",
    "SpectralScaler",
    "RecordSelector",
    "EC8Validator", "ASCE7Validator",
    "RecordFilter", "apply_filter",
    "arias_intensity", "significant_duration_D595",
    "LocalDatabase", "PEERDatabase", "ESMDatabase", "CESMDDatabase",
    "CACHE_ROOT", "ensure_cache",
    "parse_at2", "parse_csv", "parse_esm", "write_at2",
    "export", "visualization",
    "ResponseSpectrumInput", "ResponseSpectrumResult", "build_response_spectrum",
    # exceptions
    "RecordError", "ParseError", "ScalingError", "SelectionError",
    "CodeError", "DependencyError",
]
__version__ = "1.2.0"

from . import sap_bridge

from .idagen import generate_ida_script
from .idagen_schemas import IDAGenIn, IDAGenOut
