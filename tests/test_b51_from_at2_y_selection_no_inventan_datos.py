"""B51 (§8.12 y §8.22): `SeismicRecord.from_at2` y `RecordSelector.select` no inventan datos.

§8.22 — `SeismicRecord.from_at2` reimplementaba `parse_at2` en lugar de delegar en él:
  - Si faltaba la cabecera `NPTS`/`DT`, inventaba `dt` tomando el primer flotante de la
    primera línea con dos números (`dt = vals[0]`, una aceleración como paso temporal)
    o caía a `0.01`.
  - Ante una línea no numérica hacía `continue` en lugar de cortar, y nunca recortaba
    a `NPTS`.

§8.12 — `RecordSelector.select` hacía `sf_result.get("SF_clipped", 1.0)` sobre el retorno
  de `scaler.scale_factor_uniform(rec)`:
  - Cuando el registro tenía espectro nulo (`{"SF": 1.0, "error": "Zero spectrum"}`),
    el selector se tragaba el error, le asignaba `SF = 1.0` y lo metía en `selected`
    si `len(pool) <= n_select`.
  - Además descartaba `within_limits`, ocultando si `SF` había saturado en `SF_min`/`SF_max`.
"""
from __future__ import annotations

import numpy as np
import pytest

from seismicrecordsjm.exceptions import ParseError
from seismicrecordsjm.parsers.at2 import parse_at2
from seismicrecordsjm.record import RecordMetadata, SeismicRecord
from seismicrecordsjm.selection import RecordSelector


# =========================================================================== #
# §8.22 — SeismicRecord.from_at2 delega en el parser canónico parse_at2
# =========================================================================== #
def test_from_at2_sin_cabecera_npts_dt_lanza_parse_error_en_vez_de_inventar_dt(tmp_path) -> None:
    malformado = tmp_path / "sin_cabecera.AT2"
    malformado.write_text(
        "PEER NGA-WEST2 RECORD\n"
        "SIN LINEA NPTS NI DT\n"
        "1.000 0.050 0.100 -0.080 0.020\n"
        "0.010 -0.010 0.005 0.000 -0.002\n",
        encoding="utf-8",
    )
    with pytest.raises(ParseError, match="NPTS/DT"):
        SeismicRecord.from_at2(malformado)


def test_from_at2_respeta_npts_y_no_cose_pie_de_pagina(tmp_path) -> None:
    archivo = tmp_path / "con_footer.AT2"
    archivo.write_text(
        "EVENTO DE PRUEBA\n"
        "UNIDADES EN G\n"
        "NPTS=   5, DT=   0.0050 SEC\n"
        "0.01 0.02 -0.05 0.03 0.01\n"
        "FOOTER NO NUMERICO\n"
        "99.0 99.0 99.0\n",
        encoding="utf-8",
    )
    rec_clase = SeismicRecord.from_at2(archivo)
    rec_canon = parse_at2(archivo)

    assert len(rec_clase.accel) == 5
    assert rec_clase.dt == pytest.approx(0.005)
    assert rec_clase.PGA() == pytest.approx(0.05)
    np.testing.assert_allclose(rec_clase.accel, rec_canon.accel)
    np.testing.assert_allclose(rec_clase.time, rec_canon.time)


# =========================================================================== #
# §8.12 — RecordSelector.select no admite registros con error de escalado
# =========================================================================== #
def test_select_descarta_registro_con_espectro_nulo_en_vez_de_asignar_SF_1() -> None:
    t = np.linspace(0.0, 2.0, 201)
    rec_valido = SeismicRecord(
        time=t,
        accel=0.25 * np.sin(2.0 * np.pi * 2.0 * t),
        metadata=RecordMetadata(name="VALIDO", Mw=6.5, Rjb=15.0, vs30=400.0),
    )
    rec_nulo = SeismicRecord(
        time=t,
        accel=np.zeros_like(t),
        metadata=RecordMetadata(name="MUERTO", Mw=6.5, Rjb=15.0, vs30=400.0),
    )

    target_T = np.array([0.05, 0.2, 0.5, 1.0, 2.0])
    target_Sa = np.array([0.30, 0.60, 0.60, 0.35, 0.18])
    selector = RecordSelector(target_T, target_Sa, T_low=0.2, T_high=1.5, n_select=3)

    res = selector.select([rec_valido, rec_nulo], auto_scale=True)

    nombres = [r["name"] for r in res["selected"]]
    assert "MUERTO" not in nombres
    assert nombres == ["VALIDO"]
    assert res["n_selected"] == 1
    assert "within_limits" in res["selected"][0]
