"""Capa de servicios funcionales (`groundmotions.services`): dataclass de entrada → función pura → dataclass de resultado, y errores tipados.

Es la capa que usa la API REST. Se encadenan los cuatro servicios con El Centro 1940 NS escrito como AT2:
  `parse_record` (AT2/CSV/sintético) → `compute_spectrum` (motor `ResponseSpectrum`) →
  `compute_scale_factor` (uniforme por mínimos cuadrados o por PGA) → `select_records` (filtro + orden).
y se comprueba que los resultados coinciden con las clases de bajo nivel. Los errores son subclases de
`RecordError` (que hereda de `ValueError`): `ParseError`, `ScalingError`, `SelectionError`.
Objetivo: EC8 Tipo 1, terreno B, a_g = 0,30 g; rango de escalado [0,152; 1,518] s (T1 = 0,759 s, W00934).

Ejecutar:  python examples/services_functional_api_parse_record_compute_spectrum_scale_factor_select_records_and_typed_errors.py
"""
import os
from pathlib import Path

import numpy as np

from groundmotions import ResponseSpectrum, SeismicRecord, SpectralScaler
from groundmotions.exceptions import ParseError, RecordError, ScalingError, SelectionError
from groundmotions.parsers import write_at2
from groundmotions.services import (
    RecordParseInput, ScalingInput, SelectionInput, SpectrumInput,
    compute_scale_factor, compute_spectrum, parse_record, select_records, synthetic_record,
)
from groundmotions.spectra_ec8 import EC8SpectrumInput, spectrum_array

DATA = Path(__file__).resolve().parents[1] / "tests" / "data"
OUT = Path(os.environ.get("JM_EXAMPLES_OUT_DIR", Path(__file__).resolve().parent / "out"))
G = 9.80665


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    ec = SeismicRecord(np.arange(2688) * 0.02, np.load(DATA / "el_centro_accel.npy") / 9.81)
    p = write_at2(ec, OUT / "ElCentro_services.AT2", "Imperial Valley 1940 El Centro NS")

    rr = parse_record(RecordParseInput(filepath=p, fmt="at2"))
    print(f"parse_record: {rr.name}, {rr.npts} muestras, Δt = {rr.dt} s, {rr.duration:.2f} s, PGA = {rr.PGA_g:.4f} g, "
          f"PGV = {rr.PGV_ms * 100:.1f} cm/s, D5-95 = {rr.D595_s:.2f} s")

    sp = compute_spectrum(SpectrumInput(record=rr.record, T_min=0.05, T_max=4.0, n_T=80))
    ref = ResponseSpectrum(rr.record, np.asarray(sp.T)).Sa
    print(f"compute_spectrum: {len(sp.T)} periodos, Sa máx = {sp.Sa_max_g:.3f} g en T = {sp.T_at_Sa_max:.2f} s; "
          f"igual a ResponseSpectrum: {np.allclose(sp.Sa_g, ref)}")

    T1 = 0.759
    Tt = np.linspace(0.0, 4.0, 401)
    Se = spectrum_array(Tt, EC8SpectrumInput(ag_g=0.30, soil_class="B")) / G
    for metodo in ("uniform", "peak"):
        s = compute_scale_factor(ScalingInput(record=rr.record, target_T=Tt, target_Sa=Se, T_low=0.2 * T1,
                                              T_high=2.0 * T1, method=metodo))
        print(f"compute_scale_factor({metodo}): SF = {s.SF:.4f}, recortado {s.SF_clipped:.4f}, en límites {s.within_limits}, "
              f"extras {sorted(s.extras)}")
    directo = SpectralScaler(Tt, Se, 0.2 * T1, 2.0 * T1).scale_factor_uniform(rr.record)["SF"]
    print(f"  SpectralScaler directo: SF = {directo:.4f}")

    cands = [rr.record] + [synthetic_record(duration=20.0, dt=0.01, PGA_g=pga, seed=s).record
                           for s, pga in ((1, 0.2), (2, 0.3), (3, 0.25))]
    for i, c in enumerate(cands[1:], 1):
        c.metadata.name, c.metadata.Mw, c.metadata.Rjb, c.metadata.vs30 = f"SYN{i}", 6.0 + 0.4 * i, 10.0 * i, 300.0 + 50 * i
    sel = select_records(SelectionInput(candidates=cands, target_T=Tt, target_Sa=Se, T_low=0.2 * T1, T_high=2.0 * T1,
                                        n_select=2, Mw_min=6.0, Mw_max=7.0))
    print(f"select_records: {sel.n_candidates} candidatos → {sel.n_after_filter} tras filtro Mw 6–7 → "
          f"{sel.n_selected}: " + ", ".join(f"{d['name']} (SF {d['SF']:.2f}, Mw {d['Mw']})" for d in sel.selected))

    print("\nErrores tipados (todos son RecordError y ValueError):")
    pruebas = [
        ("parse_record fmt='xyz'", lambda: parse_record(RecordParseInput(filepath=p, fmt="xyz"))),
        ("compute_scale_factor T_low ≥ T_high", lambda: compute_scale_factor(
            ScalingInput(record=rr.record, target_T=Tt, target_Sa=Se, T_low=2.0, T_high=1.0))),
        ("select_records n_select = 0", lambda: select_records(
            SelectionInput(candidates=cands, target_T=Tt, target_Sa=Se, n_select=0))),
        ("compute_spectrum n_T = 1", lambda: compute_spectrum(SpectrumInput(record=rr.record, n_T=1))),
    ]
    for nombre, f in pruebas:
        try:
            f()
            print(f"  {nombre}: sin error (no debería)")
        except (ParseError, ScalingError, SelectionError, RecordError) as exc:
            print(f"  {nombre}: {type(exc).__name__} (ValueError: {isinstance(exc, ValueError)}) «{exc}»")


if __name__ == "__main__":
    main()
