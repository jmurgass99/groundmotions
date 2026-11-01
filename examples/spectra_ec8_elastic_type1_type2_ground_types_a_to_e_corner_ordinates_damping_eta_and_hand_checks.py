"""Espectro elástico horizontal de EN 1998-1 §3.2.2.2, Tipos 1 y 2, terrenos A a E: ordenadas en las esquinas comprobadas a mano y corrección por amortiguamiento η.

`spectra_ec8.Sa_EC8` (m/s²) implementa las cuatro ramas:
  0 ≤ T ≤ T_B: Se = a_g·S·[1 + T/T_B·(2,5η − 1)];   T_B ≤ T ≤ T_C: Se = 2,5·a_g·S·η;
  T_C ≤ T ≤ T_D: Se = 2,5·a_g·S·η·T_C/T;            T_D ≤ T: Se = 2,5·a_g·S·η·T_C·T_D/T²,
con S, T_B, T_C, T_D de las Tablas 3.2 (Tipo 1) y 3.3 (Tipo 2) y a_g = γ_I·a_gR. Se tabulan los
parámetros y la meseta 2,5·a_g·S, se comprueban a mano las ordenadas en T_B, T_C, T_D y 4 s, se
compara con `spectra_codes.design_spectrum("EU")` (solo Tipo 1, η = 1, q = 1) y se aplica
η = √(10/(5 + ξ)) para ξ = 2, 10 y 20 % (la cota inferior η ≥ 0,55 de la norma no se ha contrastado
y el paquete no la aplica: η se pasa tal cual). Datos: a_gR = 0,30 g, γ_I = 1,0 (como la ficha W00934).
Los valores de las tablas coinciden con los que reproducen varios manuales de programas; los anejos
nacionales pueden cambiarlos.

Ejecutar:  python examples/spectra_ec8_elastic_type1_type2_ground_types_a_to_e_corner_ordinates_damping_eta_and_hand_checks.py
"""
import math

import numpy as np

from groundmotions.spectra_codes import design_spectrum
from groundmotions.spectra_ec8 import _PARAMS_TYPE1, _PARAMS_TYPE2, EC8SpectrumInput, Sa_EC8

G = 9.80665


def main() -> None:
    ag = 0.30
    print(f"a_g = {ag} g, γ_I = 1,0, ξ = 5 % (η = 1). Se en g.\n")
    print(f"  {'tipo':>4} {'terreno':>7} {'S':>5} {'T_B':>5} {'T_C':>5} {'T_D':>4} {'Se(0)=a_g·S':>11} "
          f"{'meseta':>7} {'Se(T_C)':>8} {'Se(T_D)':>8} {'Se(4 s)':>8} {'máx|paq−mano|':>13}")
    peor = 0.0
    for tipo, tabla in ((1, _PARAMS_TYPE1), (2, _PARAMS_TYPE2)):
        for suelo, p in tabla.items():
            inp = EC8SpectrumInput(ag_g=ag, soil_class=suelo, spectrum_type=tipo)
            S, TB, TC, TD = p["S"], p["TB"], p["TC"], p["TD"]
            mano = {0.0: ag * S, TB: 2.5 * ag * S, TC: 2.5 * ag * S, TD: 2.5 * ag * S * TC / TD,
                    4.0: 2.5 * ag * S * TC * TD / 16.0}
            paq = {T: Sa_EC8(T, inp) / G for T in mano}
            dif = max(abs(paq[T] - mano[T]) for T in mano)
            peor = max(peor, dif)
            print(f"  {tipo:4d} {suelo:>7} {S:5.2f} {TB:5.2f} {TC:5.2f} {TD:4.1f} {paq[0.0]:11.4f} "
                  f"{paq[TB]:7.4f} {paq[TC]:8.4f} {paq[TD]:8.4f} {paq[4.0]:8.4f} {dif:13.1e}")
    print(f"\nTodas las ordenadas del paquete coinciden con las fórmulas a mano (máx. diferencia {peor:.1e} g).")

    T = np.linspace(0.0, 4.0, 81)
    for suelo in "ABCDE":
        eu = np.asarray(design_spectrum("EU", ag_g=ag, periods=T, soil_class=suelo)["Sa_m_per_s2"])
        ec8 = np.array([Sa_EC8(float(x), EC8SpectrumInput(ag_g=ag, soil_class=suelo)) for x in T])
        assert np.allclose(eu, ec8, rtol=1e-12), suelo
    print("design_spectrum('EU', q = 1) = Sa_EC8 Tipo 1 en 81 periodos de 0 a 4 s para los cinco terrenos.")

    print("\nCorrección por amortiguamiento, terreno C Tipo 1: η = √(10/(5 + ξ))")
    print(f"  {'ξ [%]':>5} {'η':>6} {'Se(T_C) [g]':>11} {'Se(1 s) [g]':>11} {'Se(1 s)/Se5%':>12}")
    base = Sa_EC8(1.0, EC8SpectrumInput(ag_g=ag, soil_class="C")) / G
    for xi in (2.0, 5.0, 10.0, 20.0):
        eta = math.sqrt(10.0 / (5.0 + xi))
        inp = EC8SpectrumInput(ag_g=ag, soil_class="C", damping_correction_eta=eta)
        s1 = Sa_EC8(1.0, inp) / G
        print(f"  {xi:5.0f} {eta:6.3f} {Sa_EC8(0.6, inp) / G:11.4f} {s1:11.4f} {s1 / base:12.3f}")
    inp = EC8SpectrumInput(ag_g=ag, soil_class="C", damping_correction_eta=math.sqrt(10 / 7))
    s0 = Sa_EC8(0.0, inp) / G
    print(f"  En T = 0 la ordenada no depende de η: Se(0; ξ = 2 %) = {s0:.4f} g "
          f"{'=' if abs(s0 - ag * 1.15) < 1e-12 else '≠'} a_g·S = {ag * 1.15:.4f} g.")

    print(f"\nTipo 1 frente a Tipo 2 en terreno C con la misma a_g = {ag} g (en la norma cada tipo tiene su propia a_g):")
    for x in (0.1, 0.25, 0.5, 1.0, 2.0):
        s1 = Sa_EC8(x, EC8SpectrumInput(ag_g=ag, soil_class="C", spectrum_type=1)) / G
        s2 = Sa_EC8(x, EC8SpectrumInput(ag_g=ag, soil_class="C", spectrum_type=2)) / G
        print(f"  T = {x:4.2f} s: Tipo 1 {s1:.3f} g, Tipo 2 {s2:.3f} g → mayor el Tipo {1 if s1 >= s2 else 2}")


if __name__ == "__main__":
    main()
