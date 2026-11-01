"""Filtro Butterworth de fase cero (`filtfilt`): ganancia en la frecuencia de corte comprobada con senos, y efecto de paso bajo, alto y banda sobre El Centro.

Un Butterworth de orden n tiene |H(f)|² = 1/(1 + (f/f_c)^(2n)). `butterworth_filter` usa `filtfilt`
(ida y vuelta), así que la ganancia efectiva es |H|²: 1/2 en f_c y, con n = 4, 1/(1 + 2⁸) = 1/257 en 2·f_c
para el paso bajo. Se comprueba con senos estacionarios y se mide que no hay desfase (correlación cruzada
con retardo 0). Después se filtra El Centro 1940 NS (Δt = 0,02 s, Nyquist 25 Hz) y se mide el efecto en
la PGA y en el espectro de respuesta: el paso bajo de 5 Hz recorta la PGA y Sa en periodos cortos; el paso
alto de 0,5 Hz, Sa en periodos largos; el paso banda 0,1–20 Hz actúa en los dos extremos del rango.

Ejecutar:  python examples/processing_butterworth_zero_phase_filter_gain_at_cutoff_and_el_centro_bandpass_lowpass_highpass_spectra.py
"""
from pathlib import Path

import numpy as np

from groundmotions import ResponseSpectrum, SeismicRecord
from groundmotions.cross_correlation import cross_correlate
from groundmotions.signal_processing import butterworth_filter

DATA = Path(__file__).resolve().parents[1] / "tests" / "data"
G = 9.81


def ganancia(f: float, fc: float, dt: float, kind: str) -> float:
    """Amplitud de salida/entrada de un seno de 20 s (se miden los 10 s centrales, sin transitorios)."""
    t = np.arange(0.0, 20.0, dt)
    x = np.sin(2 * np.pi * f * t)
    y = butterworth_filter(x, dt, fc, order=4, kind=kind)
    sl = slice(t.size // 4, 3 * t.size // 4)
    return float(np.max(np.abs(y[sl])) / np.max(np.abs(x[sl])))


def main() -> None:
    dt, fc, n = 0.005, 5.0, 4
    print(f"Paso bajo y paso alto Butterworth n = {n}, f_c = {fc} Hz, filtfilt (ganancia = |H|²), Δt = {dt} s")
    print(f"  {'f [Hz]':>6} {'paso bajo':>10} {'teórica':>9} {'paso alto':>10} {'teórica':>9}")
    for f in (1.0, 2.5, 5.0, 10.0):
        r = f / fc
        lp_t = 1 / (1 + r ** (2 * n))
        hp_t = 1 / (1 + r ** (-2 * n))
        print(f"  {f:6.1f} {ganancia(f, fc, dt, 'lowpass'):10.4f} {lp_t:9.4f} {ganancia(f, fc, dt, 'highpass'):10.4f} {hp_t:9.4f}")

    a = np.load(DATA / "el_centro_accel.npy") / G
    dte = 0.02
    rec = SeismicRecord(np.arange(a.size) * dte, a)
    T = np.array([0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 4.0])
    sa0 = ResponseSpectrum(rec, T).Sa
    filtros = {
        "paso bajo 5 Hz": butterworth_filter(a, dte, 5.0, kind="lowpass"),
        "paso alto 0,5 Hz": butterworth_filter(a, dte, 0.5, kind="highpass"),
        "paso banda 0,1–20 Hz": butterworth_filter(a, dte, (0.1, 20.0), kind="bandpass"),
    }
    print(f"\nEl Centro NS (PGA {rec.PGA():.4f} g). Sa filtrado / Sa original, ξ = 5 %:")
    print(f"  {'filtro':<22} {'PGA [g]':>8} {'lag':>4}  " + " ".join(f"{x:>6g}" for x in T))
    for nombre, af in filtros.items():
        sa = ResponseSpectrum(SeismicRecord(rec.time, af), T).Sa
        cc = cross_correlate(a, af, dte)
        print(f"  {nombre:<22} {np.max(np.abs(af)):8.4f} {cc.lag_samples:4d}  " + " ".join(f"{x:6.3f}" for x in sa / sa0))
    print(f"  (lag = retardo de máxima correlación con el original, en muestras: 0 = sin desfase)")
    sa_lp = ResponseSpectrum(SeismicRecord(rec.time, filtros["paso bajo 5 Hz"]), T).Sa / sa0
    sa_hp = ResponseSpectrum(SeismicRecord(rec.time, filtros["paso alto 0,5 Hz"]), T).Sa / sa0
    print(f"\nEl paso bajo de 5 Hz (T < 0,2 s) quita {(1 - sa_lp[0]) * 100:.0f} % de Sa en 0,05 s y "
          f"{(1 - sa_lp[-1]) * 100:.1f} % en 4 s; el paso alto de 0,5 Hz (T > 2 s) quita {(1 - sa_hp[-1]) * 100:.0f} % en 4 s "
          f"y {(1 - sa_hp[1]) * 100:.1f} % en 0,1 s.")


if __name__ == "__main__":
    main()
