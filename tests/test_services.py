"""tests/test_services.py — Tests de la capa funcional services/."""
from __future__ import annotations

import numpy as np
import pytest

from seismicrecordsjm.services import (
    RecordParseInput, parse_record, synthetic_record,
    SpectrumInput, compute_spectrum,
    ScalingInput, compute_scale_factor,
    SelectionInput, select_records,
)
from seismicrecordsjm.exceptions import (
    ParseError, ScalingError, SelectionError,
)
from seismicrecordsjm.record import SeismicRecord


pytestmark = pytest.mark.unit


# ---------------------------------------------------------------------------
# records
# ---------------------------------------------------------------------------
class TestRecordsService:
    def test_synthetic_via_service(self):
        res = synthetic_record(duration=10.0, dt=0.01, PGA_g=0.25, seed=1)
        assert res.fmt == "synthetic"
        assert res.npts == int(10.0 / 0.01) + 1
        assert res.PGA_g == pytest.approx(0.25, rel=0.05)
        assert res.dt == pytest.approx(0.01)

    def test_at2_requires_path(self):
        with pytest.raises(ParseError):
            parse_record(RecordParseInput(fmt="at2", filepath=None))

    def test_unsupported_format(self):
        with pytest.raises(ParseError):
            parse_record(RecordParseInput(fmt="xml", filepath="x"))  # type: ignore[arg-type]

    def test_at2_missing_file(self):
        with pytest.raises(FileNotFoundError):
            parse_record(RecordParseInput(fmt="at2", filepath="no_existe.AT2"))

    def test_at2_roundtrip_via_service(self, tmp_path, synthetic_record):
        from seismicrecordsjm.parsers import write_at2
        path = tmp_path / "rec.AT2"
        write_at2(synthetic_record, path)
        res = parse_record(RecordParseInput(fmt="at2", filepath=path))
        assert res.npts == len(synthetic_record.accel)
        assert res.PGA_g == pytest.approx(synthetic_record.PGA(), rel=1e-3)


# ---------------------------------------------------------------------------
# spectrum
# ---------------------------------------------------------------------------
class TestSpectrumService:
    def test_basic_spectrum(self, synthetic_record):
        res = compute_spectrum(SpectrumInput(record=synthetic_record,
                                             T_min=0.05, T_max=2.0, n_T=20))
        assert len(res.T) == 20
        assert len(res.Sa_g) == 20
        assert all(s >= 0 for s in res.Sa_g)
        assert res.Sa_max_g >= res.PGA_g * 0.5  # plausible

    def test_explicit_T_array(self, synthetic_record):
        T = [0.1, 0.5, 1.0]
        res = compute_spectrum(SpectrumInput(record=synthetic_record, T_array=T))
        assert res.T == [0.1, 0.5, 1.0]

    def test_invalid_n_T(self, synthetic_record):
        with pytest.raises(Exception):
            compute_spectrum(SpectrumInput(record=synthetic_record, n_T=1))


# ---------------------------------------------------------------------------
# scaling
# ---------------------------------------------------------------------------
class TestScalingService:
    def test_uniform_scaling(self, synthetic_record, ec8_target_spectrum):
        T, Sa = ec8_target_spectrum
        res = compute_scale_factor(ScalingInput(
            record=synthetic_record, target_T=T, target_Sa=Sa,
        ))
        assert res.SF > 0
        assert res.method == "uniform"
        assert 0.25 <= res.SF_clipped <= 4.0

    def test_peak_scaling(self, synthetic_record, ec8_target_spectrum):
        T, Sa = ec8_target_spectrum
        res = compute_scale_factor(ScalingInput(
            record=synthetic_record, target_T=T, target_Sa=Sa, method="peak",
        ))
        assert res.SF > 0
        assert res.method == "peak"

    def test_invalid_target_raises(self, synthetic_record):
        with pytest.raises(ScalingError):
            compute_scale_factor(ScalingInput(
                record=synthetic_record,
                target_T=[1.0], target_Sa=[1.0],
            ))

    def test_invalid_range_raises(self, synthetic_record, ec8_target_spectrum):
        T, Sa = ec8_target_spectrum
        with pytest.raises(ScalingError):
            compute_scale_factor(ScalingInput(
                record=synthetic_record, target_T=T, target_Sa=Sa,
                T_low=2.0, T_high=1.0,
            ))

    def test_invalid_method(self, synthetic_record, ec8_target_spectrum):
        T, Sa = ec8_target_spectrum
        with pytest.raises(ScalingError):
            compute_scale_factor(ScalingInput(
                record=synthetic_record, target_T=T, target_Sa=Sa,
                method="bogus",  # type: ignore[arg-type]
            ))


# ---------------------------------------------------------------------------
# selection
# ---------------------------------------------------------------------------
class TestSelectionService:
    def test_select_n(self, ec8_target_spectrum):
        T, Sa = ec8_target_spectrum
        recs = [SeismicRecord.synthetic(seed=i, PGA_g=0.15 + 0.01 * i)
                for i in range(8)]
        for i, r in enumerate(recs):
            r.metadata.Mw = 6.0 + i * 0.1
            r.metadata.Rjb = 10.0 + i * 5
            r.metadata.vs30 = 300.0 + i * 20
        res = select_records(SelectionInput(
            candidates=recs, target_T=T, target_Sa=Sa, n_select=3,
        ))
        assert res.n_selected == 3
        assert len(res.SFs) == 3

    def test_empty_candidates_raises(self, ec8_target_spectrum):
        T, Sa = ec8_target_spectrum
        with pytest.raises(SelectionError):
            select_records(SelectionInput(
                candidates=[], target_T=T, target_Sa=Sa, n_select=1,
            ))

    def test_zero_n_select(self, ec8_target_spectrum):
        T, Sa = ec8_target_spectrum
        recs = [SeismicRecord.synthetic(seed=i) for i in range(3)]
        with pytest.raises(SelectionError):
            select_records(SelectionInput(
                candidates=recs, target_T=T, target_Sa=Sa, n_select=0,
            ))
