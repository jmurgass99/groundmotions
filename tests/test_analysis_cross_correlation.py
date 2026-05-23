"""Tests para seismicrecordsjm.analysis.cross_correlation (SR-002)."""
import numpy as np
import pytest

from seismicrecordsjm.record import SeismicRecord, RecordMetadata
from seismicrecordsjm.analysis.cross_correlation import (
    cross_correlate,
    find_duplicates,
)


def _make_record(accel: np.ndarray, dt: float = 0.01) -> SeismicRecord:
    """Helper: crea un SeismicRecord a partir de un array de aceleracion."""
    t = np.arange(len(accel)) * dt
    return SeismicRecord(time=t, accel=accel)


# ----- Tests cross_correlate ------------------------------------------------

def test_identical_signal_correlation_one():
    """Senal identica -> correlacion 1.0."""
    rng = np.random.default_rng(10)
    a = rng.normal(size=500)
    rec_a = _make_record(a)
    rec_b = _make_record(a.copy())
    corr = cross_correlate(rec_a, rec_b)
    assert corr == pytest.approx(1.0, abs=1e-10)


def test_inverted_signal_correlation_one():
    """Senal invertida -> correlacion ~1.0 (valor absoluto)."""
    rng = np.random.default_rng(20)
    a = rng.normal(size=500)
    rec_a = _make_record(a)
    rec_b = _make_record(-a)
    corr = cross_correlate(rec_a, rec_b)
    assert corr == pytest.approx(1.0, abs=1e-10)


def test_independent_signals_low_correlation():
    """Senales independientes -> correlacion < 0.3."""
    rng = np.random.default_rng(30)
    a = rng.normal(size=1000)
    b = rng.normal(size=1000)
    rec_a = _make_record(a)
    rec_b = _make_record(b)
    corr = cross_correlate(rec_a, rec_b)
    assert corr < 0.3


def test_scaled_signal_correlation_one():
    """Senal escalada -> correlacion ~1.0."""
    rng = np.random.default_rng(40)
    a = rng.normal(size=500)
    rec_a = _make_record(a)
    rec_b = _make_record(a * 3.7)
    corr = cross_correlate(rec_a, rec_b)
    assert corr == pytest.approx(1.0, abs=1e-6)


def test_different_dt_interpolation():
    """Registros con distinto dt son interpolados antes de correlacionar."""
    freq = 2.0
    t1 = np.arange(0, 5, 0.01)
    a1 = np.sin(2 * np.pi * freq * t1)
    t2 = np.arange(0, 5, 0.02)
    a2 = np.sin(2 * np.pi * freq * t2)
    rec_a = SeismicRecord(time=t1, accel=a1)
    rec_b = SeismicRecord(time=t2, accel=a2)
    corr = cross_correlate(rec_a, rec_b)
    assert corr > 0.99


# ----- Tests find_duplicates ------------------------------------------------

def test_find_duplicates_detects_pair():
    """Detecta un par duplicado en una lista de 3 registros."""
    rng = np.random.default_rng(50)
    a = rng.normal(size=500)
    b = rng.normal(size=500)
    rec0 = _make_record(a)
    rec1 = _make_record(b)
    rec2 = _make_record(a * 2.0)  # duplicado de rec0
    pairs = find_duplicates([rec0, rec1, rec2], threshold=0.95)
    indices_found = {(p[0], p[1]) for p in pairs}
    assert (0, 2) in indices_found
    # rec0 vs rec1 no debe ser duplicado
    assert (0, 1) not in indices_found


def test_find_duplicates_empty_on_independent():
    """Lista de registros independientes -> lista vacia."""
    rng = np.random.default_rng(60)
    records = [_make_record(rng.normal(size=500)) for _ in range(4)]
    pairs = find_duplicates(records, threshold=0.95)
    assert pairs == []
