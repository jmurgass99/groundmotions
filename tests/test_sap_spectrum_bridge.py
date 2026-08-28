"""Tests for SeismicRecordsJm -> jmstructural-common / fastsap spectrum bridge."""
from __future__ import annotations
import pytest

from seismicrecordsjm.sap_bridge import (
    SpectrumDefinition,
    spectrum_to_response_spectrum_case,
    apply_spectrum_to_model,
)
from jmstructural_common.model import (
    Model,
    Node,
    Element,
    SectionRef,
    Material,
    LoadPattern,
    LoadCase,
    MassSource,
)


class TestSpectrumToResponseSpectrumBridge:
    def test_spectrum_to_response_spectrum_case_valid(self) -> None:
        """Pure data bridge produces valid SpectrumDefinition and LoadCase with explicit MassSource."""
        periods = (0.0, 0.15, 0.50, 2.00, 4.00)
        accels_g = (0.30, 0.90, 0.90, 0.225, 0.056)
        mass_source = MassSource(from_patterns=(("DEAD", 1.0), ("LIVE", 0.25)))

        spec_def, load_case = spectrum_to_response_spectrum_case(
            function_name="EC8_SOIL_B",
            periods=periods,
            accelerations_g=accels_g,
            case_name="RS_X",
            modal_case_name="MODAL",
            mass_source=mass_source,
            damping_ratio=0.05,
            direction="U1",
        )

        assert spec_def.name == "EC8_SOIL_B"
        assert spec_def.damping_ratio == 0.05
        assert len(spec_def.periods) == 5
        assert spec_def.accelerations_g[1] == 0.90
        assert load_case.name == "RS_X"
        assert load_case.kind == "ResponseSpectrum"
        assert load_case.mass_source == mass_source

    def test_spectrum_missing_mass_source_rejected(self) -> None:
        """Spectrum case creation without MassSource must raise ValueError."""
        with pytest.raises(ValueError, match="[Mm]ass [Ss]ource"):
            spectrum_to_response_spectrum_case(
                function_name="SPEC_FAIL",
                periods=(0.0, 1.0),
                accelerations_g=(0.3, 0.3),
                case_name="RS_FAIL",
                mass_source=None,  # type: ignore[arg-type]
            )

    def test_apply_spectrum_to_model_requires_prior_modal_case(self) -> None:
        """Applying spectrum to a Model without a Modal case must fail clearly."""
        mass_source = MassSource(from_patterns=(("DEAD", 1.0),))
        model_no_modal = Model(
            nodes=(Node("N1", 0, 0, 0), Node("N2", 0, 0, 3)),
            elements=(Element("C1", "N1", "N2", SectionRef("COL", "RECT"), "C30"),),
            materials=(Material("C30", E_MPa=30000.0, nu=0.2, fy_MPa=30.0, rho_kg_m3=2500.0),),
            sections=(SectionRef("COL", "RECT"),),
            patterns=(LoadPattern("DEAD", "Dead", 1.0),),
            mass_source=mass_source,
            cases=(LoadCase("STATIC", "LinearStatic", (("DEAD", 1.0),)),),  # No Modal case
        )

        with pytest.raises(ValueError, match="modal"):
            apply_spectrum_to_model(
                model=model_no_modal,
                function_name="EC8_B",
                periods=(0.0, 1.0),
                accelerations_g=(0.3, 0.3),
                case_name="RS_X",
                modal_case_name="MODAL",
            )

    def test_apply_spectrum_to_model_success(self) -> None:
        """Applying spectrum to a Model with Modal case adds the spectrum LoadCase."""
        mass_source = MassSource(from_patterns=(("DEAD", 1.0),))
        model_with_modal = Model(
            nodes=(Node("N1", 0, 0, 0), Node("N2", 0, 0, 3)),
            elements=(Element("C1", "N1", "N2", SectionRef("COL", "RECT"), "C30"),),
            materials=(Material("C30", E_MPa=30000.0, nu=0.2, fy_MPa=30.0, rho_kg_m3=2500.0),),
            sections=(SectionRef("COL", "RECT"),),
            patterns=(LoadPattern("DEAD", "Dead", 1.0),),
            mass_source=mass_source,
            cases=(
                LoadCase("STATIC", "LinearStatic", (("DEAD", 1.0),)),
                LoadCase("MODAL", "Modal", (), mass_source=mass_source),
            ),
        )

        updated_model = apply_spectrum_to_model(
            model=model_with_modal,
            function_name="EC8_B",
            periods=(0.0, 1.0),
            accelerations_g=(0.3, 0.3),
            case_name="RS_X",
            modal_case_name="MODAL",
        )

        assert any(c.name == "RS_X" and c.kind == "ResponseSpectrum" for c in updated_model.cases)
