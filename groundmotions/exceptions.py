"""
exceptions.py — Jerarquia de excepciones de GroundMotions.

Todas heredan de :class:`RecordError` y de :class:`ValueError` para
preservar compatibilidad hacia atras con codigo que captura
``ValueError`` (las versiones previas usaban ``raise ValueError``).
"""
from __future__ import annotations


class RecordError(ValueError):
    """Error base del paquete ``groundmotions``."""


class ParseError(RecordError):
    """Fallo al interpretar un archivo de acelerograma (AT2/ESM/CSV)."""


class ScalingError(RecordError):
    """Fallo al calcular o aplicar un factor de escalado."""


class SelectionError(RecordError):
    """Fallo al seleccionar registros de un catalogo."""


class CodeError(RecordError):
    """Incumplimiento de un criterio normativo (EC8, ASCE 7-22, NSR-10)."""


class DependencyError(RecordError):
    """Dependencia opcional (p. ej. seismodyn, fastapi) no disponible."""


__all__ = [
    "RecordError",
    "ParseError",
    "ScalingError",
    "SelectionError",
    "CodeError",
    "DependencyError",
]
