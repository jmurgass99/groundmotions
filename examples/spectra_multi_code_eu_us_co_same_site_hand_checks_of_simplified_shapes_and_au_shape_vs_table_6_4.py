"""Espectros por norma para un mismo emplazamiento (a_g = 0,25 g, suelo C): EN 1998-1, forma ASCE 7 y forma NSR-10 del paquete, comprobadas a mano con sus simplificaciones declaradas.

`spectra_codes.design_spectrum(code, ag_g, periods, soil_class, importance, R_or_q)` devuelve Sa en m/s²:
  * EU/SG: elástico Tipo 1 de EN 1998-1 (η = 1) dividido por q. Con q > 1 NO es el espectro de cálculo de
    §3.2.2.5 (otra rama en 0–T_B y cota inferior β·a_g, β = 0,2 recomendado).
  * US: ASCE 7-16 §11.4 con F_a(S_S) y F_v(S_1) de las tablas 11.4-1 y 11.4-2 (fuente secundaria). En la
    comparación S_S = 1,5·a_g y S_1 = 0,6·a_g son INFERIDOS (no de los mapas) y no hay rama T_L; después se
    repite con `ss_g`, `s1_g` y `TL_s` del ejemplo resuelto de SkyCiv (Portland). S_DS = ⅔·F_a·S_S, S_D1 = ⅔·F_v·S_1, T_s = S_D1/S_DS.
  * CO: NSR-10 §A.2.6.1 con A_v = A_a = a_g y F_a, F_v interpolados en las tablas A.2.4-3 y A.2.4-4
    (C con 0,25: 1,15 y 1,55), meseta 2,5·A_a·F_a·I, rama 1,2·A_v·F_v·I/T y T_L = 2,4·F_v.
  * AU: AS 1170.4-2007 con C_h(T) de la Tabla 6.4 para las clases Ae-Ee (desde la 1.3.1; antes era una
    forma propia, 3,3·C_h en la meseta, que no seguía la tabla). El caso compara las cinco clases con las
    expresiones de la tabla escritas a mano, tomadas de la ayuda de RAM Structural System (fuente
    secundaria: la tabla no se ha contrastado en el texto de la norma).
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
    SDS, SD1 = 2 / 3 * 1.3 * SS, 2 / 3 * 1.5 * S1
    Ts = SD1 / SDS
    us_mano = {0.0: 0.4 * SDS, 0.2: SDS, 1.0: SD1 / 1.0, 4.0: SD1 / 4.0}
    Fa_co, Fv_co = (1.2 + 1.1) / 2, (1.6 + 1.5) / 2     # suelo C entre A = 0,2 y 0,3
    SDS_co, SD1_co, TL_co = 2.5 * ag * Fa_co, 1.2 * ag * Fv_co, 2.4 * Fv_co
    Tc_co = SD1_co / SDS_co
    co_mano = {0.0: 0.4 * SDS_co, 0.5: SDS_co, 1.0: SD1_co / 1.0, 5.0: SD1_co * TL_co / 25.0}
    print("\nComprobación a mano:")
    for nombre, mano in (("EU", eu_mano), ("US", us_mano), ("CO", co_mano)):
        dif = max(abs(sa[nombre][list(T).index(x)] - v) for x, v in mano.items())
        print(f"  {nombre}: " + ", ".join(f"Sa({x:g}) = {v:.4f}" for x, v in mano.items()) + f" → máx. diferencia {dif:.1e} g")
    print(f"  US: S_S = {SS:.3f} g, S_1 = {S1:.3f} g, S_DS = {SDS:.3f} g, S_D1 = {SD1:.3f} g, T_0 = {0.2 * Ts:.2f} s, T_s = {Ts:.2f} s")
    print(f"  CO: meseta 2,5·A_a·F_a = {SDS_co:.3f} g, T_C = 0,48·A_v·F_v/(A_a·F_a) = {Tc_co:.2f} s, T_L = 2,4·F_v = {TL_co:.2f} s")
    us = {t: design_spectrum("US", 0.0, np.array([t]), "C", R_or_q=8.0, ss_g=0.885, s1_g=0.402, TL_s=16.0)
          ["Sa_m_per_s2"][0] / G for t in (0.3, 0.7792)}
    print(f"  US con S_S = 0,885 g, S_1 = 0,402 g, T_L = 16 s, suelo C, R = 8: C_s = {us[0.3]:.4f} en la meseta y "
          f"{us[0.7792]:.4f} con T = 0,7792 s (ejemplo publicado: 0,0885 y 0,0645)")
    k = max(sa, key=lambda c: sa[c].max())
    print(f"  Meseta más alta: {k} ({sa[k].max():.3f} g) — el US la rebaja con el ⅔ de S_DS y la S_S inferida.")

    q = 3.0
    eu_q = np.asarray(design_spectrum("EU", ag, T, suelo, R_or_q=q)["Sa_m_per_s2"]) / G
    i4 = list(T).index(4.0)
    print(f"\nCon q = {q} el paquete divide el elástico: Se/q = {eu_q[0]:.4f} g en T = 0 y {eu_q[i4]:.4f} g en T = 4 s. "
          f"El espectro de cálculo de EN 1998-1 §3.2.2.5 tiene otra rama en 0–T_B y una cota inferior β·a_g "
          f"(β = 0,2 recomendado) = {0.2 * ag:.3f} g, {'mayor' if 0.2 * ag > eu_q[i4] else 'menor'} que lo que da el paquete en 4 s.")

    # Tabla 6.4 de AS 1170.4-2007 escrita a mano, clase → (0 < T ≤ 0,1 s, 0,1 < T ≤ 1,5 s, T > 1,5 s)
    tabla = {
        "Ae": (lambda t: 0.8 + 15.5 * t, lambda t: min(0.704 / t, 2.35), lambda t: 1.056 / t**2),
        "Be": (lambda t: 1.0 + 19.4 * t, lambda t: min(0.88 / t, 2.94), lambda t: 1.32 / t**2),
        "Ce": (lambda t: 1.3 + 23.8 * t, lambda t: min(1.25 / t, 3.68), lambda t: 1.874 / t**2),
        "De": (lambda t: 1.1 + 25.8 * t, lambda t: min(1.98 / t, 3.68), lambda t: 2.97 / t**2),
        "Ee": (lambda t: 1.1 + 25.8 * t, lambda t: min(3.08 / t, 3.68), lambda t: 4.62 / t**2),
    }
    Tau = np.array([0.0, 0.05, 0.1, 0.3, 0.5, 1.0, 1.5, 2.0, 3.0])
    print("\nAU (AS 1170.4): C_h(T) del paquete (a_g = 1, I = 1, R = 1) frente a la Tabla 6.4 a mano")
    print(f"  {'clase':<5} " + " ".join(f"{t:6.2f}" for t in Tau) + "   máx. dif.")
    for clase, (rampa, media, larga) in tabla.items():
        ch = np.asarray(design_spectrum("AU", 1.0, Tau, clase)["Sa_m_per_s2"]) / G
        mano = [rampa(t) if t <= 0.1 else media(t) if t <= 1.5 else larga(t) for t in Tau]
        dif = max(abs(a - b) for a, b in zip(ch, mano))
        print(f"  {clase:<5} " + " ".join(f"{v:6.3f}" for v in ch) + f"   {dif:.1e}")
    sa_au = np.asarray(design_spectrum("AU", ag, np.array([0.5]), "Ce")["Sa_m_per_s2"]) / G
    print(f"  Con a_g = {ag} g y clase Ce: Sa(0,5 s) = {ag} × 2,50 = {sa_au[0]:.3f} g (k_p = 1, I = 1, R = 1). "
          "Tabla tomada de fuente secundaria: no usar para proyecto sin contrastarla en la norma.")
    for c, s in (("EU", "Ce"), ("US", "F"), ("CO", "S1")):
        try:
            design_spectrum(c, ag, T, s)
        except ValueError as exc:
            print(f"design_spectrum('{c}', soil_class='{s}'): ValueError «{exc}»")


if __name__ == "__main__":
    main()
