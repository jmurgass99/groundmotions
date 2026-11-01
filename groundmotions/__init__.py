"""
GroundMotions — Seismic Ground Motion Selection and Scaling
==============================================================
Reads, processes, selects and scales accelerograms; response spectra,
code spectra (EN 1998-1 and simplified ASCE 7 / NSR-10 shapes) and
EC8 §3.2.3.1.2 checks of a scaled set.

Usage
-----
>>> from groundmotions import SeismicRecord, SpectralScaler, EC8Validator
>>> record = SeismicRecord.from_at2("ElCentro.AT2")          # accel in g
>>> scaler = SpectralScaler(target_T, target_Sa, T_low=0.2, T_high=2.0)
>>> SF = scaler.scale_factor_uniform(record)["SF_clipped"]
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
__version__ = "1.3.0"

from . import sap_bridge

from .idagen import generate_ida_script
from .idagen_schemas import IDAGenIn, IDAGenOut
