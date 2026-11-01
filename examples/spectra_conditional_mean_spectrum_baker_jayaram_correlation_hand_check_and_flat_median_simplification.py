"""Correlación espectral de Baker y Jayaram (2008) comprobada a mano y el «CMS» simplificado del paquete (mediana plana) frente al espectro EC8.

`correlation_baker_jayaram(T1, T2)` es el modelo de correlación de ln Sa entre dos periodos de Baker y
Jayaram (2008). Para T_mín ≥ 0,109 s vale ρ = 1 − cos(π/2 − 0,366·ln(T_máx/T_mín)), que aquí se
evalúa a mano. `cms_spectrum(T, T*, Sa*, ε, σ)` NO usa una ley de atenuación: supone una mediana
ln Sa PLANA (igual en todos los periodos) y una σ única, así que devuelve Sa*·exp(−ε·σ·(1 − ρ)). Es la
«campana» que dibuja la correlación alrededor de T*, no la forma espectral de un escenario: un CMS de
Baker (2011) necesita la mediana y la σ del GMPE en cada periodo.

Datos: T* = 0,759 s (periodo fundamental de la ficha W00934) y Sa* = Se(T*) del espectro EC8 Tipo 1,
terreno B, a_g = 0,30 g = 0,593 g (como en `tests/test_golden_fichas_seismic_records.py`); σ = 0,65.

Ejecutar:  python examples/spectra_conditional_mean_spectrum_baker_jayaram_correlation_hand_check_and_flat_median_simplification.py
"""
import math

import numpy as np

from groundmotions.conditional_mean_spectrum import cms_spectrum, correlation_baker_jayaram
from groundmotions.spectra_ec8 import EC8SpectrumInput, Sa_EC8

G = 9.80665


def main() -> None:
    Ts = 0.759
    sa_star = Sa_EC8(Ts, EC8SpectrumInput(ag_g=0.30, soil_class="B")) / G
    print(f"T* = {Ts} s, Sa* = Se_EC8(T*) = 0,30·1,2·2,5·0,5/{Ts} = {sa_star:.4f} g\n")
    T = np.array([0.05, 0.1, 0.2, 0.3, 0.5, 0.759, 1.0, 1.5, 2.0, 3.0, 4.0])
    print(f"  {'T [s]':>6} {'ρ paquete':>9} {'ρ a mano':>8} {'CMS ε=1':>8} {'CMS ε=2':>8} {'a mano ε=2':>10} {'Se EC8':>7}")
    peor = 0.0
    c1 = cms_spectrum(T, Ts, sa_star, epsilon_star=1.0, sigma_lnSa=0.65)
    c2 = cms_spectrum(T, Ts, sa_star, epsilon_star=2.0, sigma_lnSa=0.65)
    for i, x in enumerate(T):
        rho = correlation_baker_jayaram(x, Ts)
        tmin, tmax = min(x, Ts), max(x, Ts)
        mano = 1 - math.cos(math.pi / 2 - 0.366 * math.log(tmax / tmin)) if tmin >= 0.109 else float("nan")
        cms_mano = sa_star * math.exp(-2.0 * 0.65 * (1 - rho))
        if not math.isnan(mano):
            peor = max(peor, abs(rho - mano))
        se = Sa_EC8(float(x), EC8SpectrumInput(ag_g=0.30, soil_class="B")) / G
        txt = "  (T<0,109)" if math.isnan(mano) else f"{mano:8.4f}"
        print(f"  {x:6.3f} {rho:9.4f} {txt:>8} {c1[i]:8.4f} {c2[i]:8.4f} {cms_mano:10.4f} {se:7.4f}")
    print(f"\nρ del paquete frente a la fórmula para T_mín ≥ 0,109 s: máx. diferencia {peor:.1e}.")
    sim = max(abs(correlation_baker_jayaram(a, b) - correlation_baker_jayaram(b, a)) for a in T for b in T)
    print(f"Simetría ρ(T1, T2) = ρ(T2, T1): máx. diferencia {sim:.1e}; ρ(T*, T*) = {correlation_baker_jayaram(Ts, Ts):.1f}.")
    i_star = list(T).index(Ts)
    print(f"En T* el «CMS» vale Sa* para cualquier ε ({c1[i_star]:.4f} y {c2[i_star]:.4f} g); lejos de T* cae como "
          f"exp(−ε·σ·(1 − ρ)): en T = 0,05 s, {c2[0] / sa_star:.2f}·Sa* con ε = 2.")
    debajo = int(np.sum(c2 < np.array([Sa_EC8(float(x), EC8SpectrumInput(ag_g=0.30, soil_class='B')) / G for x in T]) - 1e-12))
    print(f"El «CMS» con ε = 2 queda por debajo del espectro EC8 en {debajo} de {T.size} periodos; con mediana plana, "
          f"sin embargo, sube por encima del EC8 en periodos largos ({c2[-1]:.3f} frente a "
          f"{Sa_EC8(4.0, EC8SpectrumInput(ag_g=0.30, soil_class='B')) / G:.3f} g en 4 s): es el efecto de no usar un GMPE.")


if __name__ == "__main__":
    main()
