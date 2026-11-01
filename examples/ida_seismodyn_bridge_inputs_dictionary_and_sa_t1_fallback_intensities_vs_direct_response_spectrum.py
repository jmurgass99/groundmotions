"""Puente con seismodyn (`integration.seismodyn_bridge`): diccionario de entradas para un IDA y cálculo de respaldo de Sa(T1) comprobado contra el espectro directo.

`build_ida_inputs` empaqueta T1, ξ y, por registro, nombre, factor, Δt y número de muestras (sin las
aceleraciones). `run_ida_via_dynamicsjm` intenta llamar a `seismodyn.services.analysis.run_ida(payload)`;
la firma actual de seismodyn es `run_ida(ShearBuildingInput, record_accel, dt, …)`, así que con seismodyn
instalado esa llamada falla, se registra un aviso y se usa el respaldo; sin seismodyn se usa directamente.
El respaldo NO es un IDA: devuelve la medida de intensidad Sa(T1) de cada registro escalado, calculada con
`ResponseSpectrum`. Aquí se comprueba con una llamada directa a `ResponseSpectrum` y con la linealidad
Sa(T1; SF) = SF·Sa(T1; 1).

Registros: El Centro 1940 NS y L'Aquila 2009 HW1 (tests/data), con los factores 0,5–2,0 de una curva IDA;
T1 = 0,759 s (ficha W00934), ξ = 5 %.

Ejecutar:  python examples/ida_seismodyn_bridge_inputs_dictionary_and_sa_t1_fallback_intensities_vs_direct_response_spectrum.py
"""
import importlib.util
import logging
from pathlib import Path

import numpy as np

from groundmotions import RecordMetadata, ResponseSpectrum, SeismicRecord
from groundmotions.integration.seismodyn_bridge import IDABridgeInput, build_ida_inputs, run_ida_via_dynamicsjm

DATA = Path(__file__).resolve().parents[1] / "tests" / "data"


def main() -> None:
    logging.basicConfig(level=logging.WARNING, format="aviso del puente: %(message)s")
    ec = SeismicRecord(np.arange(2688) * 0.02, np.load(DATA / "el_centro_accel.npy") / 9.81,
                       metadata=RecordMetadata(name="ElCentro_NS"))
    lq = SeismicRecord(np.arange(2401) * 0.005, np.load(DATA / "laquila_accel.npy") / 9.81,
                       metadata=RecordMetadata(name="LAquila_HW1"))
    T1, sfs = 0.759, (0.5, 1.0, 1.5, 2.0)
    regs = [r for r in (ec, lq) for _ in sfs]
    factores = [sf for _ in (ec, lq) for sf in sfs]
    inp = IDABridgeInput(records=regs, SFs=factores, T1=T1, xi=0.05)
    payload = build_ida_inputs(inp)
    print(f"build_ida_inputs: T1 = {payload['T1']} s, ξ = {payload['xi']}, IM = {payload['im_type']}, "
          f"{len(payload['records'])} entradas; la primera: {payload['records'][0]}")
    print(f"seismodyn instalado: {importlib.util.find_spec('seismodyn') is not None}")

    res = run_ida_via_dynamicsjm(inp)
    print(f"run_ida_via_dynamicsjm: used_dynamicsjm = {res.used_dynamicsjm}; extras = {res.extras}\n")
    print(f"  {'registro':<12} {'SF':>4} {'Sa(T1) puente [g]':>17} {'directo [g]':>11} {'SF·Sa(T1; 1)':>12}")
    base = {r.metadata.name: ResponseSpectrum(r, np.array([T1])).Sa[0] for r in (ec, lq)}
    peor = 0.0
    for r, sf, im in zip(regs, factores, res.intensities):
        directo = ResponseSpectrum(r.scale(sf), np.array([T1])).Sa[0]
        lineal = sf * base[r.metadata.name]
        peor = max(peor, abs(im - directo), abs(im - lineal))
        print(f"  {r.metadata.name:<12} {sf:4.1f} {im:17.4f} {directo:11.4f} {lineal:12.4f}")
    print(f"\nMáxima diferencia entre el puente, el cálculo directo y la linealidad: {peor:.1e} g. "
          f"La curva IDA (respuesta frente a IM) la tiene que dar un modelo estructural; el puente solo aporta la IM.")


if __name__ == "__main__":
    main()
