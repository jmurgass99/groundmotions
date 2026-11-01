"""Escalado por periodo de retorno con la ley de la ficha W00934, a_g(T_R) = a_g(475)·(T_R/475)^(1/3), y factores del lote para 100, 475, 1000 y 2500 años.

Ficha W00934 (Workshop 2 NLTHA, UPC): a_g(475) = 0,30 g; a_g(1000) = 0,3845 g; a_g(2500) = 0,522 g; factores
de escala tabulados 0,618–0,621 (100 años), 1,049 (475), 1,332–1,338 (1000) y 1,838 (2500) para el trío
italiano. Aquí se calcula la ley a mano, se comparan los cocientes de los factores de la ficha con
(T_R/475)^(1/3) y se aplica a un lote propio de 3 registros (El Centro NS, L'Aquila HW1 y un sintético
filtrado a 3 Hz): se ajusta a 475 años (mínimos cuadrados + factor común que cumple las tres condiciones
de EN 1998-1 §3.2.3.1.2) y, como el espectro EC8 es proporcional a a_g, los factores de otro T_R son los
de 475 años por a_g(T_R)/a_g(475); la validación contra el espectro de cada T_R debe dar el mismo cociente.
T1 = 0,759 s, terreno B (ficha W00934).

Ejecutar:  python examples/validation_hazard_scaling_return_period_law_w00934_ag_tr_100_475_1000_2500_and_set_scale_factors.py
"""
import math
from pathlib import Path

import numpy as np

from groundmotions import EC8Validator, RecordMetadata, SeismicRecord, SpectralScaler
from groundmotions.signal_processing import butterworth_filter
from groundmotions.spectra_ec8 import EC8SpectrumInput, spectrum_array

DATA = Path(__file__).resolve().parents[1] / "tests" / "data"
G = 9.80665
W00934_SF = {100: (0.618, 0.621), 475: (1.049, 1.049), 1000: (1.332, 1.338), 2500: (1.838, 1.838)}


def main() -> None:
    ag475, T1 = 0.30, 0.759
    print("Ley de peligrosidad a_g(T_R) = 0,30·(T_R/475)^(1/3) [g]:")
    print(f"  {'T_R [años]':>10} {'a_g [g]':>8} {'(T_R/475)^(1/3)':>15} {'SF ficha':>13} {'SF/SF(475) ficha':>16} {'diferencia':>10}")
    desv = []
    for tr, (lo, hi) in W00934_SF.items():
        k = (tr / 475) ** (1 / 3)
        r_ficha = (lo + hi) / 2 / 1.049
        desv.append(abs(r_ficha / k - 1))
        print(f"  {tr:10d} {ag475 * k:8.4f} {k:15.4f} {lo:6.3f}–{hi:<6.3f} {r_ficha:16.4f} {(r_ficha / k - 1) * 100:+9.2f} %")
    print(f"  Ficha: a_g(1000) = 0,3845 g y a_g(2500) = 0,522 g. Los cocientes de los factores de la ficha siguen la "
          f"ley con una desviación máxima de {max(desv) * 100:.2f} %.\n")

    regs = [
        SeismicRecord(np.arange(2688) * 0.02, np.load(DATA / "el_centro_accel.npy") / 9.81, metadata=RecordMetadata(name="ElCentro_NS")),
        SeismicRecord(np.arange(2401) * 0.005, np.load(DATA / "laquila_accel.npy") / 9.81, metadata=RecordMetadata(name="LAquila_HW1")),
    ]
    base = SeismicRecord.synthetic(duration=25.0, dt=0.01, PGA_g=0.2, seed=61)
    a = butterworth_filter(base.accel, 0.01, 3.0, kind="lowpass")
    regs.append(SeismicRecord(base.time, a * 0.2 / np.max(np.abs(a)), metadata=RecordMetadata(name="SYN_3Hz")))

    Tt = np.linspace(0.0, 4.0, 401)
    Se475 = spectrum_array(Tt, EC8SpectrumInput(ag_g=ag475, soil_class="B")) / G
    sc = SpectralScaler(Tt, Se475, T_low=0.2 * T1, T_high=2.0 * T1)
    sfs = np.array([sc.scale_factor_uniform(r)["SF_clipped"] for r in regs])
    r = EC8Validator(T1=T1, target_T=Tt, target_Se=Se475).validate(regs, sfs)
    lam = math.ceil(max(1.0, 0.9 / (r["cr2_min_ratio"] - 5e-5), r["cr4_agS_g"] / (r["cr4_mean_pga_g"] - 5e-5)) * 1000) / 1000
    sf475 = sfs * lam
    print(f"Lote a 475 años: factores por mínimos cuadrados {np.round(sfs, 3).tolist()}, factor común λ = {lam:.3f}")
    print(f"  {'T_R':>5} {'a_g [g]':>8} " + " ".join(f"{x.metadata.name:>12}" for x in regs) +
          f" {'mín media/Se':>12} {'PGA media/a_g·S':>15} {'cumple':>6}")
    ratios = []
    for tr in W00934_SF:
        k = (tr / 475) ** (1 / 3)
        Se = spectrum_array(Tt, EC8SpectrumInput(ag_g=ag475 * k, soil_class="B")) / G
        v = EC8Validator(T1=T1, target_T=Tt, target_Se=Se).validate(regs, sf475 * k)
        ratios.append(v["cr2_min_ratio"])
        print(f"  {tr:5d} {ag475 * k:8.4f} " + " ".join(f"{s:12.3f}" for s in sf475 * k) +
              f" {v['cr2_min_ratio']:12.4f} {v['cr4_mean_pga_g'] / v['cr4_agS_g']:15.4f} {str(v['all_criteria_ok']):>6}")
    print(f"\nEl cociente media/Se varía {max(ratios) - min(ratios):.1e} entre periodos de retorno (el de PGA solo por el "
          f"redondeo a 4 decimales del validador): escalar lote y objetivo por el mismo k deja la validación igual, "
          f"como predice la linealidad del espectro elástico.")


if __name__ == "__main__":
    main()
