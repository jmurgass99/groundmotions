"""Detección de registros duplicados por correlación cruzada: copias de El Centro desplazadas, escaladas, invertidas y remuestreadas frente a registros distintos.

En una base de registros es habitual tener el mismo acelerograma dos veces: con otro factor de escala, con
el signo cambiado (otra orientación), con un retraso de disparo o remuestreado. Se construye un lote con El
Centro 1940 NS (Δt = 0,02 s) y cinco variantes conocidas, más el registro de L'Aquila del HW1 y un ruido
blanco (`SeismicRecord.synthetic`). El paquete tiene dos funciones:
  * `cross_correlation.cross_correlate(a, b, dt)` — correlación normalizada y RETARDO (mismo Δt);
  * `analysis.cross_correlate(rec_a, rec_b)` — coeficiente 0–1; si los Δt difieren interpola al más fino;
y `analysis.find_duplicates(lote, umbral)`. Se comprueba que el retardo de la copia desplazada 1,00 s es
exactamente 50 muestras y que solo las variantes de El Centro superan el umbral de 0,95.

Ejecutar:  python examples/processing_cross_correlation_duplicate_detection_shifted_scaled_inverted_resampled_copies_of_el_centro.py
"""
from pathlib import Path

import numpy as np

from groundmotions import RecordMetadata, SeismicRecord
from groundmotions.analysis import cross_correlate as coef, find_duplicates
from groundmotions.cross_correlation import cross_correlate

DATA = Path(__file__).resolve().parents[1] / "tests" / "data"


def main() -> None:
    a = np.load(DATA / "el_centro_accel.npy") / 9.81
    dt = 0.02
    t = np.arange(a.size) * dt

    def rec(nombre, x, paso=dt):
        return SeismicRecord(np.arange(x.size) * paso, x, metadata=RecordMetadata(name=nombre))

    lag_s = 1.0
    k = int(round(lag_s / dt))
    t_fino = np.arange(0.0, t[-1] + 1e-9, 0.01)
    lq = np.load(DATA / "laquila_accel.npy") / 9.81
    lote = [
        rec("ElCentro", a),
        rec("ElCentro+1s", np.concatenate([np.zeros(k), a[:-k]])),
        rec("ElCentro×1.5", 1.5 * a),
        rec("ElCentro×(-1)", -a),
        rec("ElCentro_dt0.01", np.interp(t_fino, t, a), 0.01),
        rec("ElCentro_0-25s", a[: int(25 / dt)]),
        rec("LAquila_HW1", lq, 0.005),
        SeismicRecord.synthetic(duration=40.0, dt=0.02, PGA_g=0.3, seed=11,
                                metadata=RecordMetadata(name="ruido_blanco")),
    ]
    print("Correlación de cada registro con El Centro:")
    print(f"  {'registro':<17} {'Δt [s]':>6} {'n':>5} {'coef. (analysis)':>16} {'r con signo':>11} {'retardo':>8}")
    for r in lote:
        c = coef(lote[0], r)
        if abs(r.dt - dt) < 1e-12:
            cc = cross_correlate(a, r.accel, dt)
            con_signo, retardo = f"{cc.max_corr:+.4f}", f"{cc.lag_seconds:+.2f} s"
        else:
            con_signo, retardo = "(otro Δt)", "—"
        print(f"  {r.metadata.name:<17} {r.dt:6.3f} {r.accel.size:5d} {c:16.4f} {con_signo:>11} {retardo:>8}")

    cc = cross_correlate(a, lote[1].accel, dt)
    print(f"\nRetardo recuperado de la copia desplazada: {cc.lag_samples} muestras = {cc.lag_seconds:.2f} s "
          f"(introducido: {k} muestras = {lag_s:.2f} s). El signo del retardo es el de numpy.correlate(a, b).")
    dups = find_duplicates(lote, threshold=0.95)
    nombres = {(lote[i].metadata.name, lote[j].metadata.name) for i, j, _ in dups}
    print(f"find_duplicates(umbral 0,95): {len(dups)} pares")
    for i, j, c in dups:
        print(f"  {lote[i].metadata.name:<17} ~ {lote[j].metadata.name:<17} {c:.4f}")
    fuera = [r.metadata.name for r in lote if not any(r.metadata.name in p for p in nombres)]
    print(f"Sin pareja por encima del umbral: {', '.join(fuera)}")


if __name__ == "__main__":
    main()
