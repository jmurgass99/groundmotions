"""Pulso de velocidad de campo cercano de Mavroeidis y Papageorgiou (2003): velocidad máxima, aceleración analítica y periodo del pico espectral frente al periodo del pulso.

v(t) = (V_p/2)·[1 + cos(2πf_p(t − t₀)/γ)]·cos(2πf_p(t − t₀) + ν) para |t − t₀| ≤ γ/(2f_p), y 0 fuera.
Con ν = 0 el máximo es exactamente V_p en t₀ y el pulso dura γ/f_p. `mavroeidis_papageorgiou_pulse`
devuelve v(t) y a(t) = dv/dt por diferencias (`np.gradient`); aquí la aceleración se compara con la
derivada analítica y el desplazamiento se integra por trapecios. Después se calcula el espectro de
respuesta (`ResponseSpectrum`, ξ = 5 %) del pulso como acelerograma y se localiza el pico de la
pseudo-velocidad: para pulsos de este tipo cae cerca del periodo del pulso T_p = 1/f_p, que es lo que
hace peligrosos los registros con directividad para estructuras de periodo próximo a T_p.

Parámetros: V_p = 1,0 m/s, f_p = 0,5 Hz (T_p = 2 s), γ = 2 y 1,5, ν = 0 y π/2, Δt = 0,01 s.

Ejecutar:  python examples/processing_near_fault_velocity_pulse_mavroeidis_papageorgiou_peak_velocity_pga_and_spectral_peak_vs_pulse_period.py
"""
import math

import numpy as np

from groundmotions import ResponseSpectrum, SeismicRecord
from groundmotions.near_fault_pulses import PulseInput, mavroeidis_papageorgiou_pulse

G = 9.81


def a_analitica(t: np.ndarray, Vp: float, fp: float, gam: float, nu: float, t0: float) -> np.ndarray:
    tau = t - t0
    w = 2 * math.pi * fp
    env = 1 + np.cos(w * tau / gam)
    d_env = -(w / gam) * np.sin(w * tau / gam)
    a = (Vp / 2) * (d_env * np.cos(w * tau + nu) - env * w * np.sin(w * tau + nu))
    return np.where(np.abs(tau) <= gam / (2 * fp), a, 0.0)


def main() -> None:
    Vp, fp, dt = 1.0, 0.5, 0.01
    T = np.round(np.arange(0.2, 6.01, 0.1), 2)
    trapz = getattr(np, "trapezoid", None) or getattr(np, "trapz")
    print(f"Pulso M&P: V_p = {Vp} m/s, f_p = {fp} Hz (T_p = {1 / fp:.1f} s), Δt = {dt} s, ξ = 5 %\n")
    print(f"  {'γ':>4} {'ν':>6} {'PGV [m/s]':>9} {'dura [s]':>8} {'PGA paq. [g]':>12} {'PGA anal. [g]':>13} "
          f"{'PGD [m]':>7} {'d_fin [m]':>9} {'T(PSV máx) [s]':>14} {'/T_p':>5} {'PSV máx [m/s]':>13}")
    dif_pga, rel_tp = [], []
    for gam, nu in ((2.0, 0.0), (1.5, 0.0), (2.0, math.pi / 2)):
        p = mavroeidis_papageorgiou_pulse(PulseInput(Vp_m_per_s=Vp, fp_Hz=fp, n_cycles=gam, phase_rad=nu,
                                                     duration_s=12.0, dt_s=dt))
        t, v, a = p.t_s, p.velocity_m_per_s, p.acceleration_m_per_s2
        t0 = 12.0 / 2
        fino = np.linspace(t0 - gam / (2 * fp), t0 + gam / (2 * fp), 20001)
        pga_an = float(np.max(np.abs(a_analitica(fino, Vp, fp, gam, nu, t0))))
        d = np.concatenate([[0.0], np.cumsum(0.5 * (v[1:] + v[:-1])) * dt])
        dura = float(np.ptp(t[np.abs(v) > 0]))
        rs = ResponseSpectrum(SeismicRecord(t, a / G), T)
        psv = rs.Sd * 2 * np.pi / T
        i = int(np.argmax(psv))
        dif_pga.append(abs(np.max(np.abs(a)) / pga_an - 1))
        rel_tp.append(T[i] * fp)
        print(f"  {gam:4.1f} {nu:6.3f} {np.max(np.abs(v)):9.4f} {dura:8.2f} {np.max(np.abs(a)) / G:12.4f} {pga_an / G:13.4f} "
              f"{np.max(np.abs(d)):7.3f} {d[-1]:9.3f} {T[i]:14.1f} {T[i] * fp:5.2f} {psv[i]:13.3f}")
    print(f"\nCon ν = 0 la velocidad máxima es V_p y el pulso dura γ/f_p (4 s con γ = 2, 3 s con γ = 1,5; la columna "
          f"mide entre la primera y la última muestra no nula). La PGA por diferencias centradas difiere de la "
          f"analítica como mucho un {max(dif_pga) * 100:.2f} %. El pico de PSV cae entre {min(rel_tp):.2f}·T_p y "
          f"{max(rel_tp):.2f}·T_p.")
    p = mavroeidis_papageorgiou_pulse(PulseInput(Vp_m_per_s=Vp, fp_Hz=fp, n_cycles=2.0, dt_s=dt, duration_s=12.0))
    area = float(trapz(p.acceleration_m_per_s2, dx=dt))
    print(f"∫a dt = {area:+.2e} m/s (la velocidad empieza y acaba en 0): el pulso no deja velocidad residual.")


if __name__ == "__main__":
    main()
