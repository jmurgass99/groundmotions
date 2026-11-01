"""Flujo completo: filtro sismológico → selección → escalado → validación EC8 → exportación (AT2, CSV, JSON) → memoria Markdown → gráficos.

Sustituye al antiguo `end_to_end_synthetic.py` (ruido blanco puro, que con factores recortados a 4 dejaba
el lote al 43 % del objetivo). Candidatos: El Centro 1940 NS y L'Aquila 2009 HW1 (tests/data) y ocho
sintéticos (ruido blanco modulado filtrado paso bajo a 1,5–6 Hz) con metadatos FICTICIOS. Objetivo: EC8
Tipo 1, terreno C, a_g = 0,25 g; T1 = 0,6 s. Pasos:
  1. `RecordFilter` (Mw 6–7,5; Rjb 0–50 km; vs30 180–800 m/s), sin filtrar por lo desconocido;
  2. `RecordSelector` elige 7 por error espectral con factor por mínimos cuadrados;
  3. factor común λ para cumplir las tres condiciones de EN 1998-1 §3.2.3.1.2 (`EC8Validator`);
  4. `export.export_batch` y `export.selection_report` con la validación;
  5. `visualization.plot_spectra` y `plot_time_histories_stacked` (matplotlib, sin pantalla).
Todo lo escrito va a `examples/out/end_to_end/` (o a `JM_EXAMPLES_OUT_DIR`).

Ejecutar:  python examples/end_to_end_filter_select_scale_ec8_validate_export_at2_csv_json_markdown_report_and_plots.py
"""
import math
import os
import shutil
from pathlib import Path

import numpy as np

from groundmotions import (
    EC8Validator, RecordFilter, RecordMetadata, RecordSelector, SeismicRecord, export, significant_duration_D595,
)
from groundmotions.signal_processing import butterworth_filter
from groundmotions.spectra_ec8 import EC8SpectrumInput, spectrum_array

DATA = Path(__file__).resolve().parents[1] / "tests" / "data"
OUT = Path(os.environ.get("JM_EXAMPLES_OUT_DIR", Path(__file__).resolve().parent / "out")) / "end_to_end"
G = 9.80665
#   nombre   fc   PGA   Mw    Rjb   vs30      (metadatos ficticios)
SINT = [("SYN01", 1.5, 0.20, 6.3, 14.0, 260.0), ("SYN02", 2.0, 0.25, 6.8, 22.0, 300.0),
        ("SYN03", 2.5, 0.18, 7.1, 35.0, 220.0), ("SYN04", 3.0, 0.30, 5.7, 10.0, 350.0),
        ("SYN05", 3.5, 0.22, 6.5, 65.0, 280.0), ("SYN06", 4.0, 0.28, 6.9, 18.0, 240.0),
        ("SYN07", 5.0, 0.24, 6.1, 9.0, 330.0), ("SYN08", 6.0, 0.26, 7.3, 28.0, 900.0)]


def candidatos() -> list[SeismicRecord]:
    regs = [
        SeismicRecord(np.arange(2688) * 0.02, np.load(DATA / "el_centro_accel.npy") / 9.81,
                      metadata=RecordMetadata(name="ElCentro_NS", event="Imperial Valley 1940", Mw=6.95, Rrup=6.09,
                                              vs30=213.4, database="tests/data")),
        SeismicRecord(np.arange(2401) * 0.005, np.load(DATA / "laquila_accel.npy") / 9.81,
                      metadata=RecordMetadata(name="LAquila_HW1", event="L'Aquila 2009", Mw=6.3, database="tests/data")),
    ]
    for i, (n, fc, pga, mw, rjb, vs) in enumerate(SINT):
        b = SeismicRecord.synthetic(duration=25.0, dt=0.01, PGA_g=pga, seed=200 + i)
        a = butterworth_filter(b.accel, 0.01, fc, kind="lowpass")
        regs.append(SeismicRecord(b.time, a * pga / np.max(np.abs(a)),
                                  metadata=RecordMetadata(name=n, event="sintético", Mw=mw, Rjb=rjb, Rrup=rjb + 2.0,
                                                          vs30=vs, database="synthetic")))
    for r in regs:
        r.metadata.PGA_g = r.PGA()
        r.metadata.duration_D595 = significant_duration_D595(r)
    return regs


