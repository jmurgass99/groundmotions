"""Catálogos de metadatos (PEER NGA-West2, RENADIC, L'Aquila 2009, HW1 UPC): qué traen, cómo se cargan las formas de onda y qué es sintético.

Los catálogos guardan solo metadatos (Mw, Rrup, vs30, PGA, mecanismo); las formas de onda no se
redistribuyen y se descargan de cada base de datos. Los valores están transcritos en el código y NO
se han contrastado con los flat-files de PEER, RENADIC o ESM. Los catálogos traen Rrup pero no Rjb, y
Rjb ≤ Rrup siempre, así que al cargar un registro Rjb queda desconocido (None) en lugar de copiar Rrup.

Se cargan los ficheros de prueba del repositorio (`tests/fixtures/synthetic_peer.at2`, 10 muestras, y
`synthetic_renadic.dat`, 4 columnas t/ax/ay/az) con la entrada de catálogo adjunta, el sustituto
sintético de L'Aquila (`path=None`: ruido blanco modulado con la PGA del catálogo) y los tres de HW1.
Una ruta inexistente lanza `FileNotFoundError` (hasta la 1.2 devolvía el sintético sin avisar) y una
componente RENADIC inexistente lanza `ValueError` (antes devolvía la componente 0).

Ejecutar:  python examples/records_catalogs_peer_nga_renadic_laquila_hw1_metadata_only_loaders_and_synthetic_placeholders.py
"""
from pathlib import Path

from groundmotions.catalogs import (
    HW1_RECORDS, LAQUILA_2009, PEER_NGA_TOP, RENADIC_RECORDS,
    load_hw1_record, load_laquila, load_peer_at2, load_renadic_dat,
)
from groundmotions.catalogs.peer_nga import get_entry

FIX = Path(__file__).resolve().parents[1] / "tests" / "fixtures"


def main() -> None:
    entradas = [*PEER_NGA_TOP, *RENADIC_RECORDS, LAQUILA_2009, *HW1_RECORDS]
    print(f"{len(entradas)} entradas de catálogo (solo metadatos, sin forma de onda):")
    print(f"  {'nombre':<26} {'evento':<31} {'Mw':>5} {'Rrup':>6} {'vs30':>6} {'PGA':>6} {'mecanismo':<11} {'base'}")
    for e in entradas:
        print(f"  {e.name:<26} {e.event[:31]:<31} {e.Mw:5.2f} {e.Rrup_km:6.1f} {e.Vs30_m_s:6.0f} {e.PGA_g:6.3f} "
              f"{e.faulting:<11} {e.database}")
    maule = [e for e in RENADIC_RECORDS if "Maule" in e.event]
    print(f"\nRegistros RENADIC del Maule 2010 (Mw {maule[0].Mw}): {len(maule)} de {len(RENADIC_RECORDS)}; "
          f"PGA máxima del catálogo: {max(entradas, key=lambda e: e.PGA_g).name} "
          f"({max(e.PGA_g for e in entradas):.3f} g)")

    e = get_entry("rsn6_impvall_i-elc180")
    r = load_peer_at2(FIX / "synthetic_peer.at2", entry=e)
    print(f"\nload_peer_at2(fixture, entry={e.name}): {r.accel.size} muestras, Δt = {r.dt} s, PGA medida "
          f"{r.PGA():.3f} g; metadato PGA del catálogo {r.metadata.PGA_g:.3f} g")
    print(f"  Mw = {r.metadata.Mw}, Rrup = {r.metadata.Rrup} km, Rjb = {r.metadata.Rjb} (no se copia Rrup)")

    for comp in (0, 1, 2):
        rr = load_renadic_dat(FIX / "synthetic_renadic.dat", entry=RENADIC_RECORDS[1], component=comp)
        print(f"load_renadic_dat(component={comp}): {rr.accel.size} muestras, PGA {rr.PGA():.3f} g, "
              f"Mw {rr.metadata.Mw}, Rrup {rr.metadata.Rrup}, Rjb {rr.metadata.Rjb}")
    try:
        load_renadic_dat(FIX / "synthetic_renadic.dat", component=3)
    except ValueError as exc:
        print(f"  component=3: ValueError «{str(exc).split(': ', 1)[1]}»")

    lq = load_laquila()
    print(f"\nload_laquila() sin ruta: {lq.accel.size} muestras × {lq.dt} s, PGA {lq.PGA():.3f} g "
          f"(catálogo {LAQUILA_2009.PGA_g:.3f} g), base = '{lq.metadata.database}'")
    try:
        load_laquila(path="AQK_EW_mal_escrito.asc")
    except FileNotFoundError as exc:
        print(f"  ruta inexistente: FileNotFoundError «{exc}»")

    print("\nHW1 (sustitutos sintéticos de los tres registros del ejercicio):")
    for i, ent in enumerate(HW1_RECORDS):
        h = load_hw1_record(i)
        print(f"  {ent.name:<12} PGA {h.PGA():.3f} g (catálogo {ent.PGA_g:.2f}), {h.duration:.0f} s × {h.dt} s, "
              f"base = '{h.metadata.database}'")


if __name__ == "__main__":
    main()
