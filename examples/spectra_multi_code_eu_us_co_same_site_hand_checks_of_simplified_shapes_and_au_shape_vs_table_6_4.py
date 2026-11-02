"""Espectros por norma para un mismo emplazamiento (a_g = 0,25 g, suelo C): EN 1998-1, forma ASCE 7 y forma NSR-10 del paquete, comprobadas a mano con sus simplificaciones declaradas.

`spectra_codes.design_spectrum(code, ag_g, periods, soil_class, importance, R_or_q)` devuelve Sa en m/s²:
  * EU/SG: elástico Tipo 1 de EN 1998-1 (η = 1) dividido por q. Con q > 1 NO es el espectro de cálculo de
    §3.2.2.5 (otra rama en 0–T_B y cota inferior β·a_g, β = 0,2 recomendado).
  * US: forma de ASCE 7-22 §11.4 con S_S = 1,5·a_g y S_1 = 0,6·a_g INFERIDOS (no de los mapas), F_a y F_v
    fijos por clase (C: 1,2 y 1,5) y sin rama T_L: S_DS = ⅔·F_a·S_S, S_D1 = ⅔·F_v·S_1, T_s = S_D1/S_DS.
  * CO: forma de NSR-10 §A.2.6 con A_v = A_a = a_g, F_a/F_v fijos (C: 1,2 y 1,5), meseta 2,5·A_a·F_a·I,
    rama 1,2·A_v·F_v·I/T y T_L = 4 s fijo (no contrastado con las tablas de la norma).
  * AU: AS 1170.4 desde la 1.3: continua y acotada (rampa hasta 3,3·C_h en 0,1 s y rama 2,75·C_h/T),
    pero no es la forma de la Tabla 6.4. El caso la compara con la rama corta de la tabla para la clase
    Ce, C_h(T) = 1,3 + 23,8·T en 0 < T ≤ 0,1 s (3,68 en 0,1 s), tomada de la ayuda de RAM Structural
    System (fuente secundaria: la tabla no se ha contrastado en la norma).
Sirve para comparar formas, no para obtener la aceleración de diseño de un sitio. Una clase de suelo
desconocida lanza `ValueError` (hasta la 1.2 se cambiaba por B o por factores por defecto).

Ejecutar:  python examples/spectra_multi_code_eu_us_co_same_site_hand_checks_of_simplified_shapes_and_au_shape_vs_table_6_4.py
"""
import numpy as np

from groundmotions.spectra_codes import design_spectrum, list_supported_codes

G = 9.80665


def main() -> None:
    ag, suelo = 0.25, "C"
    T = np.array([0.0, 0.05, 0.1, 0.2, 0.5, 0.6, 1.0, 2.0, 3.0, 4.0, 5.0])
    print(f"Códigos admitidos: {list_supported_codes()}; a_g = {ag} g, suelo {suelo}, I = 1, R = q = 1. Sa en g.\n")
    sa = {c: np.asarray(design_spectrum(c, ag, T, suelo)["Sa_m_per_s2"]) / G for c in ("EU", "SG", "US", "CO")}
    print(f"  {'T [s]':>5} " + " ".join(f"{c:>7}" for c in sa))
    for i, x in enumerate(T):
        print(f"  {x:5.2f} " + " ".join(f"{sa[c][i]:7.4f}" for c in sa))

    S, TB, TC, TD = 1.15, 0.20, 0.60, 2.0
    eu_mano = {0.0: ag * S, 0.5: 2.5 * ag * S, 1.0: 2.5 * ag * S * TC / 1.0, 4.0: 2.5 * ag * S * TC * TD / 16}
    SS, S1 = 1.5 * ag, 0.6 * ag
    SDS, SD1 = 2 / 3 * 1.2 * SS, 2 / 3 * 1.5 * S1
    Ts = SD1 / SDS
    us_mano = {0.0: 0.4 * SDS, 0.5: SDS, 1.0: SD1 / 1.0, 4.0: SD1 / 4.0}
    SDS_co, SD1_co = 2.5 * ag * 1.2, 1.2 * ag * 1.5
    Tc_co = SD1_co / SDS_co
    co_mano = {0.0: 0.4 * SDS_co, 0.5: SDS_co, 1.0: SD1_co / 1.0, 5.0: SD1_co * 4.0 / 25.0}
    print("\nComprobación a mano:")
    for nombre, mano in (("EU", eu_mano), ("US", us_mano), ("CO", co_mano)):
        dif = max(abs(sa[nombre][list(T).index(x)] - v) for x, v in mano.items())
        print(f"  {nombre}: " + ", ".join(f"Sa({x:g}) = {v:.4f}" for x, v in mano.items()) + f" → máx. diferencia {dif:.1e} g")
    print(f"  US: S_S = {SS:.3f} g, S_1 = {S1:.3f} g, S_DS = {SDS:.3f} g, S_D1 = {SD1:.3f} g, T_0 = {0.2 * Ts:.2f} s, T_s = {Ts:.2f} s")
    print(f"  CO: meseta 2,5·A_a·F_a = {SDS_co:.3f} g, T_C = 0,48·A_v·F_v/(A_a·F_a) = {Tc_co:.2f} s")
    k = max(sa, key=lambda c: sa[c].max())
    print(f"  Meseta más alta: {k} ({sa[k].max():.3f} g) — el US la rebaja con el ⅔ de S_DS y la S_S inferida.")

    q = 3.0
    eu_q = np.asarray(design_spectrum("EU", ag, T, suelo, R_or_q=q)["Sa_m_per_s2"]) / G
    i4 = list(T).index(4.0)
    print(f"\nCon q = {q} el paquete divide el elástico: Se/q = {eu_q[0]:.4f} g en T = 0 y {eu_q[i4]:.4f} g en T = 4 s. "
          f"El espectro de cálculo de EN 1998-1 §3.2.2.5 tiene otra rama en 0–T_B y una cota inferior β·a_g "
          f"(β = 0,2 recomendado) = {0.2 * ag:.3f} g, {'mayor' if 0.2 * ag > eu_q[i4] else 'menor'} que lo que da el paquete en 4 s.")

    Tau = np.array([0.0999, 0.1, 1.0])
    au = np.asarray(design_spectrum("AU", ag, Tau, "Ce")["Sa_m_per_s2"]) / G
    print(f"\nAU (AS 1170.4): Sa(0,0999 s) = {au[0]:.2f} g, Sa(0,1 s) = {au[1]:.2f} g, Sa(1 s) = {au[2]:.2f} g "
          f"— {'continua' if abs(au[1] / au[0] - 1) < 0.01 else f'salto ×{au[1] / au[0]:.1f}'} en T = 0,1 s.")
    ch = np.asarray(design_spectrum("AU", 1.0, np.array([0.0, 0.1]), "Ce")["Sa_m_per_s2"]) / G   # a_g = 1, I = 1, R = 1 → C_h
    ref = (1.3, 1.3 + 23.8 * 0.1)
    print(f"  C_h del paquete para Ce: {ch[0]:.2f} en T = 0 y {ch[1]:.2f} en 0,1 s; rama corta de la Tabla 6.4 "
          f"(fuente secundaria): {ref[0]:.2f} y {ref[1]:.2f} → {(ch[1] / ref[1] - 1) * 100:+.0f} % en la meseta. No usar para proyecto.")
    for c, s in (("EU", "Ce"), ("US", "F"), ("CO", "S1")):
        try:
            design_spectrum(c, ag, T, s)
        except ValueError as exc:
            print(f"design_spectrum('{c}', soil_class='{s}'): ValueError «{exc}»")


if __name__ == "__main__":
    main()
