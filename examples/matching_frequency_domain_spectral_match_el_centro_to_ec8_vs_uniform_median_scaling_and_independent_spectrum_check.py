"""Ajuste espectral de El Centro al espectro EC8: ganancia en frecuencia (`matching.spectral_match`) frente al escalado uniforme (`spectral_matching.match_to_target`), con el resultado medido con la solución exacta.

* `matching.spectral_match` — en cada iteración calcula Sa con `ResponseSpectrum` (subpasos hasta T/50) en
  los periodos objetivo, interpola el cociente objetivo/actual en log-frecuencia y lo aplica como ganancia
  a la FFT del acelerograma (con relajación 0,7–0,95). Cambia la forma del espectro; no usa ondículas
  (Hancock et al. 2006 es solo la inspiración).
* `spectral_matching.match_to_target` — multiplica TODO el acelerograma por la mediana de los cocientes:
  un único factor, la forma del espectro no cambia y a partir de la 2.ª iteración el factor es 1.
El resultado se mide con la solución exacta del oscilador para excitación lineal a trozos (discretización
de primer orden de SciPy, muestreada cada T/50 o menos), que no comparte código con el ajuste. Hasta la 1.3.1
el ajuste usaba un Newmark con el Δt del registro y daba «convergido» con un error real del 19,5 %.
Objetivo: EC8 Tipo 1, terreno B, a_g = 0,30 g en 0,1–2,0 s; tolerancia 10 %.

Ejecutar:  python examples/matching_frequency_domain_spectral_match_el_centro_to_ec8_vs_uniform_median_scaling_and_independent_spectrum_check.py
"""
from pathlib import Path

import numpy as np
from scipy.signal import cont2discrete, lfilter

from groundmotions.cross_correlation import cross_correlate
from groundmotions.intensity_measures import arias_intensity
from groundmotions.matching import spectral_match
from groundmotions.spectra_ec8 import EC8SpectrumInput, spectrum_array
from groundmotions.spectral_matching import SpectralMatchInput, match_to_target

DATA = Path(__file__).resolve().parents[1] / "tests" / "data"
G = 9.80665


def sa_exacta(x: np.ndarray, dt: float, T: np.ndarray, xi: float = 0.05) -> np.ndarray:
    """Pseudo-aceleración exacta para aceleración del suelo lineal entre muestras."""
    out = []
    t = np.arange(x.size) * dt
    for Ti in T:
        n = int(np.ceil(50 * dt / Ti))
        a = np.interp(np.arange((x.size - 1) * n + 1) * dt / n, t, x)
        w = 2 * np.pi / Ti
        num, den, _ = cont2discrete(([1.0], [1.0, 2 * xi * w, w * w]), dt / n, method="foh")
        out.append(w * w * np.max(np.abs(lfilter(num.ravel(), den, a))))
    return np.array(out)


def main() -> None:
    a = np.load(DATA / "el_centro_accel.npy") / 9.81
    dt = 0.02
    T = np.array([0.1, 0.15, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5, 2.0])
    tgt = spectrum_array(T, EC8SpectrumInput(ag_g=0.30, soil_class="B")) / G

    sa0 = sa_exacta(a, dt, T)
    out = spectral_match(a, dt, T, tgt, damping=0.05, max_iter=10, tol=0.10)
    am = out.matched_accel
    sa_m = sa_exacta(am, dt, T)
    u = match_to_target(SpectralMatchInput(accelerogram=a, dt_s=dt, periods=T, target_Sa=tgt, max_iterations=5,
                                           tolerance_rel=0.10))
    sa_u = sa_exacta(u.scaled_accelerogram, dt, T)

    sa_motor = out.achieved_sa
    print("El Centro NS → EC8 Tipo 1 B, a_g = 0,30 g. Sa [g] con la solución exacta (independiente del ajuste) y,")
    print("para el registro ajustado, también la Sa que declara el propio ajuste:")
    print(f"  {'T [s]':>5} {'objetivo':>8} {'original':>8} {'ajuste FFT':>10} {'error':>7} {'su motor':>8} "
          f"{'uniforme':>8} {'error':>7}")
    for i, x in enumerate(T):
        print(f"  {x:5.2f} {tgt[i]:8.3f} {sa0[i]:8.3f} {sa_m[i]:10.3f} {(sa_m[i] / tgt[i] - 1) * 100:+6.1f}% "
              f"{sa_motor[i]:8.3f} {sa_u[i]:8.3f} {(sa_u[i] / tgt[i] - 1) * 100:+6.1f}%")
    e_m = np.max(np.abs(sa_m / tgt - 1))
    e_u = np.max(np.abs(sa_u / tgt - 1))
    k = int(np.argmax(np.abs(sa_m / tgt - 1)))
    print(f"\nspectral_match: {out.iterations} iteraciones, converged = {out.converged}, error máx. según su motor "
          f"{out.max_misfit * 100:.1f} %; historia {[round(m * 100, 1) for m in out.misfit_history]} %")
    print(f"  error máx. medido con la solución exacta: {e_m * 100:.1f} % en T = {T[k]} s, donde su motor da "
          f"{sa_motor[k]:.3f} g y la exacta {sa_m[k]:.3f} g; diferencia máx. entre ambas "
          f"{np.max(np.abs(sa_motor / sa_m - 1)) * 100:.2f} %")
    print(f"match_to_target: factor {u.scale_factor:.4f} en {u.iterations} iteraciones, converged = {u.converged}, "
          f"error máx. {u.max_error * 100:.1f} % (su motor) / {e_u * 100:.1f} % (exacta)")
    print(f"  un único factor: Sa_uniforme/Sa_original = {np.min(sa_u / sa0):.4f}–{np.max(sa_u / sa0):.4f} en todos los periodos")

    ia0 = arias_intensity(a, dt)
    print(f"\nEfecto en el registro: PGA {np.max(np.abs(a)):.3f} → {np.max(np.abs(am)):.3f} g (FFT) y "
          f"{np.max(np.abs(u.scaled_accelerogram)):.3f} g (uniforme); Arias {ia0:.3f} → {arias_intensity(am, dt):.3f} m/s (FFT)")
    cc = cross_correlate(a, am, dt)
    print(f"Correlación original–ajustado (FFT): {cc.max_corr:.3f} con retardo {cc.lag_samples} muestras: la fase se conserva "
          f"(la ganancia es real y positiva) y la forma de onda cambia poco.")
    mejor = "el ajuste en frecuencia" if e_m < e_u else "el escalado uniforme"
    print(f"Con el mismo objetivo y tolerancia, {mejor} queda más cerca ({min(e_m, e_u) * 100:.1f} % frente a "
          f"{max(e_m, e_u) * 100:.1f} %).")


if __name__ == "__main__":
    main()
