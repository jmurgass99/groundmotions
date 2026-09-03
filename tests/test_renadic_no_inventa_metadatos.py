"""El lector RENADIC no puede inventar el paso de tiempo ni los metadatos.

TRES DEFECTOS, los tres en `catalogs/renadic.py`, los tres medidos antes de tocar
nada.

1. `dt = dt_hint or 0.005` (linea 135). El paso de muestreo NO es un parametro con
   valor por defecto razonable: es un dato del registro. Inventarlo no mete ruido,
   DESPLAZA EL ESPECTRO ENTERO. Medido sobre un chirp amortiguado de 4000 puntos
   con dt real de 0.01 s, leido sin cabecera DT (luego se asume 0.005):

       duracion      40.0 s real  ->  20.0 s leida
       pico espectral en T = 1.25 s real  ->  T = 0.60 s
       error en Sa   de -74.8 % a +174.8 %, |medio| 61.2 %

       T[s]    Sa real   Sa inventado    error
       0.50    1.0097     1.4067        +39.3 %
       1.00    1.4067     0.7343        -47.8 %
       1.50    1.3125     0.3303        -74.8 %

   LO QUE LO HACE INVISIBLE: `Sa_max` casi no cambia (1.5252 vs 1.5391, -0.9 %).
   Una comprobacion de cordura sobre la amplitud NO lo detecta. Lo que se ha
   movido es a que estructura ataca el registro, no cuanto.

   Ademas el `or` traga un `dt = 0.0` explicito, que seria un dato malformado, y
   lo convierte igualmente en 0.005.

2. `Mw / Rrup / Rjb / vs30 = ... if entry else 0.0` (lineas 142-145). El patron
   prohibido, cuatro veces. `Rrup = 0` no significa "desconocido": significa
   SOBRE LA FALLA, el caso mas severo. `Mw = 0` y `vs30 = 0` son fisicamente
   imposibles.

   El dano es concreto y esta en la SELECCION de registros. `filter.py` ya trata
   `Rrup > 0` y `vs30 > 0` como "desconocido, no filtres" (lineas 97 y 99), pero
   `Mw` y `Rjb` NO (lineas 93 y 95). Mismo fichero, criterios opuestos. Medido:

       RecordFilter(Mw_min=6.0, Mw_max=8.0, Rjb_min=0.0, Rjb_max=20.0)
         catalogado (Mw=7.5, Rjb=15) -> pasa
         sin catalogar (todo 0.0)    -> NO pasa

   Un registro sin catalogar DESAPARECE de la seleccion sin decir por que. Y con
   un `Mw_min = 0` permisivo, el `Rjb = 0` lo hace pasar por registro de campo
   cercano.

3. `Rjb = entry.Rrup_km` (linea 144). Este no es un caso limite: ocurre en el
   CAMINO FELIZ, con la entrada de catalogo presente. Rjb (Joyner-Boore,
   horizontal a la proyeccion en superficie de la rotura) y Rrup (distancia mas
   corta al plano de rotura) son magnitudes distintas, y siempre `Rjb <= Rrup`.
   El catalogo RENADIC de este paquete solo trae `Rrup_km`; usarlo como Rjb
   sobrestima la distancia y sesga la seleccion excluyendo registros de campo
   cercano que si cumplian.
"""
from __future__ import annotations

import numpy as np
import pytest

from seismicrecordsjm.catalogs.renadic import load_renadic_dat


def _escribe(tmp_path, nombre: str, a: np.ndarray, dt_cabecera: float | None):
    p = tmp_path / nombre
    cuerpo = "\n".join(f"{v: .6f}" for v in a)
    # `is not None`, no `if dt_cabecera`: un 0.0 es falsy, y con la version
    # ingenua el test de "dt = 0 no se traga" NO escribia la cabecera, asi que
    # pasaba por la rama de "no hay dt" y nunca ejercitaba su propio caso. Lo
    # destapo la mutacion "aceptar dt <= 0", que sobrevivio. Es el mismo patron
    # que persigue este fichero, aparecido en su propio andamiaje.
    cabecera = f"# DT= {dt_cabecera}\n" if dt_cabecera is not None else ""
    p.write_text(cabecera + cuerpo, encoding="utf-8")
    return str(p)


@pytest.fixture
def senal() -> np.ndarray:
    t = np.arange(2000) * 0.01
    return np.sin(2 * np.pi * 1.5 * t) * np.exp(-t / 8.0) * 0.3


# ---------------------------------------------------------------------------
# 1. El paso de tiempo
# ---------------------------------------------------------------------------
def test_sin_dt_ni_cabecera_falla_diciendo_que_falta(tmp_path, senal) -> None:
    """Antes asumia 0.005 en silencio y desplazaba el espectro un 61 % de media."""
    ruta = _escribe(tmp_path, "sin_dt.dat", senal, dt_cabecera=None)
    with pytest.raises(ValueError, match="dt"):
        load_renadic_dat(ruta, has_time=False)


def test_dt_explicito_del_llamante_se_usa(tmp_path, senal) -> None:
    """El caso legitimo: quien llama SI conoce el paso y lo pasa."""
    ruta = _escribe(tmp_path, "sin_dt.dat", senal, dt_cabecera=None)
    r = load_renadic_dat(ruta, has_time=False, dt=0.02)
    assert r.time[1] - r.time[0] == pytest.approx(0.02)
    assert r.time[-1] == pytest.approx(0.02 * (senal.size - 1))


