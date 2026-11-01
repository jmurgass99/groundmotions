"""Factor de escala uniforme por mínimos cuadrados (`SpectralScaler`) comprobado a mano, escalado por PGA y recorte a [0,25; 4] para El Centro y L'Aquila frente al espectro EC8.

Objetivo: espectro elástico EC8 Tipo 1, terreno B, a_g = 0,30 g (ficha W00934), en el rango
[0,2·T1; 2·T1] con T1 = 0,759 s → [0,152; 1,518] s. `scale_factor_uniform` calcula en 50 periodos
  SF = Σ(Sa_obj·Sa_reg)/Σ(Sa_reg²)
que minimiza Σ(Sa_obj − SF·Sa_reg)². Aquí se rehace la suma a mano con los mismos 50 periodos, se compara
con otras dos elecciones habituales (cociente en T1 y media geométrica de cocientes) y se mira el escalado
por PGA (`scale_factor_peak`: PGA objetivo = Se(0) = a_g·S = 0,36 g). Un registro sintético débil
(PGA 0,02 g) muestra el recorte a SF_máx = 4 y la bandera `within_limits`.

Ejecutar:  python examples/scaling_uniform_least_squares_factor_hand_check_peak_scaling_and_clipping_el_centro_laquila_to_ec8.py
"""
from pathlib import Path

import numpy as np

from groundmotions import ResponseSpectrum, SeismicRecord, SpectralScaler
from groundmotions.spectra_ec8 import EC8SpectrumInput, spectrum_array

DATA = Path(__file__).resolve().parents[1] / "tests" / "data"
G = 9.80665


def main() -> None:
    T1 = 0.759
    Tt = np.linspace(0.0, 4.0, 401)
    Se = spectrum_array(Tt, EC8SpectrumInput(ag_g=0.30, soil_class="B")) / G
    sc = SpectralScaler(Tt, Se, T_low=0.2 * T1, T_high=2.0 * T1)
    regs = {
        "El Centro 1940 NS": SeismicRecord(np.arange(2688) * 0.02, np.load(DATA / "el_centro_accel.npy") / 9.81),
        "L'Aquila 2009 HW1": SeismicRecord(np.arange(2401) * 0.005, np.load(DATA / "laquila_accel.npy") / 9.81),
        "sintético débil": SeismicRecord.synthetic(duration=20.0, dt=0.01, PGA_g=0.02, seed=5),
    }
    Tr = np.linspace(sc.T_low, sc.T_high, 50)
    tgt = np.interp(Tr, Tt, Se)
    print(f"Objetivo EC8 Tipo 1 B, a_g = 0,30 g; rango [{sc.T_low:.3f}; {sc.T_high:.3f}] s, 50 periodos; "
          f"límites SF [{sc.SF_min}; {sc.SF_max}]\n")
    print(f"  {'registro':<19} {'PGA':>6} {'SF paq.':>7} {'SF mano':>7} {'recortado':>9} {'en límites':>10} "
          f"{'SF(T1)':>6} {'SF geom':>7} {'media esc./obj':>14} {'SF PGA':>6}")
    for nombre, r in regs.items():
        d = sc.scale_factor_uniform(r)
        sa = ResponseSpectrum(r, Tr).Sa
        sf_mano = float(np.sum(tgt * sa) / np.sum(sa ** 2))
        sf_t1 = float(np.interp(T1, Tt, Se) / ResponseSpectrum(r, np.array([T1])).Sa[0])
        sf_geo = float(np.exp(np.mean(np.log(tgt / sa))))
        pk = sc.scale_factor_peak(r)
        print(f"  {nombre:<19} {r.PGA():6.3f} {d['SF']:7.3f} {sf_mano:7.3f} {d['SF_clipped']:9.3f} "
              f"{str(d['within_limits']):>10} {sf_t1:6.3f} {sf_geo:7.3f} {d['mean_ratio']:14.3f} {pk['SF']:6.3f}")
        res_ls = np.sum((tgt - sf_mano * sa) ** 2)
        res_geo = np.sum((tgt - sf_geo * sa) ** 2)
        print(f"  {'':<19} residuo Σ(obj − SF·Sa)²: mínimos cuadrados {res_ls:.4f}, media geométrica {res_geo:.4f}"
              f" ({'≥' if res_geo >= res_ls - 1e-12 else '<'} el de mínimos cuadrados, como debe)")
    print(f"\nscale_factor_peak toma la PGA objetivo de Se(T = 0) = {np.interp(0.0, Tt, Se):.3f} g (= a_g·S). "
          f"El SF de PGA y el espectral difieren porque el contenido en frecuencia del registro no es el del espectro.")


if __name__ == "__main__":
    main()
