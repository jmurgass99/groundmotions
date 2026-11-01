"""Espectro de respuesta de El Centro 1940 NS con dos motores del paquete frente a la solución exacta para excitación lineal a trozos, y el ancla de la ficha W00021: S_d(0,444 s) = 3,79 cm.

Motores del paquete:
  * `ResponseSpectrum` — Newmark de aceleración lineal (β = 1/6) con el paso subdividido hasta T/50 y la
    aceleración del suelo interpolada linealmente; Sa = ω²·S_d en g.
  * `services.build_response_spectrum` — Newmark de aceleración media (β = 1/4) con el Δt del registro;
    devuelve PSa = ω²·S_d y la aceleración total máxima en m/s².
Referencia escrita en este script: la recurrencia exacta de Nigam y Jennings para excitación lineal entre
muestras (coeficientes A, B, C, D, A', B', C', D'; Chopra, *Dynamics of Structures*, §5.2, localizador sin
contrastar) en una malla de T/50. Con Δt = 0,02 s el β = 1/6 sin subpasos diverge para T < 0,036 s; el espectro debe tender a la PGA
(0,349 g, ficha W00010) cuando T → 0. La ficha W00021 da S_d(T = 0,444 s, ξ = 5 %) = 3,79 cm.

Ejecutar:  python examples/spectra_el_centro_response_spectrum_linear_acceleration_substeps_vs_exact_piecewise_linear_and_w00021_379cm.py
"""
import math
from pathlib import Path

import numpy as np

from groundmotions import ResponseSpectrum, SeismicRecord
from groundmotions.services.spectrum import ResponseSpectrumInput, build_response_spectrum

DATA = Path(__file__).resolve().parents[1] / "tests" / "data"
G = 9.81


def exacto_umax(ag: np.ndarray, dt: float, T: float, xi: float) -> float:
    """|u|máx exacto para a_g lineal a trozos (Nigam y Jennings), malla h ≤ T/50, masa unidad, a_g en m/s²."""
    n = max(1, math.ceil(dt / (T / 50)))
    h = dt / n
    t = np.arange(ag.size) * dt
    p = -np.interp(np.arange(0.0, t[-1] + h / 2, h), t, ag)
    w = 2 * math.pi / T
    k, s1 = w * w, math.sqrt(1 - xi * xi)
    wd = w * s1
    e, s, c = math.exp(-xi * w * h), math.sin(wd * h), math.cos(wd * h)
    A, B = e * (xi / s1 * s + c), e * s / wd
    C = (2 * xi / (w * h) + e * (((1 - 2 * xi * xi) / (wd * h) - xi / s1) * s - (1 + 2 * xi / (w * h)) * c)) / k
    D = (1 - 2 * xi / (w * h) + e * ((2 * xi * xi - 1) / (wd * h) * s + 2 * xi / (w * h) * c)) / k
    A1, B1 = -e * w / s1 * s, e * (c - xi / s1 * s)
    C1 = (-1 / h + e * ((w / s1 + xi / (h * s1)) * s + c / h)) / k
    D1 = (1 - e * (xi / s1 * s + c)) / (k * h)
    u = v = um = 0.0
    for i in range(p.size - 1):
        u, v = A * u + B * v + C * p[i] + D * p[i + 1], A1 * u + B1 * v + C1 * p[i] + D1 * p[i + 1]
        um = max(um, abs(u))
    return um


def main() -> None:
    ag = np.load(DATA / "el_centro_accel.npy")
    dt = 0.02
    rec = SeismicRecord(np.arange(ag.size) * dt, ag / G)
    T = np.array([0.0, 0.01, 0.02, 0.03, 0.05, 0.1, 0.2, 0.3, 0.444, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0])
    rs = ResponseSpectrum(rec, T, xi=0.05)
    Tp = T[T > 0]
    bb = build_response_spectrum(ResponseSpectrumInput(tuple(ag), dt, tuple(Tp), 0.05))
    psa_bb = np.concatenate([[np.nan], np.asarray(bb.PSa) / G])
    ex = np.array([rec.PGA()] + [(2 * math.pi / x) ** 2 * exacto_umax(ag, dt, x, 0.05) / G for x in Tp])

    print(f"El Centro NS: {ag.size} muestras × {dt} s, PGA = {rec.PGA():.4f} g, ξ = 5 %")
    print(f"  {'T [s]':>6} {'Sa exacta':>9} {'Sa β=1/6+subp.':>14} {'error':>7} {'PSa β=1/4 Δt':>12} {'error':>7} "
          f"{'S_d [cm]':>8} {'Sv=ωSd':>8}")
    for i, x in enumerate(T):
        e1 = (rs.Sa[i] / ex[i] - 1) * 100
        e2 = "—" if i == 0 else f"{(psa_bb[i] / ex[i] - 1) * 100:+6.2f}%"
        b = "—" if i == 0 else f"{psa_bb[i]:.4f}"
        sv = 0.0 if x == 0 else rs.Sd[i] * 2 * math.pi / x * 100
        print(f"  {x:6.3f} {ex[i]:9.4f} {rs.Sa[i]:14.4f} {e1:+6.2f}% {b:>12} {e2:>7} {rs.Sd[i] * 100:8.3f} {sv:8.2f}")
    err1 = np.max(np.abs(rs.Sa / ex - 1))
    err2 = np.nanmax(np.abs(psa_bb[1:] / ex[1:] - 1))
    i2 = int(np.nanargmax(np.abs(psa_bb[1:] / ex[1:] - 1))) + 1
    print(f"\nMáxima diferencia con la solución exacta: β = 1/6 con subpasos {err1 * 100:.2f} %; "
          f"β = 1/4 con el Δt del registro {err2 * 100:.1f} % (en T = {T[i2]} s, solo {T[i2] / dt:.1f} pasos por periodo).")
    i444 = list(T).index(0.444)
    sd_bb = float(bb.Sd[list(Tp).index(0.444)]) * 100
    print(f"Ficha W00021, S_d(0,444 s) = 3,79 cm: β = 1/6 + subpasos {rs.Sd[i444] * 100:.3f} cm, "
          f"exacta {ex[i444] * G / (2 * math.pi / 0.444) ** 2 * 100:.3f} cm, β = 1/4 con Δt = 0,02 s {sd_bb:.3f} cm.")
    igual = "=" if rs.Sa[0] == rec.PGA() else "≠"
    print(f"Sa(T = 0) = {rs.Sa[0]:.4f} g {igual} PGA; Sa(0,01 s) = {rs.Sa[1]:.4f} g "
          f"({(rs.Sa[1] / rec.PGA() - 1) * 100:+.2f} % de la PGA).")
    k = int(np.argmax(rs.Sa))
    s025 = ResponseSpectrum(rec, np.array([0.25])).Sa[0]
    print(f"Máximo de esta malla de periodos: Sa = {rs.Sa[k]:.3f} g en T = {T[k]} s (amplificación "
          f"{rs.Sa[k] / rec.PGA():.2f} sobre la PGA); entre los periodos tabulados hay picos estrechos: "
          f"Sa(0,25 s) = {s025:.3f} g.")


if __name__ == "__main__":
    main()