def main() -> None:
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True, exist_ok=True)
    T1 = 0.6
    Tt = np.linspace(0.0, 4.0, 401)
    Se = spectrum_array(Tt, EC8SpectrumInput(ag_g=0.25, soil_class="C")) / G
    cands = candidatos()
    filt = RecordFilter(Mw_min=6.0, Mw_max=7.5, Rjb_min=0.0, Rjb_max=50.0, vs30_min=180.0, vs30_max=800.0)
    pasan = [r for r in cands if filt.matches(r.metadata)]
    fuera = [r.metadata.name for r in cands if not filt.matches(r.metadata)]
    print(f"1) Filtro: {len(cands)} → {len(pasan)} (excluidos: {', '.join(fuera)})")

    sel = RecordSelector(Tt, Se, T_low=0.2 * T1, T_high=2.0 * T1, n_select=7).select(pasan)
    regs, sfs = sel["records"], np.array(sel["SFs"])
    print(f"2) Selección: {sel['n_selected']} registros: " + ", ".join(f"{d['name']} ×{d['SF']:.2f}" for d in sel["selected"]))

    val = EC8Validator(T1=T1, target_T=Tt, target_Se=Se)
    r0 = val.validate(regs, sfs)
    lam = math.ceil(max(1.0, 0.9 / (r0["cr2_min_ratio"] - 5e-5), r0["cr4_agS_g"] / (r0["cr4_mean_pga_g"] - 5e-5)) * 1000) / 1000
    sfs = sfs * lam
    rep = val.validate(regs, sfs)
    print(f"3) EC8: antes mín(media/Se) = {r0['cr2_min_ratio']:.3f}, PGA media {r0['cr4_mean_pga_g']:.3f} g → λ = {lam:.3f} → "
          f"mín = {rep['cr2_min_ratio']:.3f}, PGA media {rep['cr4_mean_pga_g']:.3f} g ≥ {rep['cr4_agS_g']:.3f}: "
          f"all_criteria_ok = {rep['all_criteria_ok']}")

    log = export.export_batch(regs, list(sfs), OUT / "records", formats=("csv", "at2", "json"))
    informe = export.selection_report(regs, list(sfs), OUT / "seleccion.md", validation=rep,
                                      title="Selección EC8 — T1 = 0,6 s, terreno C, a_g = 0,25 g")
    print(f"4) Exportados {sum(len(v) for v in log.values())} ficheros en {OUT.name}/records/; memoria {informe.name} "
          f"({len(informe.read_text(encoding='utf-8').splitlines())} líneas). Tabla de la memoria:")
    for ln in informe.read_text(encoding="utf-8").splitlines()[4:4 + 2 + len(regs)]:
        print("   " + ln)

    try:
        import matplotlib
        matplotlib.use("Agg")
        from groundmotions import visualization
    except ImportError:
        print("5) matplotlib no instalado: sin gráficos (pip install groundmotions[ui])")
        return
    f1 = visualization.plot_spectra(regs, list(sfs), target_T=Tt, target_Sa=Se, T_low=0.2 * T1, T_high=2.0 * T1, n_T=60)
    f1.savefig(OUT / "espectros.png", dpi=110)
    f2 = visualization.plot_time_histories_stacked(regs, list(sfs))
    f2.savefig(OUT / "acelerogramas.png", dpi=110)
    pngs = sorted(p.name for p in OUT.glob("*.png"))
    print(f"5) Gráficos: {pngs} ({sum((OUT / p).stat().st_size for p in pngs) // 1024} kB en total)")


if __name__ == "__main__":
    main()
