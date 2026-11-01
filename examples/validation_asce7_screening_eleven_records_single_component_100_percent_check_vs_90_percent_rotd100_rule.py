"""Comprobación previa tipo ASCE 7 de 11 registros con `ASCE7Validator`: media de componentes individuales ≥ 100 % del MCE_R frente a la regla del 90 % sobre RotD100.

ASCE 7-16/7-22 (cap. 16, según fuentes secundarias) piden al menos 11 PARES de componentes horizontales y que
la media de los espectros de dirección máxima (RotD100) no baje del 90 % del espectro objetivo en el rango
de periodos de §16.2. `ASCE7Validator` trabaja con UNA componente por registro y exige el 100 % en
[0,2·T1; 2·T1]. Como RotD100 ≥ cualquier componente, pasar su comprobación implica cumplir el 90 %
con RotD100; no pasarla no demuestra lo contrario. Aquí se ve el coste de esa simplificación: el factor
común para llegar al 100 % es 1/0,9 = 1,11 veces el necesario para el 90 %.

Objetivo MCE_R ilustrativo con la forma de ASCE 7 §11.4 (S_MS = 1,5 g, S_M1 = 0,9 g, T_L = 8 s; no es
un emplazamiento real). T1 = 1,0 s. Registros: El Centro 1940 NS, L'Aquila 2009 HW1 y nueve sintéticos
(ruido blanco modulado filtrado paso bajo a 1–8 Hz).

Ejecutar:  python examples/validation_asce7_screening_eleven_records_single_component_100_percent_check_vs_90_percent_rotd100_rule.py
"""
import math
from pathlib import Path

import numpy as np

from groundmotions import ASCE7Validator, RecordMetadata, SeismicRecord, SpectralScaler
from groundmotions.signal_processing import butterworth_filter

DATA = Path(__file__).resolve().parents[1] / "tests" / "data"


def mcer(T: np.ndarray, sms: float, sm1: float, tl: float) -> np.ndarray:
    t0, ts = 0.2 * sm1 / sms, sm1 / sms
    return np.where(T < t0, sms * (0.4 + 0.6 * T / t0),
                    np.where(T <= ts, sms, np.where(T <= tl, sm1 / np.maximum(T, 1e-9), sm1 * tl / np.maximum(T, 1e-9) ** 2)))


def main() -> None:
    T1 = 1.0
    Tt = np.linspace(0.0, 4.0, 401)
    Sm = mcer(Tt, 1.5, 0.9, 8.0)
    print(f"MCE_R: S_MS = 1,5 g, S_M1 = 0,9 g → T_0 = {0.2 * 0.9 / 1.5:.2f} s, T_s = {0.9 / 1.5:.2f} s; T1 = {T1} s, "
          f"rango [{0.2 * T1:.1f}; {2 * T1:.1f}] s")
    regs = [
        SeismicRecord(np.arange(2688) * 0.02, np.load(DATA / "el_centro_accel.npy") / 9.81, metadata=RecordMetadata(name="ElCentro_NS")),
        SeismicRecord(np.arange(2401) * 0.005, np.load(DATA / "laquila_accel.npy") / 9.81, metadata=RecordMetadata(name="LAquila_HW1")),
    ]
    for i, fc in enumerate((1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0)):
        b = SeismicRecord.synthetic(duration=30.0, dt=0.01, PGA_g=0.3, seed=120 + i)
        a = butterworth_filter(b.accel, 0.01, fc, kind="lowpass")
        regs.append(SeismicRecord(b.time, a * 0.3 / np.max(np.abs(a)), metadata=RecordMetadata(name=f"SYN_{fc:g}Hz")))
    sc = SpectralScaler(Tt, Sm, T_low=0.2 * T1, T_high=2.0 * T1, SF_max=5.0)
    sfs = np.array([sc.scale_factor_uniform(r)["SF_clipped"] for r in regs])
    print("Factores por mínimos cuadrados: " + ", ".join(f"{r.metadata.name} {s:.2f}" for r, s in zip(regs, sfs)))

    val = ASCE7Validator(T1=T1, target_T=Tt, target_Sa_mcer=Sm)
    for n in (7, 11):
        r = val.validate(regs[:n], sfs[:n])
        print(f"  {n:2d} registros: n ≥ 11 {r['cr1_n_records_ok']}, mín(media/MCE_R) = {r['cr2_min_ratio']:.3f}, "
              f"≥ 100 % {r['cr2_mean_ge_mcer_ok']}, ≥ 90 % {r['cr2_min_ratio'] >= 0.9} → all_criteria_ok = {r['all_criteria_ok']}")
    r = val.validate(regs, sfs)
    lam100 = math.ceil(1.0 / (r["cr2_min_ratio"] - 5e-5) * 1000) / 1000
    lam90 = math.ceil(0.9 / (r["cr2_min_ratio"] - 5e-5) * 1000) / 1000
    r100 = val.validate(regs, sfs * lam100)
    r90 = val.validate(regs, sfs * lam90)
    print(f"\nFactor común para el 100 % (validador): λ = {lam100:.3f} → mín = {r100['cr2_min_ratio']:.4f}, "
          f"all_criteria_ok = {r100['all_criteria_ok']}")
    print(f"Factor común para el 90 % (regla de la norma, aquí sobre componentes individuales): λ = {lam90:.3f} → "
          f"mín = {r90['cr2_min_ratio']:.4f}; el validador lo rechaza: all_criteria_ok = {r90['all_criteria_ok']}")
    print(f"El 100 % pide {lam100 / lam90:.3f} veces más amplitud que el 90 %. Con RotD100 de pares reales la media sube "
          f"respecto a una componente y el factor necesario baja todavía más; el paquete no calcula RotD100.")
    print(f"Clave 'scope' del resultado: {r['scope']}")


if __name__ == "__main__":
    main()
