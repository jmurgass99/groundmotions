"""Validación EN 1998-1 §3.2.3.1.2(4) de un lote de 7 registros: las tres condiciones obligatorias y el factor común que hace cumplir el 90 % y la PGA media.

Las tres condiciones obligatorias para un lote de acelerogramas son: (a) al menos 3 registros; (b) la media
de las aceleraciones de periodo cero (PGA) de los registros no menor que a_g·S; (c) en [0,2·T1; 2·T1], la
media de los espectros elásticos al 5 % no menor que el 90 % del espectro elástico. Con 7 registros o más
se puede usar la media de las respuestas en lugar del máximo (ficha W00034). `EC8Validator` publica las
tres (`cr1`, `cr4`, `cr2`) y una recomendación no normativa (`cr3`, ningún espectro individual < 50 %).
La condición (b) faltaba hasta la 1.2.

Lote: El Centro 1940 NS y L'Aquila 2009 HW1 (tests/data) y cinco registros sintéticos (ruido blanco
modulado de `SeismicRecord.synthetic` filtrado paso bajo a 2–6 Hz con `butterworth_filter` y llevado a
PGA = 0,20 g): no representan un escenario sísmico; sirven para tener 7 espectros de formas distintas.
Objetivo: EC8 Tipo 1, terreno B, a_g = 0,30 g (a_g·S = 0,36 g). Dos estructuras: T1 = 0,759 s (ficha
W00934) y T1 = 1,6 s. Procedimiento en cada una:
  1. factor por mínimos cuadrados de cada registro en [0,2T1; 2T1] (`SpectralScaler`) y validación;
  2. factor común λ = máx(0,9/mín(media/Se); a_g·S/PGA media), redondeado al alza a la milésima, para
     todo el lote (escalar todos por λ conserva la forma de la media) y nueva validación.

Ejecutar:  python examples/validation_ec8_3_2_3_1_2_three_conditions_set_of_seven_records_common_factor_for_90_percent_and_mean_pga.py
"""
import math
from pathlib import Path

import numpy as np

from groundmotions import EC8Validator, RecordMetadata, SeismicRecord, SpectralScaler
from groundmotions.signal_processing import butterworth_filter
from groundmotions.spectra_ec8 import EC8SpectrumInput, spectrum_array

DATA = Path(__file__).resolve().parents[1] / "tests" / "data"
G = 9.80665


def lote() -> list[SeismicRecord]:
    regs = [
        SeismicRecord(np.arange(2688) * 0.02, np.load(DATA / "el_centro_accel.npy") / 9.81,
                      metadata=RecordMetadata(name="ElCentro_NS")),
        SeismicRecord(np.arange(2401) * 0.005, np.load(DATA / "laquila_accel.npy") / 9.81,
                      metadata=RecordMetadata(name="LAquila_HW1")),
    ]
    for i, fc in enumerate((2.0, 3.0, 4.0, 5.0, 6.0)):
        base = SeismicRecord.synthetic(duration=25.0, dt=0.01, PGA_g=0.20, seed=60 + i)
        a = butterworth_filter(base.accel, 0.01, fc, kind="lowpass")
        regs.append(SeismicRecord(base.time, a * 0.20 / np.max(np.abs(a)),
                                  metadata=RecordMetadata(name=f"SYN{i + 1}_{fc:g}Hz")))
    return regs


def resumen(r: dict) -> str:
    return (f"cr1 n≥3 {r['cr1_n_records_ok']} | cr4 PGA media {r['cr4_mean_pga_g']:.3f} ≥ a_g·S {r['cr4_agS_g']:.3f}: "
            f"{r['cr4_mean_pga_ok']} | cr2 mín(media/Se) = {r['cr2_min_ratio']:.4f} ≥ 0,90: {r['cr2_mean_90pct_ok']} | "
            f"cr3 (recom.) {r['cr3_min_ratio_individual']:.3f} → all_criteria_ok = {r['all_criteria_ok']}")


def escenario(T1: float, regs: list[SeismicRecord], Tt: np.ndarray, Se: np.ndarray) -> None:
    sc = SpectralScaler(Tt, Se, T_low=0.2 * T1, T_high=2.0 * T1)
    sfs = [sc.scale_factor_uniform(r)["SF_clipped"] for r in regs]
    print(f"T1 = {T1} s, rango [{0.2 * T1:.3f}; {2 * T1:.3f}] s")
    print("  Factores por mínimos cuadrados: " + ", ".join(f"{r.metadata.name} {sf:.3f}" for r, sf in zip(regs, sfs)))
    val = EC8Validator(T1=T1, target_T=Tt, target_Se=Se)
    r1 = val.validate(regs, sfs)
    print(f"  1) {resumen(r1)}")
    # El validador publica los cocientes redondeados a 4 decimales: se toma el peor caso del redondeo.
    lam_90 = 0.90 / (r1["cr2_min_ratio"] - 5e-5)
    lam_pga = r1["cr4_agS_g"] / (r1["cr4_mean_pga_g"] - 5e-5)
    lam = math.ceil(max(1.0, lam_90, lam_pga) * 1000) / 1000
    manda = "el 90 % del espectro" if lam_90 >= lam_pga else "la PGA media (condición b)"
    print(f"     λ_90 = 0,90/({r1['cr2_min_ratio']:.4f} − 0,00005) = {lam_90:.4f}; λ_PGA = {r1['cr4_agS_g']:.3f}/"
          f"({r1['cr4_mean_pga_g']:.4f} − 0,00005) = {lam_pga:.4f} → λ = {lam:.3f}, manda {manda}")
    r2 = val.validate(regs, [sf * lam for sf in sfs])
    print(f"  2) {resumen(r2)}")
    if lam_pga > lam_90:
        lam_solo90 = math.ceil(lam_90 * 1000) / 1000
        r12 = val.validate(regs, [sf * lam_solo90 for sf in sfs])
        print(f"     Con λ = {lam_solo90:.3f} (solo el 90 %): cr2 = {r12['cr2_mean_90pct_ok']}, cr4 = {r12['cr4_mean_pga_ok']} "
              f"(PGA media {r12['cr4_mean_pga_g']:.3f} g) → la versión 1.2, que no miraba la PGA, habría aceptado este lote "
              f"{(lam / lam_solo90 - 1) * 100:.1f} % por debajo de lo exigido.")
    print()


def main() -> None:
    Tt = np.linspace(0.0, 4.0, 401)
    Se = spectrum_array(Tt, EC8SpectrumInput(ag_g=0.30, soil_class="B")) / G
    regs = lote()
    print("Objetivo EC8 Tipo 1, terreno B, a_g = 0,30 g → a_g·S = 0,36 g; 7 registros\n")
    for T1 in (0.759, 1.6):
        escenario(T1, regs, Tt, Se)
    print(f"Recomendación del validador con {len(regs)} registros: "
          f"{EC8Validator(T1=0.759, target_T=Tt, target_Se=Se).validate(regs, [1.0] * len(regs))['recommendation']}.")


if __name__ == "__main__":
    main()
