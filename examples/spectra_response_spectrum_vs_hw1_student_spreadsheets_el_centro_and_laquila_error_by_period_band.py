"""Espectros de El Centro y L'Aquila frente a las hojas de cálculo del ejercicio HW1 (UPC): error por banda de periodos de los dos motores del paquete.

`tests/data/Resultados_El_Centro.xlsx` y `Results_LAquila.xlsx` contienen el espectro que obtuvo el
estudiante en MATLAB (200 periodos de 0,01 a 3,99 s, ξ = 5 %; Newmark β = 1/4 con el acelerograma
interpolado a Δt = mín(0,01; T/50), según la ficha W00021). Es una referencia independiente del código
Python. Se comparan:
  * `ResponseSpectrum` (β = 1/6, subpasos hasta T/50): Sa = ω²·S_d;
  * `build_response_spectrum` (β = 1/4 con el Δt nativo del registro): PSa = ω²·S_d.
El registro de El Centro tiene Δt = 0,02 s (pocos pasos por periodo en T < 0,2 s) y el de L'Aquila
Δt = 0,005 s. Se necesita `openpyxl` (extra `test` o `xlsx`); sin él el ejemplo lo dice y termina.

Ejecutar:  python examples/spectra_response_spectrum_vs_hw1_student_spreadsheets_el_centro_and_laquila_error_by_period_band.py
"""
import json
from pathlib import Path

import numpy as np

from groundmotions import ResponseSpectrum, SeismicRecord
from groundmotions.services.spectrum import ResponseSpectrumInput, build_response_spectrum

DATA = Path(__file__).resolve().parents[1] / "tests" / "data"
G = 9.81
BANDAS = ((0.0, 0.1), (0.1, 0.5), (0.5, 1.5), (1.5, 4.0))


def lee_hoja(nombre: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    import openpyxl

    ws = openpyxl.load_workbook(DATA / nombre, read_only=True, data_only=True).worksheets[0]
    filas = [r for r in ws.iter_rows(values_only=True)][1:]
    arr = np.array([[float(x) for x in r[:3]] for r in filas if r[0] is not None])
    return arr[:, 0], arr[:, 1], arr[:, 2]


def main() -> None:
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        print("openpyxl no está instalado (pip install groundmotions[xlsx]): no se pueden leer las hojas del HW1.")
        return
    meta = json.loads((DATA / "time_histories_meta.json").read_text(encoding="utf-8"))
    for clave, hoja in (("el_centro", "Resultados_El_Centro.xlsx"), ("laquila", "Results_LAquila.xlsx")):
        ag = np.load(DATA / f"{clave}_accel.npy")
        dt = float(meta[clave]["dt"])
        T, sa_ref, sd_ref = lee_hoja(hoja)
        rec = SeismicRecord(np.arange(ag.size) * dt, ag / G)
        sa_rs = ResponseSpectrum(rec, T).Sa * G
        sa_bb = np.asarray(build_response_spectrum(ResponseSpectrumInput(tuple(ag), dt, tuple(T))).PSa)
        ident = np.max(np.abs((2 * np.pi / T) ** 2 * sd_ref / 100 / sa_ref - 1))
        print(f"{clave}: {ag.size} muestras × {dt} s, PGA {np.max(np.abs(ag)):.3f} m/s²; hoja '{hoja}' con {T.size} periodos "
              f"({T[0]:.2f}–{T[-1]:.2f} s); en la hoja Sa ≈ ω²·S_d (desviación máx. {ident * 100:.1f} %)")
        print(f"  {'banda T [s]':<12} {'n':>3} {'β=1/6 mediana':>13} {'máx':>7} {'β=1/4 Δt mediana':>16} {'máx':>7}")
        for lo, hi in BANDAS:
            m = (T >= lo) & (T < hi)
            e1 = np.abs(sa_rs[m] / sa_ref[m] - 1) * 100
            e2 = np.abs(sa_bb[m] / sa_ref[m] - 1) * 100
            print(f"  {lo:4.1f}–{hi:<6.1f} {m.sum():4d} {np.median(e1):12.2f}% {np.max(e1):6.2f}% "
                  f"{np.median(e2):15.2f}% {np.max(e2):6.2f}%")
        e1 = np.abs(sa_rs / sa_ref - 1)
        e2 = np.abs(sa_bb / sa_ref - 1)
        i1, i2 = int(np.argmax(e1)), int(np.argmax(e2))
        k = int(np.argmax(sa_ref))
        print(f"  Global: β = 1/6 + subpasos máx. {e1[i1] * 100:.2f} % (T = {T[i1]:.2f} s); β = 1/4 con Δt nativo "
              f"máx. {e2[i2] * 100:.2f} % (T = {T[i2]:.2f} s).")
        print(f"  Pico de la hoja: {sa_ref[k]:.3f} m/s² en T = {T[k]:.2f} s; paquete (β = 1/6): {sa_rs[k]:.3f} m/s²\n")


if __name__ == "__main__":
    main()
