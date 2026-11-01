"""groundmotions.sap_bridge
============================
Puente puro de datos entre GroundMotions y el modelo canónico (jmstructural-common / fastsap).

Produce definiciones de funciones espectrales y casos de carga de espectro de respuesta (ResponseSpectrum),
imponiendo la obligatoriedad de MassSource y la existencia previa del caso modal.
Cero acoplamiento con COM.
"""
from __future__ import annotations
import dataclasses
from dataclasses import dataclass
from typing import Sequence

from groundmotions._common.model import LoadCase, MassSource, Model


@dataclass(frozen=True)
class SpectrumDefinition:
    """Definición de función espectral (períodos vs aceleraciones normalizadas en g)."""
    name: str
    periods: tuple[float, ...]
    accelerations_g: tuple[float, ...]
    damping_ratio: float = 0.05

    def __post_init__(self) -> None:
        if len(self.periods) != len(self.accelerations_g):
            raise ValueError(f"Longitud de períodos ({len(self.periods)}) != aceleraciones ({len(self.accelerations_g)})")
        if not (0.0 <= self.damping_ratio <= 1.0):
            raise ValueError(f"damping_ratio debe estar en [0, 1], obtenido {self.damping_ratio}")


def spectrum_to_response_spectrum_case(
    function_name: str,
    periods: Sequence[float],
    accelerations_g: Sequence[float],
    case_name: str = "SPEC_X",
    modal_case_name: str = "MODAL",
    mass_source: MassSource | None = None,
    damping_ratio: float = 0.05,
    direction: str = "U1",
    scale_factor: float = 9.80665,
) -> tuple[SpectrumDefinition, LoadCase]:
    """Genera la función de espectro y el LoadCase de espectro de respuesta correspondiente.

    Args:
        function_name: Nombre de la función de espectro.
        periods: Vector de períodos T [s].
        accelerations_g: Vector de aceleraciones espectrales Sa [g].
        case_name: Nombre del caso de carga de espectro de respuesta.
        modal_case_name: Nombre del caso modal sobre el cual se proyecta el espectro.
        mass_source: MassSource explícita obligatoria.
        damping_ratio: Fracción de amortiguamiento crítico (por defecto 0.05 = 5%).
        direction: Dirección de aplicación sísmica ("U1", "U2", "U3"). Se
            acepta por compatibilidad pero el LoadCase canónico no la guarda.
        scale_factor: Factor de escala g (9.80665 m/s2): convierte Sa [g] a
            m/s², válido si el modelo está en metros.

    Returns:
        Tupla (SpectrumDefinition, LoadCase).
    """
    if mass_source is None:
        raise ValueError("Mass Source es obligatoria para construir un caso de espectro de respuesta.")

    spec_def = SpectrumDefinition(
        name=function_name,
        periods=tuple(float(t) for t in periods),
        accelerations_g=tuple(float(a) for a in accelerations_g),
        damping_ratio=damping_ratio,
    )

    load_case = LoadCase(
        name=case_name,
        kind="ResponseSpectrum",
        patterns=((function_name, scale_factor),),
        mass_source=mass_source,
    )

    return spec_def, load_case


def apply_spectrum_to_model(
    model: Model,
    function_name: str,
    periods: Sequence[float],
    accelerations_g: Sequence[float],
    case_name: str = "SPEC_X",
    modal_case_name: str = "MODAL",
    damping_ratio: float = 0.05,
    direction: str = "U1",
    scale_factor: float = 9.80665,
) -> Model:
    """Añade el caso de espectro de respuesta a un Model canónico.

    Valida que:
    1. El modelo contenga una MassSource.
    2. Exista algún caso de carga modal previo en `model.cases` (no se
       comprueba que se llame ``modal_case_name``).

    Límites: el Model canónico no tiene campo para funciones espectrales,
    así que la ``SpectrumDefinition`` (periodos y Sa) NO queda en el modelo
    devuelto; para conservarla usa :func:`spectrum_to_response_spectrum_case`.
    ``direction`` no se guarda en el LoadCase. Si ya existe un caso con
    ``case_name``, se conserva el existente.
    """
    if model.mass_source is None:
        raise ValueError("El modelo debe tener una Mass Source definida antes de aplicar un espectro.")

    has_modal_case = any(c.kind.lower() == "modal" for c in model.cases)
    if not has_modal_case:
        raise ValueError(f"El modelo debe contener un caso modal previo (buscado '{modal_case_name}') antes de agregar un espectro de respuesta.")

    spec_def, load_case = spectrum_to_response_spectrum_case(
        function_name=function_name,
        periods=periods,
        accelerations_g=accelerations_g,
        case_name=case_name,
        modal_case_name=modal_case_name,
        mass_source=model.mass_source,
        damping_ratio=damping_ratio,
        direction=direction,
        scale_factor=scale_factor,
    )

    existing_cases = list(model.cases)
    if not any(c.name == case_name for c in existing_cases):
        existing_cases.append(load_case)

    # `replace` conserva TODOS los campos del modelo. Antes se reconstruía
    # con los 11 campos legacy y se perdían en silencio project, stories,
    # frames, walls, slabs, panels, diaphragms, combinations, relationships...
    return dataclasses.replace(model, cases=tuple(existing_cases))


__all__ = [
    "SpectrumDefinition",
    "spectrum_to_response_spectrum_case",
    "apply_spectrum_to_model",
]
