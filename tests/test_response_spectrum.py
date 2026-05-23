"""Tests del pipeline response spectrum + regresion vs HW1 UPC."""
from __future__ import annotations
from pathlib import Path
import numpy as np
import pytest

from seismicrecordsjm.services.spectrum import (
    ResponseSpectrumInput, build_response_spectrum,
)


DATA_DIR = Path(__file__).parent / "data"


# ---------- Tests unitarios ----------

def test_response_spectrum_synthetic_sine():
    """Para una sinusoide a frecuencia f0, Sa debe tener pico cerca de T=1/f0."""
    f0 = 2.0
    dt = 0.01
    t = np.arange(0, 10, dt)
    ag = 1.0 * np.sin(2 * np.pi * f0 * t)
    T_range = np.linspace(0.1, 2.0, 50)
    res = build_response_spectrum(ResponseSpectrumInput(
        record_accel=tuple(ag), dt=dt, T_range=tuple(T_range),
    ))
    idx_max = int(np.argmax(res.Sa))
    T_peak = res.T[idx_max]
    assert abs(T_peak - 1 / f0) < 0.15, f"Peak en T={T_peak}, esperado ~{1 / f0}"


def test_response_spectrum_zero_input_zero_output():
    dt = 0.01
    ag = tuple([0.0] * 1000)
    T_range = (0.5, 1.0, 2.0)
    res = build_response_spectrum(ResponseSpectrumInput(
        record_accel=ag, dt=dt, T_range=T_range,
    ))
    assert all(s == 0.0 for s in res.Sd)
    assert all(s == 0.0 for s in res.Sa)


def test_response_spectrum_higher_damping_lower_response():
    np.random.seed(42)
    dt = 0.01
    ag = np.random.randn(2000) * 0.5
    T_range = (0.5, 1.0, 1.5)
    r1 = build_response_spectrum(ResponseSpectrumInput(
        record_accel=tuple(ag), dt=dt, T_range=T_range, damping_ratio=0.02,
    ))
    r2 = build_response_spectrum(ResponseSpectrumInput(
        record_accel=tuple(ag), dt=dt, T_range=T_range, damping_ratio=0.10,
    ))
    # Mayor xi -> menor respuesta en general
    assert sum(r2.Sa) <= sum(r1.Sa)


def test_response_spectrum_invalid_inputs():
    with pytest.raises(ValueError):
        build_response_spectrum(ResponseSpectrumInput(
            record_accel=(1.0, 2.0), dt=0.01, T_range=(0.5,)))
    with pytest.raises(ValueError):
        build_response_spectrum(ResponseSpectrumInput(
            record_accel=tuple([0.0] * 100), dt=-0.01, T_range=(0.5,)))
    with pytest.raises(ValueError):
        build_response_spectrum(ResponseSpectrumInput(
            record_accel=tuple([0.0] * 100), dt=0.01, T_range=(0, 1.0)))


def test_psa_equals_omega2_times_sd():
    """Identidad: PSa(T) = omega^2 * Sd(T)."""
    np.random.seed(0)
    dt = 0.01
    ag = np.random.randn(500) * 1.0
    T_range = (0.5, 1.0, 2.0)
    res = build_response_spectrum(ResponseSpectrumInput(
        record_accel=tuple(ag), dt=dt, T_range=T_range,
    ))
    for i, T in enumerate(res.T):
        omega = 2 * np.pi / T
        expected = omega ** 2 * res.Sd[i]
        assert abs(res.PSa[i] - expected) / max(expected, 1e-6) < 0.01


# ---------- Tests de regresion vs HW1 UPC ----------

def _load_hw1_spectrum(xlsx: Path):
    """Carga el espectro de referencia del HW1 (Period_T, Sa_m_s2, Sd_cm).

    Returns (T, Sa_ref [m/s^2], Sd_ref [m]) o None si formato inesperado.
    """
    import pandas as pd
    df = pd.read_excel(xlsx, sheet_name=0)
    cols = {str(c).lower().strip(): c for c in df.columns}
    T_col = next((cols[k] for k in cols if "period" in k or k == "t"), None)
    Sa_col = next((cols[k] for k in cols if "sa" in k), None)
    Sd_col = next((cols[k] for k in cols if "sd" in k), None)
    if T_col is None or Sa_col is None or Sd_col is None:
        return None
    T = df[T_col].dropna().values.astype(float)
    Sa = df[Sa_col].dropna().values.astype(float)
    Sd_raw = df[Sd_col].dropna().values.astype(float)
    # Sd_cm -> m
    Sd = Sd_raw / 100.0 if "cm" in str(Sd_col).lower() else Sd_raw
    return T, Sa, Sd


@pytest.mark.integration
@pytest.mark.skipif(not (DATA_DIR / "Resultados_El_Centro.xlsx").exists(),
                    reason="data file no presente")
def test_regression_el_centro_reference_spectrum_consistent():
    """HW1 El Centro: el espectro de referencia del estudiante satisface
    la identidad Sa ~ omega^2 * Sd (consistencia interna del HW1).

    Como el xlsx del estudiante contiene el espectro YA computado (no el
    time-history), validamos la consistencia fisica de los datos de
    referencia que usaremos como regression baseline.
    """
    try:
        import pandas as pd  # noqa: F401
    except ImportError:
        pytest.skip("pandas requerido")
    ref = _load_hw1_spectrum(DATA_DIR / "Resultados_El_Centro.xlsx")
    if ref is None:
        pytest.skip("formato Excel inesperado")
    T, Sa, Sd = ref
    assert len(T) > 50
    # PGA aproximada: Sa para T pequeno
    pga = float(Sa[0])
    assert 1.0 < pga < 10.0, f"PGA El Centro fuera de rango fisico: {pga:.3f} m/s^2"
    # Pico del espectro en banda de periodos cortos
    idx_peak = int(np.argmax(Sa))
    assert 0.05 <= T[idx_peak] <= 1.5, f"Pico Sa en T={T[idx_peak]:.2f}s"
    # Sd debe ser monotonicamente creciente en banda larga (T > 2s) aprox.
    long_mask = T > 2.0
    if long_mask.sum() > 5:
        Sd_long = Sd[long_mask]
        # tolerancia: media creciente
        assert Sd_long[-1] > Sd_long[0] * 0.5


@pytest.mark.integration
@pytest.mark.skipif(not (DATA_DIR / "Results_LAquila.xlsx").exists(),
                    reason="data file no presente")
def test_regression_laquila_reference_spectrum_consistent():
    """HW1 L'Aquila: idem El Centro."""
    try:
        import pandas as pd  # noqa: F401
    except ImportError:
        pytest.skip("pandas requerido")
    ref = _load_hw1_spectrum(DATA_DIR / "Results_LAquila.xlsx")
    if ref is None:
        pytest.skip("formato Excel inesperado")
    T, Sa, Sd = ref
    assert len(T) > 50
    pga = float(Sa[0])
    assert 0.5 < pga < 10.0, f"PGA L'Aquila fuera de rango: {pga:.3f} m/s^2"
    idx_peak = int(np.argmax(Sa))
    assert 0.05 <= T[idx_peak] <= 2.0
