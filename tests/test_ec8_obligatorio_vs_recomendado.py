"""`all_criteria_ok` del validador EC8 agrega DOS de los TRES que publica.

MI PREMISA ERA LA EQUIVOCADA. Llegue a esto pensando que el criterio 3 se habia
quedado fuera del veredicto por descuido. No: el README del propio paquete
(linea 63) lo declara

    "Ningun espectro individual < 0.5*Se(T) en ese rango (RECOMENDACION)"

asi que excluirlo del agregado es DELIBERADO y correcto. EN 1998-1 §3.2.3.1 exige
el minimo de registros y el 90 % de la media; el 50 % individual es una
recomendacion, no un requisito.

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

from seismicrecordsjm.record import SeismicRecord, RecordMetadata
from seismicrecordsjm.validation import EC8Validator


def _lote(n: int, amplitud: float) -> list[SeismicRecord]:
    t = np.arange(3000) * 0.01
    salida = []
    for k in range(n):
        rng = np.random.default_rng(100 + k)
        a = rng.normal(0.0, amplitud, t.size) * np.exp(-t / 15.0)
        salida.append(SeismicRecord(time=t, accel=a,
                                    metadata=RecordMetadata(name=f"R{k}")))
    return salida


def _valida(n=4, amplitud=0.30):
    recs = _lote(n, amplitud)
    T_obj = np.linspace(0.05, 4.0, 40)
    v = EC8Validator(T1=0.5, target_T=T_obj, target_Se=np.full_like(T_obj, 0.30))
    return v.validate(recs, [1.0] * len(recs))


def test_la_salida_declara_que_es_obligatorio_y_que_recomendado() -> None:
    r = _valida()
    assert set(r["mandatory_criteria"]) == {"cr1_n_records_ok", "cr2_mean_90pct_ok"}
    assert list(r["advisory_criteria"]) == ["cr3_individual_50pct_ok"]


def test_all_criteria_ok_declara_su_alcance() -> None:
    """La clave conserva su nombre --hay tests que la fijan-- pero deja de ser
    la unica fuente: el diccionario dice sobre que criterios se pronuncia."""
    r = _valida()
    assert r["all_criteria_ok"] == (r["cr1_n_records_ok"] and r["cr2_mean_90pct_ok"])
    assert r["all_criteria_ok_scope"] == "mandatory_only"


def test_el_estado_de_la_recomendacion_tambien_se_agrega() -> None:
    """Antes solo estaba el booleano suelto de cr3, sin nada que dijera que era
    una recomendacion ni un sitio donde mirarlo junto al resto."""
    r = _valida()
    assert r["advisory_ok"] == r["cr3_individual_50pct_ok"]


def test_ningun_veredicto_cambia() -> None:
    """Control: el agregado obligatorio sigue siendo exactamente cr1 and cr2, y
    la recomendacion NO puede tumbarlo."""
    r = _valida(n=4, amplitud=0.02)      # lote flojo: cr3 casi seguro falla
    assert r["all_criteria_ok"] is (r["cr1_n_records_ok"] and r["cr2_mean_90pct_ok"])
    if r["cr3_individual_50pct_ok"] is False and r["cr1_n_records_ok"] \
            and r["cr2_mean_90pct_ok"]:
        assert r["all_criteria_ok"] is True, (
            "una recomendacion incumplida no puede invalidar el lote"
        )
