"""`all_criteria_ok` del validador EC8 agrega DOS de los TRES que publica.

MI PREMISA ERA LA EQUIVOCADA. Llegue a esto pensando que el criterio 3 se habia
quedado fuera del veredicto por descuido. No: el README del propio paquete
(linea 63) lo declara

    "Ningun espectro individual < 0.5*Se(T) en ese rango (RECOMENDACION)"

asi que excluirlo del agregado es DELIBERADO y correcto. EN 1998-1 §3.2.3.1 exige
el minimo de registros y el 90 % de la media; el 50 % individual es una
recomendacion, no un requisito. (1.3.0: §3.2.3.1.2(4) exige ADEMAS que la PGA
media de los registros no sea menor que a_g·S; es el criterio cr4, obligatorio.)

EL DEFECTO REAL es otro y mas fino: la clave se llama `all_criteria_ok` --"todos
los criterios"-- cuando agrega solo los obligatorios, y NADA en el diccionario
devuelto dice cual es cual. Un consumidor que lea

    cr3_individual_50pct_ok : False
    all_criteria_ok         : True

no tiene forma de saber si eso es correcto o un bug. La distincion vive en un
README que nadie lee en tiempo de ejecucion.

No se cambia ningun veredicto: se hace explicito en los datos lo que ya era
cierto. `ASCE7Validator` no tiene este problema -- publica dos criterios y agrega
los dos.
"""
from __future__ import annotations

import numpy as np

from groundmotions.record import SeismicRecord, RecordMetadata
from groundmotions.validation import EC8Validator


def _lote(amplitudes: list[float]) -> list[SeismicRecord]:
    t = np.arange(3000) * 0.01
    salida = []
    for k, amp in enumerate(amplitudes):
        rng = np.random.default_rng(100 + k)
        a = rng.normal(0.0, amp, t.size) * np.exp(-t / 15.0)
        salida.append(SeismicRecord(time=t, accel=a,
                                    metadata=RecordMetadata(name=f"R{k}")))
    return salida


def _valida(amplitudes: list[float]) -> dict:
    recs = _lote(amplitudes)
    T_obj = np.linspace(0.05, 4.0, 40)
    v = EC8Validator(T1=0.5, target_T=T_obj, target_Se=np.full_like(T_obj, 0.30))
    return v.validate(recs, [1.0] * len(recs))


# EL LOTE QUE DISCRIMINA, y por que hace falta uno concreto.
#
# Mi primer lote (cuatro registros de amplitud 0.30) daba cr2 = False, asi que
# `all_criteria_ok` ya era False y meter cr3 en el agregado no lo cambiaba; y
# daba cr3 = True, asi que un `advisory_ok` clavado a True coincidia por
# casualidad. DOS MUTACIONES SOBREVIVIERON por eso: los tests pasaban sin poder
# distinguir lo que decian distinguir.
#
# Medido, buscando el lote que separa:
#
#     amplitudes                    cr1    cr2    cr3    all
#     uniformes 0.30                True   False  True   False
#     uniformes 0.02                True   False  False  False
#     3 fuertes + 1 muy debil       True   True   False  True   <- este
#
# Con cr1 y cr2 en True y cr3 en False, un cr3 metido en el agregado lo tumbaria
# y un advisory_ok clavado a True mentiria. Ahora las dos mutaciones mueren.
CR3_FALLA = [0.9, 0.9, 0.9, 0.05]     # cr1 ok, cr2 ok, cr3 NO
TODO_FALLA = [0.02, 0.02, 0.02, 0.02]  # cr2 y cr3 fallan


def test_el_lote_de_prueba_discrimina_de_verdad() -> None:
    """Sin esto, los tests de abajo pueden pasar sin probar nada. Lo aprendi por
    las dos mutaciones que sobrevivieron a la primera version."""
    r = _valida(CR3_FALLA)
    assert r["cr1_n_records_ok"] is True
    assert r["cr2_mean_90pct_ok"] is True
    assert r["cr3_individual_50pct_ok"] is False


def test_la_salida_declara_que_es_obligatorio_y_que_recomendado() -> None:
    """EN 1998-1 §3.2.3.1.2(4) tiene TRES condiciones obligatorias: minimo de
    3 registros, PGA media >= a_g·S y 90 % de la media en [0,2T1; 2T1]. La
    version 1.2 solo agregaba dos (faltaba la de la PGA, cr4)."""
    r = _valida(CR3_FALLA)
    assert set(r["mandatory_criteria"]) == {
        "cr1_n_records_ok", "cr2_mean_90pct_ok", "cr4_mean_pga_ok"}
    assert list(r["advisory_criteria"]) == ["cr3_individual_50pct_ok"]


def test_all_criteria_ok_declara_su_alcance() -> None:
    """La clave conserva su nombre --hay tests que la fijan-- pero deja de ser
    la unica fuente: el diccionario dice sobre que criterios se pronuncia."""
    r = _valida(CR3_FALLA)
    assert r["all_criteria_ok"] == (r["cr1_n_records_ok"] and r["cr2_mean_90pct_ok"]
                                    and r["cr4_mean_pga_ok"])
    assert r["all_criteria_ok_scope"] == "mandatory_only"


def test_el_estado_de_la_recomendacion_no_se_desconecta_de_cr3() -> None:
    """Con un lote donde cr3 SI falla, un `advisory_ok` clavado se delata."""
    r = _valida(CR3_FALLA)
    assert r["cr3_individual_50pct_ok"] is False
    assert r["advisory_ok"] is False
    r_ok = _valida([0.9, 0.9, 0.9, 0.9])
    assert r_ok["advisory_ok"] == r_ok["cr3_individual_50pct_ok"]


def test_una_recomendacion_incumplida_no_tumba_el_lote() -> None:
    """El control que impide el 'arreglo' que NO habia que hacer: si cr3 entrara
    en el agregado, este lote --que cumple los dos criterios obligatorios de
    EN 1998-1 §3.2.3.1-- se rechazaria."""
    r = _valida(CR3_FALLA)
    assert r["cr3_individual_50pct_ok"] is False
    assert r["all_criteria_ok"] is True, (
        "una recomendacion incumplida no puede invalidar un lote que cumple lo "
        "obligatorio"
    )


def test_un_criterio_obligatorio_incumplido_si_tumba_el_lote() -> None:
    """Y el reverso: lo obligatorio sigue mandando."""
    r = _valida(TODO_FALLA)
    assert r["cr2_mean_90pct_ok"] is False
    assert r["all_criteria_ok"] is False
