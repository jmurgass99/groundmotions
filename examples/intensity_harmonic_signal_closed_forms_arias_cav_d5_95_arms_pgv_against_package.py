"""Señal armónica a(t) = A·sen(2πft) con soluciones cerradas: Arias, CAV, D5-95, D5-75, a_rms y PGV del paquete frente a la fórmula.

Para un número entero de ciclos en una duración T (A en m/s²):
  * Ia = π/(2g)·∫A²sen² dt = π·A²·T/(4g)                    (Arias 1970)
  * CAV = ∫|A·sen| dt = 2·A·T/π
  * a_rms = A/√2; con energía uniforme H(t) ≈ t/T, así que D5-95 ≈ 0,90·T y D5-75 ≈ 0,70·T
  * v(t) = A/(2πf)·(1 − cos 2πft) → PGV = A/(πf)
Es la misma comprobación que `tests/test_golden_fichas_seismic_records.py` hace para Arias, extendida a
las demás medidas. A = 0,3 g, f = 2 Hz, T = 10 s, Δt = 0,005 s (100 muestras por ciclo).

Ejecutar:  python examples/intensity_harmonic_signal_closed_forms_arias_cav_d5_95_arms_pgv_against_package.py
"""
import math

import numpy as np

from groundmotions import SeismicRecord
from groundmotions.intensity_measures import arias_intensity, arms_significant, cav, significant_duration

G = 9.81


def main() -> None:
    A_g, f, T, dt = 0.30, 2.0, 10.0, 0.005
    A = A_g * G
    t = np.arange(0.0, T + dt / 2, dt)
    a = A * np.sin(2 * np.pi * f * t)
    print(f"a(t) = {A_g} g · sen(2π·{f}·t), T = {T} s ({f * T:.0f} ciclos), Δt = {dt} s, {t.size} muestras\n")

    filas = [
        ("Ia [m/s]", arias_intensity(a, dt, g_units=False), math.pi * A ** 2 * T / (4 * G), "π·A²·T/(4g)"),
        ("CAV [m/s]", cav(a, dt, g_units=False), 2 * A * T / math.pi, "2·A·T/π"),
        ("D5-95 [s]", significant_duration(a, dt, 0.05, 0.95, g_units=False), 0.90 * T, "0,90·T"),
        ("D5-75 [s]", significant_duration(a, dt, 0.05, 0.75, g_units=False), 0.70 * T, "0,70·T"),
        ("a_rms [m/s²]", arms_significant(a, dt, g_units=False), A / math.sqrt(2), "A/√2"),
        ("PGV [m/s]", SeismicRecord(t, a / G).PGV(g=G), A / (math.pi * f), "A/(π·f)"),
    ]
    print(f"  {'medida':<13} {'paquete':>10} {'cerrada':>10} {'fórmula':<12} {'diferencia':>11}")
    peor = 0.0
    for nombre, v_paq, v_cerr, formula in filas:
        dif = (v_paq / v_cerr - 1) * 100
        peor = max(peor, abs(dif))
        print(f"  {nombre:<13} {v_paq:10.4f} {v_cerr:10.4f} {formula:<12} {dif:+10.3f} %")
    print(f"\nMayor diferencia: {peor:.2f} %. D5-95 y D5-75 difieren por la oscilación de H(t) alrededor de t/T "
          f"(amplitud 1/(4πfT) = {1 / (4 * math.pi * f * T) * 100:.2f} % de T) y por el paso de {dt} s; "
          f"CAV, por los trapecios sobre |sen|, que tiene un pico en cada cero; PGV, por la suma rectangular de "
          f"SeismicRecord.PGV.")

    a_g = a / G
    ia_g, cav_g = arias_intensity(a_g, dt), cav(a_g, dt)
    iguales = abs(ia_g - filas[0][1]) < 1e-9 and abs(cav_g - filas[1][1]) < 1e-9
    print("\nMismas medidas con la entrada en g (g_units=True): "
          f"Ia = {ia_g:.4f} m/s, CAV = {cav_g:.4f} m/s "
          f"({'idénticas' if iguales else 'distintas'}: la conversión interna usa g = 9,81)")


if __name__ == "__main__":
    main()
