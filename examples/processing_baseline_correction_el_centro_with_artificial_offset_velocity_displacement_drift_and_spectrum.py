"""Corrección de línea base sobre El Centro 1940 NS con un desplazamiento artificial de 0,002 g: deriva de velocidad y desplazamiento, y efecto en el espectro.

Una constante a₀ en la aceleración produce una deriva v = a₀·t y d = a₀·t²/2. Con a₀ = 0,002 g = 0,0196 m/s²
y 53,74 s de registro, a mano: v(fin) = 1,054 m/s y d(fin) = 28,3 m sobre lo que dé el registro original.
Se aplican las dos correcciones del paquete:
  * `baseline_correction.park_otsuka` — quita la media, ajusta una recta a la cola de la velocidad
    (desde el 60 % del registro) y resta su pendiente a la aceleración;
  * `signal_processing.baseline_correction` — ajusta un polinomio de grado 1 o 2 a la velocidad de todo el
    registro y resta su derivada a la aceleración.
Ninguna anula la velocidad final ni el desplazamiento, y lo que se ve aquí lo dice. El espectro de
respuesta en 0,2–2 s apenas cambia (es la corrección de muy baja frecuencia). La atribución «Park-Otsuka»
del nombre de la función no se ha podido contrastar con una publicación.

Ejecutar:  python examples/processing_baseline_correction_el_centro_with_artificial_offset_velocity_displacement_drift_and_spectrum.py
"""
from pathlib import Path

import numpy as np

from groundmotions import ResponseSpectrum, SeismicRecord
from groundmotions.baseline_correction import park_otsuka
from groundmotions.signal_processing import baseline_correction

DATA = Path(__file__).resolve().parents[1] / "tests" / "data"
G = 9.81


def integra(a: np.ndarray, dt: float) -> tuple[np.ndarray, np.ndarray]:
    """Velocidad y desplazamiento por trapecios (independiente del paquete)."""
    v = np.concatenate([[0.0], np.cumsum(0.5 * (a[1:] + a[:-1])) * dt])
    d = np.concatenate([[0.0], np.cumsum(0.5 * (v[1:] + v[:-1])) * dt])
    return v, d


def main() -> None:
    a0 = np.load(DATA / "el_centro_accel.npy")
    dt = 0.02
    dur = (a0.size - 1) * dt
    off = 0.002 * G
    print(f"El Centro NS, {dur:.2f} s; error de línea base simulado a₀ = 0,002 g = {off:.4f} m/s²")
    print(f"  deriva a mano: Δv = a₀·T = {off * dur:.3f} m/s, Δd = a₀·T²/2 = {off * dur ** 2 / 2:.1f} m\n")
    a_off = a0 + off

    casos = {"original": a0, "con a₀": a_off}
    casos["park_otsuka(a₀)"] = np.asarray(park_otsuka(list(a_off), dt).acc_corr)
    casos["baseline_correction grado 1"] = baseline_correction(a_off, dt, polynomial_order=1)
    casos["baseline_correction grado 2"] = baseline_correction(a_off, dt, polynomial_order=2)

    T = np.array([0.2, 0.5, 1.0, 2.0, 4.0])
    sa_ref = ResponseSpectrum(SeismicRecord(np.arange(a0.size) * dt, a0 / G), T).Sa
    print(f"  {'señal':<30} {'PGA [g]':>8} {'v_fin [cm/s]':>12} {'d_fin [cm]':>10} {'PGV [cm/s]':>10} {'PGD [cm]':>9}  "
          f"Sa/Sa_orig en T = {', '.join(f'{x:g}' for x in T)} s")
    res = {}
    for nombre, a in casos.items():
        v, d = integra(a, dt)
        sa = ResponseSpectrum(SeismicRecord(np.arange(a.size) * dt, a / G), T).Sa
        res[nombre] = (v[-1], d[-1])
        print(f"  {nombre:<30} {np.max(np.abs(a)) / G:8.4f} {v[-1] * 100:12.2f} {d[-1] * 100:10.1f} "
              f"{np.max(np.abs(v)) * 100:10.1f} {np.max(np.abs(d)) * 100:9.1f}  "
              f"{', '.join(f'{x:.3f}' for x in sa / sa_ref)}")

    dv = res["con a₀"][0] - res["original"][0]
    print(f"\nDeriva medida que introduce a₀: Δv = {dv:.3f} m/s (a mano {off * dur:.3f}); "
          f"Δd = {res['con a₀'][1] - res['original'][1]:.1f} m (a mano {off * dur ** 2 / 2:.1f}).")
    mejor = min(list(casos)[2:], key=lambda k: abs(res[k][1]))
    corregidas = list(casos)[2:]
    v_min = min(abs(res[k][0]) for k in corregidas)
    print(f"Menor desplazamiento final tras corregir: {mejor} ({res[mejor][1] * 100:.1f} cm); el registro original "
          f"ya acaba en {res['original'][1] * 100:.0f} cm, así que ninguna da un desplazamiento físico.")
    print(f"La menor velocidad final corregida es {v_min * 100:.2f} cm/s, no 0: park_otsuka la deja en la ordenada "
          f"de la recta ajustada a la cola y el ajuste global de grado 1-2 deja el residuo del ajuste.")
    pc = park_otsuka(list(a_off), dt)
    print(f"park_otsuka también devuelve v y d integradas: v_fin = {pc.vel_corr[-1] * 100:.2f} cm/s, "
          f"d_fin = {pc.disp_corr[-1] * 100:.1f} cm; deriva antes de corregir: v = {pc.drift_v_initial * 100:.2f} cm/s, "
          f"d = {pc.drift_d_initial * 100:.1f} cm (tras quitar la media).")


if __name__ == "__main__":
    main()
