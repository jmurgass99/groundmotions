"""
filter.py — Seismological filtering of accelerogram catalogs.

Implements:

  * :class:`RecordFilter` — declarative filter on metadata
    (Mw, Rjb, Vs30, mechanism, D5-95).
  * :func:`significant_duration_D595` — Trifunac-Brady (1975)
    significant duration based on Arias intensity.
  * :func:`arias_intensity` — Arias (1970) intensity, in m/s.
  * :func:`apply_filter` — convenience to filter a list of records.

References
----------
* Arias, A. (1970). "A Measure of Earthquake Intensity".
* Trifunac, M.D. & Brady, A.G. (1975). "A study on the duration of
  strong earthquake ground motion". BSSA 65(3).
"""
from __future__ import annotations
from dataclasses import dataclass, field
import numpy as np

from .record import SeismicRecord, RecordMetadata

_G = 9.80665  # m/s²


# ---------------------------------------------------------------------
# Intensity / duration metrics
# ---------------------------------------------------------------------
def arias_intensity(record: SeismicRecord, g: float = _G) -> np.ndarray:
    """
    Cumulative Arias intensity Ia(t) [m/s].

        Ia(t) = (π / 2g) · ∫₀ᵗ a(τ)² dτ   with a in m/s²

    Returns the cumulative array; the total is ``Ia[-1]``.
    """
    a_ms2 = np.asarray(record.accel, dtype=float) * g  # g → m/s²
    return (np.pi / (2.0 * g)) * np.cumsum(a_ms2 ** 2) * record.dt


def significant_duration_D595(record: SeismicRecord, g: float = _G) -> float:
    """
    Trifunac-Brady significant duration D₅–₉₅ [s].

    Time interval between 5 % and 95 % of the total Arias intensity.
    """
    ia = arias_intensity(record, g=g)
    total = ia[-1]
    if total <= 0:
        return 0.0
    t5  = record.time[np.searchsorted(ia, 0.05 * total)]
    t95 = record.time[np.searchsorted(ia, 0.95 * total)]
    return float(t95 - t5)


# ---------------------------------------------------------------------
# Declarative filter
# ---------------------------------------------------------------------
def _is_known(name: str, value: float | None) -> bool:
    """¿Se conoce el metadato? None = desconocido.

    Mw <= 0 y vs30 <= 0 son físicamente imposibles y se tratan como
    desconocidos. Para Rjb y Rrup, en cambio, 0 es un dato: la estación está
    sobre la proyección de la rotura (Rjb) o sobre la rotura (Rrup), el caso
    de campo cercano más severo. Antes un Rjb = 0 se tomaba por desconocido
    y el registro pasaba cualquier filtro de distancia mínima.
    """
    if value is None:
        return False
    if name in ("Rjb", "Rrup"):
        return value >= 0
    return value > 0


@dataclass
class RecordFilter:
    """
    Seismological criteria for record selection.

    Attributes
    ----------
    Mw_min, Mw_max : float           moment magnitude range
    Rjb_min, Rjb_max : float         Joyner-Boore distance [km]
    Rrup_min, Rrup_max : float       rupture distance [km]
    vs30_min, vs30_max : float       site shear-wave velocity [m/s]
    PGA_min_g, PGA_max_g : float     PGA bounds [g]  (0 = no bound)
    D595_min_s, D595_max_s : float   significant-duration bounds [s]
    faulting : list[str] | None      allowed mechanisms; None = any
    """
    Mw_min: float = 0.0
    Mw_max: float = 10.0
    Rjb_min: float = 0.0
    Rjb_max: float = 500.0
    Rrup_min: float = 0.0
    Rrup_max: float = 500.0
    vs30_min: float = 0.0
    vs30_max: float = 3000.0
    PGA_min_g: float = 0.0
    PGA_max_g: float = 0.0
    D595_min_s: float = 0.0
    D595_max_s: float = 0.0
    faulting: list[str] | None = None

    # ----------------------------------------------------------------
    def unknown_criteria(self, meta: RecordMetadata) -> tuple[str, ...]:
        """Criterios que NO se pudieron comprobar por falta de dato.

        No filtrar por lo desconocido es lo correcto, pero callarlo no: quien
        selecciona registros para un ajuste espectral tiene que saber cuántos
        entraron sin haberse podido comprobar contra su criterio.
        """
        faltan = []
        for nombre, valor in (("Mw", meta.Mw), ("Rjb", meta.Rjb),
                              ("Rrup", meta.Rrup), ("vs30", meta.vs30)):
            if not _is_known(nombre, valor):
                faltan.append(nombre)
        return tuple(faltan)

    def matches(self, meta: RecordMetadata) -> bool:
        """Metadata-only filter (no time-history evaluation).

        Un dato DESCONOCIDO no filtra, y los cuatro metadatos sismológicos se
        tratan igual. Antes no: `Rrup` y `vs30` llevaban guarda `> 0` ("no lo
        sé, no filtro") pero `Mw` y `Rjb` no, así que un registro sin entrada de
        catálogo --con los cuatro fabricados a 0.0-- **desaparecía de la
        selección** al no pasar `Mw_min <= 0`, sin que nadie lo dijera. Mismo
        fichero, criterios opuestos para la misma situación.

        Lo desconocido no se filtra, pero se CUENTA: ver `unknown_criteria`.
        """
        if _is_known("Mw", meta.Mw) and not (
                self.Mw_min <= meta.Mw <= self.Mw_max):
            return False
        if _is_known("Rjb", meta.Rjb) and not (
                self.Rjb_min <= meta.Rjb <= self.Rjb_max):
            return False
        if _is_known("Rrup", meta.Rrup) and not (
                self.Rrup_min <= meta.Rrup <= self.Rrup_max):
            return False
        if _is_known("vs30", meta.vs30) and not (
                self.vs30_min <= meta.vs30 <= self.vs30_max):
            return False
        if self.PGA_max_g > 0 and not (
            self.PGA_min_g <= meta.PGA_g <= self.PGA_max_g):
            return False
        if self.D595_max_s > 0 and meta.duration_D595 > 0 and not (
            self.D595_min_s <= meta.duration_D595 <= self.D595_max_s):
            return False
        if self.faulting and meta.faulting not in self.faulting:
            return False
        return True

    # ----------------------------------------------------------------
    def matches_record(self, rec: SeismicRecord) -> bool:
        """Full filter that also evaluates D5-95 from the time history."""
        if not self.matches(rec.metadata):
            return False
        if self.D595_max_s > 0:
            d595 = significant_duration_D595(rec)
            if not (self.D595_min_s <= d595 <= self.D595_max_s):
                return False
        return True


def apply_filter(records: list[SeismicRecord],
                 filt: RecordFilter,
                 evaluate_duration: bool = False) -> list[SeismicRecord]:
    """Return the subset of *records* that satisfies *filt*."""
    if evaluate_duration:
        return [r for r in records if filt.matches_record(r)]
    return [r for r in records if filt.matches(r.metadata)]


__all__ = [
    "RecordFilter", "apply_filter",
    "arias_intensity", "significant_duration_D595",
]