def test_cabecera_DT_del_fichero_sigue_mandando(tmp_path, senal) -> None:
    ruta = _escribe(tmp_path, "con_dt.dat", senal, dt_cabecera=0.01)
    r = load_renadic_dat(ruta, has_time=False)
    assert r.time[1] - r.time[0] == pytest.approx(0.01)


def test_dt_cero_en_la_cabecera_no_se_traga(tmp_path, senal) -> None:
    """`dt_hint or 0.005` convertia un 0.0 explicito --dato malformado-- en
    0.005, que es un dato distinto y con aspecto de bueno."""
    ruta = _escribe(tmp_path, "dt_cero.dat", senal, dt_cabecera=0.0)
    with pytest.raises(ValueError, match="dt"):
        load_renadic_dat(ruta, has_time=False)


def test_con_columna_de_tiempo_no_hace_falta_dt(tmp_path, senal) -> None:
    """Control: si el fichero trae el tiempo, no hay nada que inventar."""
    p = tmp_path / "con_t.dat"
    t = np.arange(senal.size) * 0.01
    p.write_text("\n".join(f"{a: .6f} {b: .6f}" for a, b in zip(t, senal)),
                 encoding="utf-8")
    r = load_renadic_dat(str(p), has_time=True)
    assert r.time[1] - r.time[0] == pytest.approx(0.01)


# ---------------------------------------------------------------------------
# 2 y 3. Los metadatos
# ---------------------------------------------------------------------------
def test_sin_entrada_de_catalogo_los_metadatos_no_se_fabrican(tmp_path, senal) -> None:
    """`Rrup = 0` significa SOBRE LA FALLA, no 'desconocido'."""
    ruta = _escribe(tmp_path, "x.dat", senal, dt_cabecera=0.01)
    m = load_renadic_dat(ruta, has_time=False).metadata
    assert m.Mw is None, "Mw = 0 es una magnitud fisicamente imposible"
    assert m.Rrup is None, "Rrup = 0 se lee como registro sobre la falla"
    assert m.Rjb is None
    assert m.vs30 is None, "vs30 = 0 es fisicamente imposible"
    assert m.PGA_g > 0.0, "el PGA SI se mide del registro y debe conservarse"


def test_rjb_no_se_rellena_con_rrup(tmp_path, senal) -> None:
    """Camino feliz, con catalogo. Rjb <= Rrup siempre: no son la misma
    magnitud, y el catalogo RENADIC de este paquete solo trae Rrup."""
    from seismicrecordsjm.catalogs.renadic import RENADIC_RECORDS

    entrada = RENADIC_RECORDS[0]
    ruta = _escribe(tmp_path, "y.dat", senal, dt_cabecera=0.01)
    m = load_renadic_dat(ruta, has_time=False, entry=entrada).metadata
    assert m.Rrup == pytest.approx(entrada.Rrup_km)
    assert m.Rjb is None, (
        "el catalogo no trae Rjb; copiarlo de Rrup sobrestima la distancia y "
        "excluye de la seleccion registros de campo cercano que si cumplian"
    )


def test_entrada_de_catalogo_completa_se_conserva(tmp_path, senal) -> None:
    """Control: lo que el catalogo SI trae, llega intacto."""
    from seismicrecordsjm.catalogs.renadic import RENADIC_RECORDS

    e = RENADIC_RECORDS[0]
    ruta = _escribe(tmp_path, "z.dat", senal, dt_cabecera=0.01)
    m = load_renadic_dat(ruta, has_time=False, entry=e).metadata
    assert m.Mw == pytest.approx(e.Mw)
    assert m.vs30 == pytest.approx(e.Vs30_m_s)
    assert m.event == e.event


# ---------------------------------------------------------------------------
# El filtro: mismo fichero, dos criterios opuestos
# ---------------------------------------------------------------------------
def test_el_filtro_trata_igual_los_cuatro_metadatos_desconocidos() -> None:
    """`filter.py` guardaba `Rrup > 0` y `vs30 > 0` como 'desconocido, no
    filtres' pero no `Mw` ni `Rjb`. Un desconocido no puede decidir en un
    sentido para dos campos y en el contrario para los otros dos."""
    from seismicrecordsjm.filter import RecordFilter
    from seismicrecordsjm.record import RecordMetadata

    f = RecordFilter(Mw_min=6.0, Mw_max=8.0, Rjb_min=0.0, Rjb_max=20.0)
    desconocido = RecordMetadata(name="B")   # todo por defecto
    assert f.matches(desconocido) is True, (
        "un registro con metadatos desconocidos desaparecia de la seleccion sin "
        "decir por que; ahora no se filtra por lo que no se sabe"
    )
    assert f.unknown_criteria(desconocido), (
        "y tiene que poder decirse CUALES no se pudieron comprobar"
    )


def test_el_filtro_sigue_excluyendo_por_datos_conocidos() -> None:
    """Control: no filtrar por lo desconocido no es dejar pasar todo."""
    from seismicrecordsjm.filter import RecordFilter
    from seismicrecordsjm.record import RecordMetadata

    f = RecordFilter(Mw_min=6.0, Mw_max=8.0, Rjb_min=0.0, Rjb_max=20.0)
    lejos = RecordMetadata(name="C", Mw=7.0, Rjb=95.0)
    assert f.matches(lejos) is False, "Rjb = 95 km SI se conoce y SI excluye"
    # Rrup y vs30 siguen sin darse: se declaran desconocidos, no se inventan.
    assert f.unknown_criteria(lejos) == ("Rrup", "vs30")

    completo = RecordMetadata(name="D", Mw=7.0, Rjb=15.0, Rrup=18.0, vs30=400.0)
    assert f.matches(completo) is True
    assert f.unknown_criteria(completo) == ()
