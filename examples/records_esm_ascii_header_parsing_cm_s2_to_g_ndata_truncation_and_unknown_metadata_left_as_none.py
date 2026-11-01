"""Lectura de un fichero ASCII con cabecera ESM («CLAVE: valor»): cm/s² → g, truncado a NDATA y metadatos ausentes como None.

La forma de onda es el registro de L'Aquila 2009 del ejercicio HW1 que trae el repositorio
(`tests/data/laquila_accel.npy`: Δt = 0,005 s, 2401 muestras, 12 s, PGA ≈ 2,54 m/s² ≈ 0,26 g). No se
conoce su estación ni su componente, así que la cabecera solo declara el evento (Mw 6,3, falla normal)
y deja vacías distancias y vs30. La cabecera usa las claves que lee `parse_esm` (EVENT_NAME,
MAGNITUDE_W, SAMPLING_INTERVAL_S, NDATA, UNITS…); NO es un fichero descargado de esm-db.eu y esas
claves no se han contrastado con una descarga real.

Se comprueba: conversión cm/s² → g (÷ 980,665), que NDATA corta los datos sobrantes, que Mw y el
mecanismo se leen, que lo ausente queda None (hasta la 1.2: Mw = 0, vs30 = 0 y Rjb = distancia
epicentral) y que la distancia epicentral NO se usa como Rjb.

Ejecutar:  python examples/records_esm_ascii_header_parsing_cm_s2_to_g_ndata_truncation_and_unknown_metadata_left_as_none.py
"""
import json
import os
from pathlib import Path

import numpy as np

from groundmotions.filter import RecordFilter
from groundmotions.parsers import parse_esm

DATA = Path(__file__).resolve().parents[1] / "tests" / "data"
OUT = Path(os.environ.get("JM_EXAMPLES_OUT_DIR", Path(__file__).resolve().parent / "out"))


def escribe_esm(path: Path, a_cms2: np.ndarray, dt: float, extra: dict[str, str], unidades: str) -> None:
    cab = {
        "EVENT_NAME": "LAQUILA_2009_HW1",
        "EVENT_DATE_YYYYMMDD": "20090406",
        "MAGNITUDE_W": "6.3",
        "FOCAL_MECHANISM": "NF",
        "NETWORK": "HW1",
        "STATION_CODE": "",
        "EPICENTRAL_DISTANCE_KM": "",
        "JOYNER_BOORE_DISTANCE_KM": "",
        "RUPTURE_DISTANCE_KM": "",
        "VS30_M/S": "",
        "SAMPLING_INTERVAL_S": f"{dt:.6f}",
        "NDATA": str(a_cms2.size),
        "UNITS": unidades,
    }
    cab.update(extra)
    lineas = [f"{k}: {v}" for k, v in cab.items()]
    # 5 valores de más al final: NDATA debe cortarlos.
    datos = np.concatenate([a_cms2, np.full(5, 9999.0)])
    lineas += [f"{v:.6e}" for v in datos]
    path.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    meta = json.loads((DATA / "time_histories_meta.json").read_text(encoding="utf-8"))["laquila"]
    a_ms2 = np.load(DATA / "laquila_accel.npy")
    dt = float(meta["dt"])
    pga_mano = float(np.max(np.abs(a_ms2))) * 100.0 / 980.665
    print(f"L'Aquila HW1: {a_ms2.size} muestras × {dt} s, PGA = {np.max(np.abs(a_ms2)):.4f} m/s² "
          f"= {np.max(np.abs(a_ms2)) * 100:.2f} cm/s² → a mano {pga_mano:.5f} g")

    p = OUT / "laquila_hw1_esm_like.asc"
    escribe_esm(p, a_ms2 * 100.0, dt, {}, "cm/s^2")
    r = parse_esm(p)
    m = r.metadata
    print(f"\nFichero ESM (cm/s^2, NDATA = {a_ms2.size} y 5 valores sobrantes de 9999):")
    print(f"  muestras leídas = {r.accel.size} (NDATA corta los sobrantes: {'sí' if r.accel.size == a_ms2.size else 'NO'}), "
          f"Δt = {r.dt:.4f} s, duración = {r.duration:.2f} s")
    print(f"  PGA = {r.PGA():.5f} g (a mano {pga_mano:.5f} g, diferencia {abs(r.PGA() - pga_mano):.1e} g)")
    print(f"  evento = '{m.event}', estación = '{m.station}', Mw = {m.Mw}, mecanismo = {m.faulting}")
    print(f"  Rjb = {m.Rjb}, Rrup = {m.Rrup}, vs30 = {m.vs30}  → desconocidos, no 0")

    f = RecordFilter(Mw_min=6.0, Mw_max=7.0, Rjb_min=0.0, Rjb_max=30.0, vs30_min=360.0, vs30_max=800.0)
    print(f"  RecordFilter(Mw 6–7, Rjb 0–30 km, vs30 360–800 m/s): pasa = {f.matches(m)}, "
          f"sin comprobar por falta de dato = {f.unknown_criteria(m)}")

    p2 = OUT / "laquila_hw1_esm_like_epicentral.asc"
    escribe_esm(p2, a_ms2, dt, {"EPICENTRAL_DISTANCE_KM": "5.0", "VS30_M/S": "550"}, "m/s^2")
    m2 = parse_esm(p2).metadata
    print(f"\nCon EPICENTRAL_DISTANCE_KM = 5.0, VS30_M/S = 550 y UNITS = m/s^2: Rjb = {m2.Rjb}, Rrup = {m2.Rrup}, "
          f"vs30 = {m2.vs30}, PGA = {parse_esm(p2).PGA():.5f} g")
    print("  La distancia epicentral no es Rjb (en la 1.2 se copiaba como Rjb y además como Rrup).")

    p3 = OUT / "laquila_hw1_esm_like_jb.asc"
    escribe_esm(p3, a_ms2 * 100.0, dt, {"JOYNER_BOORE_DISTANCE_KM": "0.0", "RUPTURE_DISTANCE_KM": "4.6"}, "cm/s^2")
    m3 = parse_esm(p3).metadata
    f_lejos = RecordFilter(Rjb_min=10.0, Rjb_max=50.0)
    print(f"\nCon JOYNER_BOORE_DISTANCE_KM = 0.0 (estación sobre la proyección de la rotura): Rjb = {m3.Rjb}, Rrup = {m3.Rrup};"
          f" un filtro Rjb 10–50 km lo {'deja pasar' if f_lejos.matches(m3) else 'excluye'} (Rjb = 0 es un dato).")


if __name__ == "__main__":
    main()
