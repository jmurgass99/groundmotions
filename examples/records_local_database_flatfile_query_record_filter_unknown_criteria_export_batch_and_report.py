"""Base de datos local: carpeta de AT2 + flat-file `metadata.csv`, consulta con `RecordFilter`, criterios sin comprobar, exportación y memoria Markdown.

Se monta en `examples/out/local_db/` una carpeta con seis registros en AT2:
  * El Centro 1940 NS (tests/data) con los metadatos de evento y estación del catálogo PEER RSN6
    (Mw 6,95, Rrup 6,09 km, vs30 213 m/s; transcritos, sin contrastar);
  * L'Aquila 2009 del HW1 (tests/data) con Mw 6,3 y estación desconocida (Rjb, Rrup, vs30 vacíos);
  * cuatro registros sintéticos (ruido blanco modulado de `SeismicRecord.synthetic`) con metadatos
    ficticios, uno de ellos con Rjb = 0 (estación sobre la rotura) y otro sin Mw.
El flat-file deja vacías las celdas desconocidas: se leen como None (hasta la 1.2 eran 0,0, y una fila sin
Mw perdía todo su metadato al cargar). `RecordFilter` no filtra por lo que no sabe, pero lo cuenta
(`unknown_criteria`). Los seleccionados se exportan con `export_batch` (CSV, AT2, JSON) y se escribe la
memoria con `selection_report`, que pone «—» en lo desconocido (la 1.2 lanzaba TypeError).

Ejecutar:  python examples/records_local_database_flatfile_query_record_filter_unknown_criteria_export_batch_and_report.py
"""
import os
import shutil
from pathlib import Path

import numpy as np

from groundmotions import PEERDatabase, RecordFilter, RecordMetadata, SeismicRecord, export
from groundmotions.database import LocalDatabase, write_flatfile
from groundmotions.parsers import write_at2

DATA = Path(__file__).resolve().parents[1] / "tests" / "data"
OUT = Path(os.environ.get("JM_EXAMPLES_OUT_DIR", Path(__file__).resolve().parent / "out"))


def main() -> None:
    root = OUT / "local_db"
    shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True, exist_ok=True)
    ec = np.load(DATA / "el_centro_accel.npy") / 9.81
    lq = np.load(DATA / "laquila_accel.npy") / 9.81
    write_at2(SeismicRecord(np.arange(ec.size) * 0.02, ec), root / "ElCentro_NS.AT2", "Imperial Valley 1940 El Centro NS")
    write_at2(SeismicRecord(np.arange(lq.size) * 0.005, lq), root / "LAquila_HW1.AT2", "L'Aquila 2009 HW1")
    filas = [
        {"name": "ElCentro_NS", "filename": "ElCentro_NS.AT2", "format": "at2", "event": "Imperial Valley-02",
         "station": "El Centro Array #9", "Mw": "6.95", "Rrup": "6.09", "vs30": "213.4", "faulting": "strike-slip",
         "database": "PEER RSN6 (metadatos)"},
        {"name": "LAquila_HW1", "filename": "LAquila_HW1.AT2", "format": "at2", "event": "L'Aquila 2009",
         "Mw": "6.3", "faulting": "normal", "database": "HW1"},
    ]
    sinteticos = [  # (Mw, Rjb, Rrup, vs30, PGA): ficticios, para ejercitar el filtro
        ("6.2", "12.0", "14.0", "380", 0.25),
        ("7.1", "0.0", "3.5", "520", 0.45),
        ("", "25.0", "", "300", 0.15),
        ("5.4", "45.0", "47.0", "760", 0.08),
    ]
    for i, (mw, rjb, rrup, vs, pga) in enumerate(sinteticos, 1):
        nombre = f"SYN{i:02d}"
        write_at2(SeismicRecord.synthetic(duration=20.0, dt=0.01, PGA_g=pga, seed=40 + i), root / f"{nombre}.AT2", nombre)
        filas.append({"name": nombre, "filename": f"{nombre}.AT2", "format": "at2", "event": "sintético",
                      "Mw": mw, "Rjb": rjb, "Rrup": rrup, "vs30": vs, "database": "synthetic"})
    write_flatfile(root / "metadata.csv", filas)

    db = LocalDatabase(root)
    print(f"LocalDatabase('{root.name}'): {len(db)} registros, flat-file = {db.flatfile.name}")
    filt = RecordFilter(Mw_min=6.0, Mw_max=7.5, Rjb_min=5.0, Rjb_max=40.0, vs30_min=180.0, vs30_max=800.0)
    print("Filtro: Mw 6,0–7,5; Rjb 5–40 km; vs30 180–800 m/s\n")
    print(f"  {'registro':<12} {'Mw':>5} {'Rjb':>5} {'Rrup':>5} {'vs30':>6} {'PGA':>6} {'pasa':>5}  sin comprobar")
    seleccion = []
    for nombre in [f["name"] for f in filas]:
        rec = db.load(nombre)
        m = rec.metadata
        pasa = filt.matches(m)
        def fmt(v, spec):
            return "—" if v is None else format(v, spec)
        print(f"  {nombre:<12} {fmt(m.Mw, '5.2f'):>5} {fmt(m.Rjb, '5.1f'):>5} {fmt(m.Rrup, '5.1f'):>5} {fmt(m.vs30, '6.0f'):>6} "
              f"{rec.PGA():6.3f} {'sí' if pasa else 'no':>5}  {', '.join(filt.unknown_criteria(m)) or '—'}")
        if pasa:
            seleccion.append(rec)
    via_query = db.query(filt)
    n_sin = sum(1 for r in seleccion if filt.unknown_criteria(r.metadata))
    print(f"\ndb.query(filtro) devuelve {len(via_query)} registros (la tabla: {len(seleccion)}); "
          f"{n_sin} de ellos entran con algún criterio sin comprobar.")
    m2 = db.load("SYN02").metadata
    print(f"SYN02 tiene Rjb = {m2.Rjb} (sobre la rotura): es un dato y el Rjb mínimo de {filt.Rjb_min:g} km "
          f"lo {'deja pasar' if filt.matches(m2) else 'excluye'}; hasta la 1.2 se tomaba por desconocido y pasaba.")

    sfs = [1.0] * len(seleccion)
    log = export.export_batch(seleccion, sfs, OUT / "local_db_export", formats=("csv", "at2", "json"))
    n_fich = sum(len(v) for v in log.values())
    informe = export.selection_report(seleccion, sfs, OUT / "local_db_export" / "seleccion.md",
                                      title="Registros de la base local que pasan el filtro")
    print(f"\nexport_batch: {n_fich} ficheros ({len(log)} registros × 3 formatos) en {OUT.name}/local_db_export/")
    print("Memoria Markdown (selection_report):")
    for ln in informe.read_text(encoding="utf-8").splitlines()[4:]:
        print("  " + ln)

    peer = PEERDatabase(cache_dir=OUT / "peer_cache")
    try:
        peer.search(Mw_min=6.5)
    except NotImplementedError as exc:
        print(f"\nPEERDatabase.search: NotImplementedError — {str(exc).split('.')[0]}. "
              f"Registros en la caché local: {len(peer)}")


if __name__ == "__main__":
    main()
