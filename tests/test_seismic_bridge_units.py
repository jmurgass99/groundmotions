# -*- coding: utf-8 -*-
"""test_seismic_bridge_units.py — Pruebas de unidades físicas para el puente SeismicRecordsJm.

Verifica rigurosamente la conversión y escalado espectral:
    espectro Sa [g] -> scale_factor = 9.80665 m/s^2/g
    aceleración en SI: Sa_SI [m/s^2] = Sa_g * 9.80665

Cálculo a mano independiente (Derivación analítica):
  - Períodos T = (0.0, 0.2, 0.5, 1.0) s
  - Aceleraciones Sa = (0.25, 0.625, 0.625, 0.3125) g
  - Factor g estándar CODATA / CSI = 9.80665 m/s^2
  - Sa_SI a T=0.2s: 0.625 * 9.80665 = 6.12915625 m/s^2
  - Sa_SI a T=1.0s: 0.3125 * 9.80665 = 3.064578125 m/s^2
"""
from __future__ import annotations

import math
import pytest

from jmstructural_common.model import (
    LoadCase,
    MassSource,
    Model,
    Node,
    Restraint,
)
from seismicrecordsjm.sap_bridge import (
    SpectrumDefinition,
    apply_spectrum_to_model,
    spectrum_to_response_spectrum_case,
)


class TestSeismicBridgePhysicalUnits:
    def test_spectral_acceleration_g_to_response_spectrum_scale_factor_hand_calc(self) -> None:
        """Verifica la escala física de aceleración de la gravedad g = 9.80665 m/s2."""
        periods = (0.0, 0.2, 0.5, 1.0)
        accels_g = (0.25, 0.625, 0.625, 0.3125)
        ms = MassSource(from_patterns=(("DEAD", 1.0), ("LIVE", 0.25)))

        spec_def, load_case = spectrum_to_response_spectrum_case(
            function_name="SPECTRUM_NSR10",
            periods=periods,
            accelerations_g=accels_g,
            case_name="RS_X",
            modal_case_name="MODAL",
            mass_source=ms,
            damping_ratio=0.05,
            scale_factor=9.80665,
        )

        assert spec_def.name == "SPECTRUM_NSR10"
        assert spec_def.damping_ratio == 0.05
        assert spec_def.periods == periods
        assert spec_def.accelerations_g == accels_g

        assert load_case.name == "RS_X"
        assert load_case.kind == "ResponseSpectrum"
        assert load_case.mass_source == ms
        assert len(load_case.patterns) == 1
        assert load_case.patterns[0][0] == "SPECTRUM_NSR10"
        # Escala exacta g = 9.80665
        assert pytest.approx(load_case.patterns[0][1], rel=1e-9) == 9.80665

        # Verificación analítica de las aceleraciones físicas en SI:
        # Aceleración máxima espectral Sa,max = 0.625 g = 0.625 * 9.80665 = 6.12915625 m/s^2
        sa_max_si = max(spec_def.accelerations_g) * load_case.patterns[0][1]
        assert pytest.approx(sa_max_si, rel=1e-8) == 6.12915625

    def test_apply_spectrum_to_model_validates_mass_source_and_modal_case(self) -> None:
        """Verifica validación defensiva de MassSource y caso Modal previo."""
        n1 = Node("N1", 0.0, 0.0, 0.0)
        res = Restraint("N1", True, True, True, True, True, True)
        ms = MassSource(from_patterns=(("DEAD", 1.0),))
        modal_case = LoadCase("MODAL", "Modal", (), mass_source=ms)

        valid_model = Model(
            nodes=(n1,),
            restraints=(res,),
            mass_source=ms,
            cases=(modal_case,),
        )

        updated_model = apply_spectrum_to_model(
            model=valid_model,
            function_name="SPEC_EL_CENTRO",
            periods=[0.0, 0.5, 1.0],
            accelerations_g=[0.30, 0.75, 0.40],
            case_name="SPEC_X",
        )

        assert any(c.name == "SPEC_X" for c in updated_model.cases)
        rs_case = next(c for c in updated_model.cases if c.name == "SPEC_X")
        assert rs_case.kind == "ResponseSpectrum"
        assert rs_case.patterns[0][1] == 9.80665

    def test_missing_mass_source_or_modal_case_raises_defensive_error(self) -> None:
        """El modelo sin MassSource o sin caso Modal debe rechazar la adición de espectro."""
        n1 = Node("N1", 0.0, 0.0, 0.0)
        model_no_ms = Model(nodes=(n1,))
        with pytest.raises(ValueError, match="Mass Source"):
            apply_spectrum_to_model(
                model=model_no_ms,
                function_name="F1",
                periods=[0.1],
                accelerations_g=[0.5],
            )

        ms = MassSource(from_patterns=(("DEAD", 1.0),))
        model_no_modal = Model(nodes=(n1,), mass_source=ms, cases=())
        with pytest.raises(ValueError, match="caso modal"):
            apply_spectrum_to_model(
                model=model_no_modal,
                function_name="F1",
                periods=[0.1],
                accelerations_g=[0.5],
            )
