"""Medidas de intensidad de El Centro 1940 NS: Arias, Husid, D5-95, D5-75, CAV, a_rms y PGV, con las dos implementaciones del paquete y una integración propia.

El paquete calcula la intensidad de Arias en dos sitios: `intensity_measures.arias_intensity` (regla de
los trapecios, g = 9,81, devuelve el total) y `filter.arias_intensity` (suma rectangular, g = 9,80665,
devuelve la curva acumulada). Ia = π/(2g)·∫a² dt (Arias 1970). Se comparan entre sí y con una
integración trapezoidal escrita aquí con NumPy, y se comprueba que Ia escala con SF² (ficha W00034).
La duración significativa D5-95 (Trifunac y Brady 1975) se calcula con `significant_duration`, con
`filter.significant_duration_D595` y con `SeismicRecord.D595`.

Anclas: PGA = 0,349 g (ficha W00010). La literatura sitúa D5-95 de este registro en torno a 24–26 s
(rango, no un valor cerrado); Arias y CAV solo se acotan por plausibilidad física, como en
`tests/test_golden_el_centro.py`: no hay una cifra publicada que se reproduzca aquí.

Ejecutar:  python examples/intensity_el_centro_arias_husid_d5_95_d5_75_cav_arms_pgv_two_implementations_and_sf2_scaling.py
"""
from pathlib import Path

import numpy as np

from groundmotions import SeismicRecord, arias_intensity as arias_acumulada, significant_duration_D595
from groundmotions.intensity_measures import arias_intensity, arms_significant, cav, husid, significant_duration

DATA = Path(__file__).resolve().parents[1] / "tests" / "data"


def main() -> None:
    a_ms2 = np.load(DATA / "el_centro_accel.npy")
    dt = 0.02
    rec = SeismicRecord(np.arange(a_ms2.size) * dt, a_ms2 / 9.81)
    print(f"El Centro NS: {a_ms2.size} muestras × {dt} s, PGA = {rec.PGA():.4f} g = {np.max(np.abs(a_ms2)):.3f} m/s²\n")

    ia_tr = arias_intensity(a_ms2, dt, g_units=False)
    ia_cum = arias_acumulada(rec)                       # g = 9,80665, suma rectangular, en g → m/s²
    trapz = getattr(np, "trapezoid", None) or getattr(np, "trapz")
    ia_np = np.pi / (2 * 9.81) * float(trapz(a_ms2 ** 2, dx=dt))
    print("Intensidad de Arias Ia = π/(2g)·∫a²dt [m/s]:")
    print(f"  intensity_measures.arias_intensity (trapecios, g = 9,81)      {ia_tr:.4f}")
    print(f"  filter.arias_intensity(rec)[-1] (rectángulos, g = 9,80665)   {ia_cum[-1]:.4f}  ({(ia_cum[-1] / ia_tr - 1) * 100:+.3f} %)")
    print(f"  integración NumPy escrita aquí (trapecios, g = 9,81)          {ia_np:.4f}  ({(ia_np / ia_tr - 1) * 100:+.1e} %)")
    ef_g = 9.80665 / 9.81 - 1.0          # el registro va en g: Ia = π·g/2·∫a_g² dt ∝ g
    ef_regla = ia_cum[-1] / ia_tr / (1.0 + ef_g) - 1.0
    print(f"  Diferencia entre las dos del paquete: efecto de g (9,80665/9,81 − 1) = {ef_g * 100:+.3f} %, "
          f"efecto de la regla de integración = {ef_regla * 100:+.4f} %.")

    d595 = significant_duration(a_ms2, dt, 0.05, 0.95, g_units=False)
    d575 = significant_duration(a_ms2, dt, 0.05, 0.75, g_units=False)
    print(f"\nDuración significativa (Trifunac-Brady): D5-95 = {d595:.2f} s "
          f"(filter: {significant_duration_D595(rec):.2f} s; SeismicRecord.D595: {rec.D595():.2f} s); D5-75 = {d575:.2f} s")
    en_rango = 24.0 <= d595 <= 26.0
    print(f"  D5-95 {'dentro' if en_rango else 'fuera'} del rango de la literatura (24–26 s); "
          f"el 75 % de la energía llega en {d575 / d595 * 100:.0f} % de D5-95.")
    h = np.asarray(husid(a_ms2, dt, g_units=False))
    t = np.arange(h.size) * dt
    hitos = ", ".join(f"H = {p:.2f} en t = {t[np.searchsorted(h, p)]:.2f} s" for p in (0.05, 0.25, 0.50, 0.75, 0.95))
    print(f"  Husid: {hitos}")

    cav_v = cav(a_ms2, dt, g_units=False)
    arms = arms_significant(a_ms2, dt, g_units=False)
    v = np.cumsum(a_ms2) * dt
    v_tr = np.concatenate([[0.0], np.cumsum(0.5 * (a_ms2[1:] + a_ms2[:-1])) * dt])
    print(f"\nCAV = ∫|a|dt = {cav_v:.2f} m/s; a_rms en D5-95 = {arms:.3f} m/s² ({arms / 9.81:.4f} g, "
          f"PGA/a_rms = {np.max(np.abs(a_ms2)) / arms:.2f})")
    print(f"PGV = {rec.PGV() * 100:.1f} cm/s (SeismicRecord.PGV, suma rectangular) y {np.max(np.abs(v_tr)) * 100:.1f} cm/s "
          f"(trapecios, aquí), sin corrección de línea base; velocidad final {v[-1] * 100:+.1f} cm/s")

    print("\nEscalado: Ia y CAV frente a SF (Ia ∝ SF², CAV ∝ SF, D5-95 no cambia)")
    for sf in (0.62, 1.05, 1.34, 1.84):          # factores de la ficha W00934
        r_ia = arias_intensity(a_ms2 * sf, dt, g_units=False) / ia_tr
        r_cav = cav(a_ms2 * sf, dt, g_units=False) / cav_v
        d = significant_duration(a_ms2 * sf, dt, g_units=False)
        print(f"  SF = {sf:.2f}: Ia/Ia0 = {r_ia:.4f} (SF² = {sf ** 2:.4f}), CAV/CAV0 = {r_cav:.4f}, D5-95 = {d:.2f} s")


if __name__ == "__main__":
    main()
