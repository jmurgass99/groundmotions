"""Validacion numerica del Newmark SDOF vs espectro pre-calculado HW1 UPC.

Cierra el loop de regresion numerica de ``build_response_spectrum`` comparando
contra el espectro Sa(T) generado por el estudiante (MATLAB, Newmark beta=0.25
gamma=0.5, xi=0.05) para los records El Centro 1940 y L'Aquila 2009.

Origen de los time-histories — documentado en ``tests/data/time_histories_meta.json``:
- El Centro: descarga canonica de vibrationdata (Imperial Valley 1940 NS,
  dt=0.02s, 2688 puntos, PGA=3.42 m/s^2 == referencia HW1).
- L'Aquila: NO disponible (el estudiante uso un .m privado). El test
  correspondiente se ``skip`` hasta que se aporte un record canonico.

Tolerancias documentadas:
- mediana < 5% (objetivo: el Newmark debe ser practicamente identico al MATLAB
  del estudiante salvo por la discretizacion temporal en periodos muy cortos).
- maximo  < 25% (el estudiante usa dt_int = min(0.01, T/50), por lo que para
  T < 0.1s interpola el acelerograma; ``build_response_spectrum`` usa el dt
  nativo del record, lo que produce desviacion residual <20% en T~0.05s).
- Por eso evaluamos solo en T >= 0.10s — banda dominante del HW1.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from seismicrecordsjm.services.spectrum import (
    ResponseSpectrumInput,
    build_response_spectrum,
)

DATA = Path(__file__).parent / "data"

# Tolerancias derivadas del pilot empirico (median ~0.08%, max ~3% en T>=0.1).
# Dejamos margen 6x sobre lo observado para permitir variaciones menores
# numericas entre plataformas sin enmascarar regresiones reales.
TOL_MEDIAN = 0.05   # 5%
TOL_MAX = 0.25      # 25%
T_FLOOR = 0.10      # s — evita la banda donde el HW1 interpola con T/50


def _load_record(name: str):
    accel = np.load(DATA / f"{name}_accel.npy")
    meta = json.loads((DATA / "time_histories_meta.json").read_text())[name]
    return accel, float(meta["dt"]), meta


def _load_reference_spectrum(xlsx_name: str):
    """Lee el espectro del estudiante (Period_T, Sa_m_s2)."""
    pd = pytest.importorskip("pandas")
    df = pd.read_excel(DATA / xlsx_name, sheet_name=0)
    cols = {c.lower().strip(): c for c in df.columns}
    T_col = next(c for k, c in cols.items() if "period" in k or k.startswith("t"))
    Sa_col = next(c for k, c in cols.items() if "sa" in k)
    return df[T_col].values.astype(float), df[Sa_col].values.astype(float)


def _eval_spectrum_error(record_name: str, xlsx_name: str, n_periods: int = 25):
    ag, dt, meta = _load_record(record_name)
    T_ref, Sa_ref = _load_reference_spectrum(xlsx_name)
    mask = T_ref >= T_FLOOR
    T_band = T_ref[mask]
    Sa_band = Sa_ref[mask]
    idxs = np.linspace(0, len(T_band) - 1, n_periods, dtype=int)
    T_eval = T_band[idxs]
    Sa_exp = Sa_band[idxs]
    res = build_response_spectrum(ResponseSpectrumInput(
        record_accel=tuple(float(a) for a in ag),
        dt=dt,
        T_range=tuple(float(t) for t in T_eval),
        damping_ratio=float(meta.get("damping", 0.05)),
    ))
    Sa_ours = np.array(res.Sa)
    rel = np.abs(Sa_ours - Sa_exp) / np.maximum(Sa_exp, 1e-3)
    return T_eval, Sa_ours, Sa_exp, rel


@pytest.mark.skipif(
    not (DATA / "el_centro_accel.npy").exists(),
    reason="time-history El Centro no extraido",
)
def test_el_centro_spectrum_vs_hw1():
    """Newmark de SeismicRecordsJm reproduce el espectro Sa del HW1 (El Centro)."""
    T_eval, Sa_ours, Sa_exp, rel = _eval_spectrum_error(
        "el_centro", "Resultados_El_Centro.xlsx",
    )
    median_err = float(np.median(rel))
    max_err = float(np.max(rel))
    assert median_err < TOL_MEDIAN, (
        f"Median error {median_err * 100:.2f}% (> {TOL_MEDIAN * 100:.0f}%) — "
        "posible regresion del Newmark SDOF"
    )
    assert max_err < TOL_MAX, (
        f"Max error {max_err * 100:.2f}% (> {TOL_MAX * 100:.0f}%) en T={T_eval[int(np.argmax(rel))]:.3f}s"
    )


@pytest.mark.skipif(
    not (DATA / "laquila_accel.npy").exists(),
    reason="time-history L'Aquila no extraido (record .m privado del HW1)",
)
def test_laquila_spectrum_vs_hw1():
    """Idem para L'Aquila (skipped hasta aportar record canonico)."""
    _, _, _, rel = _eval_spectrum_error(
        "laquila", "Results_LAquila.xlsx",
    )
    assert float(np.median(rel)) < TOL_MEDIAN
    assert float(np.max(rel)) < TOL_MAX


@pytest.mark.skipif(
    not (DATA / "el_centro_accel.npy").exists(),
    reason="time-history El Centro no extraido",
)
def test_pga_matches_record():
    """Sa(T -> 0) debe converger a la PGA del record (sanity check fisico)."""
    ag, dt, _ = _load_record("el_centro")
    pga = float(np.max(np.abs(ag)))
    res = build_response_spectrum(ResponseSpectrumInput(
        record_accel=tuple(float(a) for a in ag),
        dt=dt,
        T_range=(0.02, 0.05, 0.10),
    ))
    # En T muy pequeno con xi=5%, Sa debe estar en el entorno de la PGA.
    # Para T=0.02 (= dt nativo) admitimos +/-35% por discretizacion.
    assert abs(res.Sa[0] - pga) / pga < 0.35, (
        f"Sa(T=0.02)={res.Sa[0]:.3f} vs PGA={pga:.3f}"
    )


@pytest.mark.skipif(
    not (DATA / "el_centro_accel.npy").exists(),
    reason="time-history El Centro no extraido",
)
def test_el_centro_pga_matches_hw1():
    """La PGA del record almacenado coincide con la del HW1 (3.42 m/s^2)."""
    ag, _, meta = _load_record("el_centro")
    pga = float(np.max(np.abs(ag)))
    assert abs(pga - meta["hw1_PGA_m_s2_reference"]) < 0.01, (
        f"PGA actual {pga:.3f} != HW1 ref {meta['hw1_PGA_m_s2_reference']}"
    )
