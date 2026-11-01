"""Espectro elástico de Newmark y Hall (1982) a partir de PGA, PGV y PGD: esquinas por intersección, amortiguamiento y percentil 84,1 %.

Los factores de amplificación son α = c + d·ln(ξ %) (mediana: c = 3,21/2,31/1,82 y d = −0,68/−0,41/−0,27
para aceleración, velocidad y desplazamiento; 84,1 %: 4,38/3,38/2,73 y −1,04/−0,67/−0,45). Con ξ = 5 %:
α_A = 2,12, α_V = 1,65, α_D = 1,39. El espectro es PGA hasta 1/33 s, rampa log-log hasta 1/8 s y, de 1/8 s
a 10 s, el mínimo de α_A·PGA, ω·α_V·PGV y ω²·α_D·PGD; las esquinas T_c = 2π·α_V·PGV/(α_A·PGA) y
T_d = 2π·α_D·PGD/(α_V·PGV) salen de las intersecciones (hasta la 1.2 estaban fijas en 0,5 y 4 s y el
espectro saltaba). Movimiento de referencia de los textos que reproducen el método: PGA = 1 g, PGV = 48 in/s = 121,92 cm/s,
PGD = 36 in = 91,44 cm (cocientes v/a = 48 in/s/g y a·d/v² = 6).

Ejecutar:  python examples/spectra_newmark_hall_elastic_spectrum_from_pga_pgv_pgd_corner_periods_damping_and_84th_percentile.py
"""
import math

import numpy as np

from groundmotions.signal_processing import newmark_hall_amplification, newmark_hall_spectrum

G = 9.80665


def main() -> None:
    pga, pgv, pgd = 1.0, 121.92, 91.44
    print(f"PGA = {pga} g, PGV = {pgv} cm/s, PGD = {pgd} cm;  a·d/v² = {pga * G * pgd / 100 / (pgv / 100) ** 2:.2f}\n")
    print(f"  {'ξ [%]':>5} {'pct':>5} {'α_A':>6} {'α_V':>6} {'α_D':>6} {'a mano α_A':>10} {'T_c [s]':>7} {'T_d [s]':>7} "
          f"{'Sa meseta [g]':>13} {'Sv [cm/s]':>9} {'Sd [cm]':>7}")
    for pct in (50.0, 84.1):
        for xi in (0.02, 0.05, 0.10):
            a = newmark_hall_amplification(xi, pct)
            c, d = (3.21, -0.68) if pct == 50.0 else (4.38, -1.04)
            Tc = 2 * math.pi * a["V"] * pgv / 100 / (a["A"] * pga * G)
            Td = 2 * math.pi * a["D"] * pgd / 100 / (a["V"] * pgv / 100)
            print(f"  {xi * 100:5.0f} {pct:5.1f} {a['A']:6.3f} {a['V']:6.3f} {a['D']:6.3f} {c + d * math.log(xi * 100):10.3f} "
                  f"{Tc:7.3f} {Td:7.3f} {a['A'] * pga:13.3f} {a['V'] * pgv:9.1f} {a['D'] * pgd:7.1f}")

    T = np.array([0.02, 1 / 33, 0.06, 1 / 8, 0.3, 0.6, 0.7, 1.0, 2.0, 3.9, 4.0, 6.0, 10.0, 20.0, 33.0, 50.0])
    sa = newmark_hall_spectrum(T, pga, pgv, pgd) / G
    a = newmark_hall_amplification(0.05)
    print("\nEspectro mediano con ξ = 5 % (Sa en g; rama que manda):")
    for x, s in zip(T, sa):
        w = 2 * math.pi / x
        cotas = {"α_A·PGA": a["A"] * pga, "ω·α_V·PGV": w * a["V"] * pgv / 100 / G, "ω²·α_D·PGD": w * w * a["D"] * pgd / 100 / G}
        if x <= 1 / 33:
            rama = "PGA"
        elif x < 1 / 8:
            rama = "rampa log-log"
        elif x <= 10:
            rama = min(cotas, key=cotas.get)
        else:
            rama = "S_d → PGD"
        print(f"  T = {x:7.3f} s  Sa = {s:7.4f} g  S_d = {s * G / w ** 2 * 100:7.2f} cm   {rama}")

    Tc = 2 * math.pi * a["V"] * pgv / 100 / (a["A"] * pga * G)
    Td = 2 * math.pi * a["D"] * pgd / 100 / (a["V"] * pgv / 100)
    s_c = newmark_hall_spectrum(np.array([Tc * (1 - 1e-6), Tc * (1 + 1e-6)]), pga, pgv, pgd)
    s_d = newmark_hall_spectrum(np.array([Td * (1 - 1e-6), Td * (1 + 1e-6)]), pga, pgv, pgd)
    print(f"\nContinuidad (variación entre T·(1 − 1e-6) y T·(1 + 1e-6)): en T_c = {Tc:.3f} s {abs(s_c[1] / s_c[0] - 1):.1e}; "
          f"en T_d = {Td:.3f} s "
          f"{abs(s_d[1] / s_d[0] - 1):.1e}. Con esquinas fijas en 0,5 y 4 s (versión 1.2) el salto en 0,5 s era de "
          f"2,12 g a {2 * math.pi / 0.5 * 1.65 * pgv / 100 / G:.2f} g para este movimiento.")
    s84 = newmark_hall_spectrum(np.array([0.3, 1.0, 5.0]), pga, pgv, pgd, percentile=84.1)
    s50 = newmark_hall_spectrum(np.array([0.3, 1.0, 5.0]), pga, pgv, pgd)
    print("Cociente 84,1 % / mediana en T = 0,3; 1; 5 s: " + ", ".join(f"{r:.3f}" for r in s84 / s50))


if __name__ == "__main__":
    main()
