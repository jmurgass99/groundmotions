"""Selección de 7 registros entre 12 candidatos con `RecordSelector`: filtro sismológico, factor por mínimos cuadrados, orden por error espectral y comprobación EC8 del lote elegido.

Candidatos: El Centro 1940 NS y L'Aquila 2009 HW1 (tests/data; Mw de los eventos, distancias y vs30 de
estación desconocidas salvo las de El Centro, tomadas del catálogo PEER RSN6) y diez registros sintéticos
(ruido blanco modulado filtrado paso bajo a 1,5–10 Hz) con metadatos FICTICIOS elegidos para ejercitar el
filtro: dos fuera de Mw, uno fuera de distancia, uno fuera de vs30 y uno sin Mw. `RecordFilter` no filtra
por lo desconocido pero lo cuenta (`unknown_criteria`).
`RecordSelector.select` calcula para cada candidato que pasa el filtro el factor por mínimos cuadrados en
[0,2T1; 2T1] recortado a [0,25; 4], el error cuadrático medio del espectro escalado frente al objetivo en
30 periodos, y se queda con los 7 de menor error. Objetivo: EC8 Tipo 1, terreno B, a_g = 0,30 g,
T1 = 0,759 s (ficha W00934). El lote elegido se comprueba con `EC8Validator`.

Ejecutar:  python examples/selection_record_selector_twelve_candidates_metadata_filter_spectral_mse_ranking_and_ec8_check.py
"""
from pathlib import Path

import numpy as np

from groundmotions import EC8Validator, RecordFilter, RecordMetadata, RecordSelector, SeismicRecord
from groundmotions.signal_processing import butterworth_filter
from groundmotions.spectra_ec8 import EC8SpectrumInput, spectrum_array

DATA = Path(__file__).resolve().parents[1] / "tests" / "data"
G = 9.80665
#           nombre      fc[Hz]  PGA    Mw     Rjb    vs30   (ficticios)
SINTETICOS = [("SYN01", 1.5, 0.18, 6.5, 12.0, 360.0), ("SYN02", 2.0, 0.22, 6.9, 25.0, 300.0),
              ("SYN03", 2.5, 0.25, 7.2, 8.0, 450.0), ("SYN04", 3.0, 0.20, 5.6, 15.0, 400.0),
              ("SYN05", 4.0, 0.30, 6.2, 70.0, 380.0), ("SYN06", 5.0, 0.15, 6.7, 30.0, 150.0),
              ("SYN07", 6.0, 0.28, None, 18.0, 500.0), ("SYN08", 8.0, 0.35, 6.4, 5.0, 620.0),
              ("SYN09", 10.0, 0.12, 7.9, 40.0, 300.0), ("SYN10", 3.5, 0.24, 6.6, 22.0, 340.0)]


def candidatos() -> list[SeismicRecord]:
    regs = [
        SeismicRecord(np.arange(2688) * 0.02, np.load(DATA / "el_centro_accel.npy") / 9.81,
                      metadata=RecordMetadata(name="ElCentro_NS", Mw=6.95, Rrup=6.09, vs30=213.4)),
        SeismicRecord(np.arange(2401) * 0.005, np.load(DATA / "laquila_accel.npy") / 9.81,
                      metadata=RecordMetadata(name="LAquila_HW1", Mw=6.3)),
    ]
    for i, (nombre, fc, pga, mw, rjb, vs) in enumerate(SINTETICOS):
        base = SeismicRecord.synthetic(duration=25.0, dt=0.01, PGA_g=pga, seed=80 + i)
        a = butterworth_filter(base.accel, 0.01, fc, kind="lowpass")
        rrup = None if mw is None else rjb + 2.0          # ficticio: Rrup ≥ Rjb
        regs.append(SeismicRecord(base.time, a * pga / np.max(np.abs(a)),
                                  metadata=RecordMetadata(name=nombre, Mw=mw, Rjb=rjb, Rrup=rrup, vs30=vs)))
    return regs


def main() -> None:
    T1 = 0.759
    Tt = np.linspace(0.0, 4.0, 401)
    Se = spectrum_array(Tt, EC8SpectrumInput(ag_g=0.30, soil_class="B")) / G
    cands = candidatos()
    filt = RecordFilter(Mw_min=6.0, Mw_max=7.5, Rjb_min=0.0, Rjb_max=50.0, vs30_min=180.0, vs30_max=800.0)
    print("Filtro: Mw 6,0–7,5; Rjb 0–50 km; vs30 180–800 m/s")
    for r in cands:
        m = r.metadata
        if not filt.matches(m):
            print(f"  excluido {m.name}: Mw {m.Mw}, Rjb {m.Rjb}, vs30 {m.vs30}")
    sel = RecordSelector(Tt, Se, T_low=0.2 * T1, T_high=2.0 * T1, n_select=7).select(cands, filt=filt)
    print(f"\n{sel['n_candidates_before_filter']} candidatos → {sel['n_after_filter']} tras el filtro → "
          f"{sel['n_selected']} seleccionados (orden por error espectral):")
    print(f"  {'#':>2} {'registro':<12} {'SF':>6} {'en límites':>10} {'MSE [g²]':>9} {'PGA':>6} {'PGA esc.':>8} {'sin comprobar':<15}")
    for i, (s, r) in enumerate(zip(sel["selected"], sel["records"]), 1):
        desc = ", ".join(filt.unknown_criteria(r.metadata)) or "—"
        print(f"  {i:2d} {s['name']:<12} {s['SF']:6.3f} {str(s['within_limits']):>10} {s['spectral_error']:9.5f} "
              f"{s['PGA_g']:6.3f} {s['PGA_g'] * s['SF']:8.3f} {desc:<15}")
    n_desc = sum(1 for r in sel["records"] if filt.unknown_criteria(r.metadata))
    print(f"  {n_desc} de {sel['n_selected']} entran con algún criterio sin comprobar (dato desconocido).")

    v = EC8Validator(T1=T1, target_T=Tt, target_Se=Se).validate(sel["records"], sel["SFs"])
    print(f"\nEC8 §3.2.3.1.2 del lote elegido: n = {v['n_records']} ({v['cr1_n_records_ok']}), PGA media "
          f"{v['cr4_mean_pga_g']:.3f} g frente a a_g·S {v['cr4_agS_g']:.3f} g ({v['cr4_mean_pga_ok']}), "
          f"mín(media/Se) = {v['cr2_min_ratio']:.3f} ({v['cr2_mean_90pct_ok']}) → {v['all_criteria_ok']}")
    if not v["all_criteria_ok"]:
        lam = max(0.9 / (v["cr2_min_ratio"] - 5e-5), v["cr4_agS_g"] / (v["cr4_mean_pga_g"] - 5e-5))
        print(f"Los factores individuales minimizan el error de cada registro, no garantizan la media: hace falta un "
              f"factor común λ = {lam:.3f} (ver el ejemplo de validación EC8).")


if __name__ == "__main__":
    main()
