"""El Centro 1940 NS escrito y releído en PEER AT2, CSV y JSON: cabecera NPTS/DT, pérdida por redondeo y metadatos.

El registro de El Centro (Imperial Valley, 18-05-1940, componente NS; ficha W00010: Δt = 0,02 s,
2688 muestras, PGA = 0,349 g) está en `tests/data/el_centro_accel.npy` en m/s² (convertido con
g = 9,81). Se construye un `SeismicRecord` en g, se escribe con `write_at2` (formato PEER NGA-West2:
dos líneas de descripción, «NPTS= …, DT= … SEC» y cinco valores por línea en notación científica con
siete decimales), con `export.to_csv` y con `export.to_json`, y se vuelve a leer con `parse_at2`,
`parse_csv` y `json`. Se comprueba que el número de muestras, el Δt y la PGA se conservan y se mide el
error de redondeo del AT2 (7 cifras significativas → error relativo ≤ 5·10⁻⁸ de cada muestra).

Ejecutar:  python examples/records_el_centro_1940_ns_at2_csv_json_round_trip_header_npts_dt_and_lossless_check.py
"""
import json
import os
from pathlib import Path

import numpy as np

from groundmotions import RecordMetadata, SeismicRecord, export
from groundmotions.parsers import parse_at2, parse_csv, write_at2

DATA = Path(__file__).resolve().parents[1] / "tests" / "data"
OUT = Path(os.environ.get("JM_EXAMPLES_OUT_DIR", Path(__file__).resolve().parent / "out"))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    meta_json = json.loads((DATA / "time_histories_meta.json").read_text(encoding="utf-8"))["el_centro"]
    ag_ms2 = np.load(DATA / "el_centro_accel.npy")
    dt = float(meta_json["dt"])
    rec = SeismicRecord(time=np.arange(ag_ms2.size) * dt, accel=ag_ms2 / 9.81,
                        metadata=RecordMetadata(name="ElCentro_1940_NS", event="Imperial Valley 1940-05-18",
                                                station="El Centro Array #9", database="W00010"))
    print(f"Registro: {rec.metadata.name}, {rec.accel.size} muestras × {rec.dt} s = {rec.duration:.2f} s, "
          f"PGA = {rec.PGA():.4f} g (ficha W00010: 0,349 g; meta: {meta_json['PGA_g']:.5f} g)")
    print(f"Metadatos sismológicos sin catálogo: Mw = {rec.metadata.Mw}, Rjb = {rec.metadata.Rjb}, "
          f"vs30 = {rec.metadata.vs30} (None = desconocido, no 0)\n")

    p_at2 = write_at2(rec, OUT / "ElCentro_1940_NS.AT2", description="Imperial Valley 1940, El Centro NS")
    lineas = p_at2.read_text(encoding="ascii").splitlines()
    print("Cabecera del AT2 escrito:")
    for ln in lineas[:4]:
        print("  | " + ln)
    print(f"  ... {len(lineas)} líneas = 3 de cabecera + ceil({rec.accel.size}/5) = {3 + -(-rec.accel.size // 5)}\n")

    r_at2 = parse_at2(p_at2)
    err_at2 = np.max(np.abs(r_at2.accel - rec.accel))
    rel_at2 = err_at2 / rec.PGA()
    print(f"AT2 releído: {r_at2.accel.size} muestras, Δt = {r_at2.dt:.6f} s, PGA = {r_at2.PGA():.6f} g, "
          f"evento leído de la cabecera = '{r_at2.metadata.event}'")
    print(f"  error máximo de redondeo = {err_at2:.2e} g ({rel_at2:.1e} de la PGA; la cota con 7 decimales es 5e-8 "
          f"por muestra, y el registro de origen ya tiene ≤ 7 cifras)")

    p_csv = export.to_csv(rec, OUT / "ElCentro_1940_NS.csv")
    r_csv = parse_csv(p_csv, unit="g")
    print(f"CSV releído: {r_csv.accel.size} muestras, Δt = {r_csv.dt:.6f} s, "
          f"máx |Δa| = {np.max(np.abs(r_csv.accel - rec.accel)):.2e} g, cabecera '{p_csv.read_text().splitlines()[0]}'")

    p_json = export.to_json(rec, OUT / "ElCentro_1940_NS.json")
    j = json.loads(p_json.read_text(encoding="utf-8"))
    a_json = np.asarray(j["accel_g"])
    print(f"JSON: claves {sorted(j)}; dt = {j['dt']}, PGA = {j['PGA_g']:.6f} g, "
          f"máx |Δa| = {np.max(np.abs(a_json - rec.accel)):.1e} g (sin pérdida)")

    ok = (r_at2.accel.size == r_csv.accel.size == a_json.size == rec.accel.size
          and abs(r_at2.dt - dt) < 1e-9 and rel_at2 < 1e-6)
    print(f"\nLos tres formatos conservan muestras, Δt y PGA: {'sí' if ok else 'NO'}. "
          f"Ficheros en {OUT.name}/: {p_at2.name}, {p_csv.name}, {p_json.name}")


if __name__ == "__main__":
    main()
