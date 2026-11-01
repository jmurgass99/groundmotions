"""Lectura de CSV/ASCII con la aceleración en g, mg, m/s², cm/s² o gal: conversión a g, columna única con Δt y unidad desconocida rechazada.

Los primeros 10 s de El Centro 1940 NS (tests/data, m/s²) se escriben en cinco ficheros con unidades
distintas y separadores distintos (coma, punto y coma, espacios, tabulador) y se leen con `parse_csv`
indicando la unidad. Todos deben dar la misma PGA en g. Conversión a mano con g = 9,80665 m/s²:
3,4211 m/s² → 0,34886 g. El fichero de datos se generó con g = 9,81, así que la PGA en g que trae la
ficha (0,34874 g) difiere un 0,035 % de la convertida con la gravedad estándar: es el convenio de g.

También se muestra que una columna única exige Δt y que una unidad no reconocida lanza `ValueError`
(hasta la 1.2 se leía como g: «m/s²» con superíndice multiplicaba la aceleración por 9,81).

Ejecutar:  python examples/records_csv_units_g_mg_m_s2_cm_s2_gal_conversion_single_column_dt_and_unknown_unit_rejected.py
"""
import os
from pathlib import Path

import numpy as np

from groundmotions.parsers import parse_csv

DATA = Path(__file__).resolve().parents[1] / "tests" / "data"
OUT = Path(os.environ.get("JM_EXAMPLES_OUT_DIR", Path(__file__).resolve().parent / "out"))
G = 9.80665


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    ag = np.load(DATA / "el_centro_accel.npy")[:501]          # 0–10 s, m/s²
    dt = 0.02
    t = np.arange(ag.size) * dt
    pga_ms2 = float(np.max(np.abs(ag)))
    print(f"Tramo 0–10 s de El Centro NS: {ag.size} muestras, PGA = {pga_ms2:.4f} m/s² "
          f"→ a mano {pga_ms2 / G:.5f} g con g = {G}")

    casos = [
        ("g", ",", ag / G, "g"),
        ("mg", ";", ag / G * 1000.0, "mg"),
        ("m/s²", " ", ag, "m/s²"),
        ("cm/s2", "\t", ag * 100.0, "cm/s2"),
        ("gal", ",", ag * 100.0, "gal"),
    ]
    print(f"\n  {'unidad':>7} {'separador':>9} {'1.ª fila de datos':>26} {'PGA leída [g]':>14} {'error':>9}")
    pgas = []
    for unidad, sep, valores, arg in casos:
        p = OUT / f"el_centro_10s_{len(pgas)}.txt"
        cab = f"time_s{sep}accel_{unidad}"
        filas = [cab] + [f"{ti:.3f}{sep}{v:.6e}" for ti, v in zip(t, valores)]
        p.write_text("\n".join(filas) + "\n", encoding="utf-8")
        r = parse_csv(p, unit=arg)
        pgas.append(r.PGA())
        nombre_sep = {",": "coma", ";": "p. y coma", " ": "espacio", "\t": "tabulador"}[sep]
        fila1 = filas[1].replace("\t", " ")
        print(f"  {unidad:>7} {nombre_sep:>9} {fila1:>26} {r.PGA():14.5f} {(r.PGA() / (pga_ms2 / G) - 1) * 100:+8.4f}%")
    disp = (max(pgas) - min(pgas)) / min(pgas)
    print(f"\nLas cinco lecturas coinciden (dispersión {disp:.1e}, del orden del redondeo a 7 cifras); "
          f"la ficha da {0.34873739:.5f} g porque el .npy se generó con g = 9,81 ({(0.34873739 / (pga_ms2 / G) - 1) * 100:+.3f} %).")

    p1 = OUT / "una_columna.txt"
    p1.write_text("\n".join(f"{v:.6e}" for v in ag / G) + "\n", encoding="utf-8")
    try:
        parse_csv(p1)
    except ValueError as exc:
        print(f"\nUna columna sin dt: ValueError «{exc}»")
    r1 = parse_csv(p1, dt=dt)
    print(f"Con dt = {dt} s: {r1.accel.size} muestras, duración {r1.duration:.2f} s, PGA {r1.PGA():.5f} g")

    for mala in ("ft/s2", "m/s^3"):
        try:
            parse_csv(OUT / "el_centro_10s_0.txt", unit=mala)
            print(f"unidad '{mala}': leída (no debería)")
        except ValueError as exc:
            print(f"unidad '{mala}': ValueError «{str(exc).split('.')[0]}»")


if __name__ == "__main__":
    main()
