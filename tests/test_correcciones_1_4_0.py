"""Correcciones de la 1.4.0. Cada valor esperado sale de la norma, de una
solución exacta o de un cálculo a mano, nunca de la función que se prueba.

NSR-10: tablas A.2.4-3 y A.2.4-4 y ecuaciones A.2.6-1 a A.2.6-7 leídas en el
Título A (Decreto Final 2010-01-13) que publica la Sociedad Colombiana de
Geotecnia: https://www.scg.org.co/Titulo-A-NSR-10-Decreto%20Final-2010-01-13.pdf
"""
from __future__ import annotations

import subprocess
import sys

import numpy as np
import pytest

from groundmotions import SeismicRecord
from groundmotions.exceptions import ParseError
from groundmotions.idagen import generate_ida_script
from groundmotions.idagen_schemas import IDAGenIn, SDOFModel
from groundmotions.parsers import parse_at2, parse_esm, write_at2
from groundmotions.record import RecordMetadata
from groundmotions.selection import RecordSelector
from groundmotions.spectra_codes import design_spectrum
from groundmotions.validation import ASCE7Validator, EC8Validator

from test_correcciones_1_3_0 import DATA, _el_centro, _exact_piecewise_linear_umax

G = 9.80665


def _sa(code: str, ag: float, T: float, soil: str, **kw) -> float:
    return design_spectrum(code, ag, np.array([T]), soil, **kw)["Sa_m_per_s2"][0] / G


# ---------------------------------------------------------------------------
# NSR-10: Fa y Fv dependen de Aa y Av
# ---------------------------------------------------------------------------
_AA = (0.1, 0.2, 0.3, 0.4, 0.5)
_FA = {"A": (0.8,) * 5, "B": (1.0,) * 5, "C": (1.2, 1.2, 1.1, 1.0, 1.0),
       "D": (1.6, 1.4, 1.2, 1.1, 1.0), "E": (2.5, 1.7, 1.2, 0.9, 0.9)}
_FV = {"A": (0.8,) * 5, "B": (1.0,) * 5, "C": (1.7, 1.6, 1.5, 1.4, 1.3),
       "D": (2.4, 2.0, 1.8, 1.6, 1.5), "E": (3.5, 3.2, 2.8, 2.4, 2.4)}


@pytest.mark.parametrize("soil", "ABCDE")
@pytest.mark.parametrize("i", range(5))
def test_nsr10_meseta_y_rama_de_velocidad_segun_tablas(soil: str, i: int) -> None:
    """Antes Fa y Fv eran fijos: suelo E, meseta -32 % con Aa = 0,1 y +89 % con 0,4."""
    aa, fa, fv = _AA[i], _FA[soil][i], _FV[soil][i]
    tc = 0.48 * fv / fa
    assert _sa("CO", aa, 0.9 * tc, soil) == pytest.approx(2.5 * aa * fa)
    t = 0.5 * (tc + 2.4 * fv)                       # entre T_C y T_L
    assert _sa("CO", aa, t, soil) == pytest.approx(1.2 * aa * fv / t)


def test_nsr10_interpola_y_satura_fuera_de_la_tabla() -> None:
    # D, Aa = 0,25: Fa = (1,4 + 1,2)/2 = 1,3 -> 2,5·0,25·1,3 = 0,8125 g
    assert _sa("CO", 0.25, 0.3, "D") == pytest.approx(0.8125)
    # D, Aa = 0,05 (columna «<= 0,1»): Fa = 1,6 -> 0,2 g
    assert _sa("CO", 0.05, 0.3, "D") == pytest.approx(0.20)


def test_nsr10_periodo_largo_TL_2_4_Fv() -> None:
    """Antes T_L = 4 s fijo. D, Aa = Av = 0,2: T_L = 2,4·2,0 = 4,8 s;
    Sa(6 s) = 1,2·0,2·2,0·4,8/36 = 0,064 g."""
    assert _sa("CO", 0.2, 6.0, "D") == pytest.approx(0.064)
    assert _sa("CO", 0.2, 4.5, "D") == pytest.approx(1.2 * 0.2 * 2.0 / 4.5)


def test_nsr10_Av_distinto_de_Aa_y_T0() -> None:
    """C, Aa = 0,1, Av = 0,2: Fa = 1,2, Fv = 1,6; Sa(1,5 s) = 1,2·0,2·1,6/1,5 = 0,256 g.
    T_0 = 0,1·0,32/0,12 = 0,26667 s; Sa(T_0/2) = 2,5·0,1·1,2·0,7 = 0,21 g."""
    assert _sa("CO", 0.1, 1.5, "C", av_g=0.2) == pytest.approx(0.256)
    assert _sa("CO", 0.1, 0.1 * 0.32 / 0.12 / 2, "C", av_g=0.2) == pytest.approx(0.21)


def test_av_solo_tiene_sentido_en_nsr10() -> None:
    with pytest.raises(ValueError, match="av_g"):
        design_spectrum("EU", 0.2, soil_class="B", av_g=0.2)


# ---------------------------------------------------------------------------
# US: factor de importancia
# ---------------------------------------------------------------------------
def test_us_aplica_la_importancia() -> None:
    """Cs = S_DS/(R/I_e), ASCE 7 §12.8.1.1 (ecuación de memoria, no contrastada
    en la norma). B, a_g = 0,4: S_DS = 2/3·1,0·0,6 = 0,4 g; I_e = 1,5, R = 8 ->
    0,075 g. Antes I_e se ignoraba: 0,05 g."""
    assert _sa("US", 0.4, 0.3, "B", importance=1.5, R_or_q=8.0) == pytest.approx(0.075)


# ---------------------------------------------------------------------------
# Validadores: rango completo y registros repetidos
# ---------------------------------------------------------------------------
def _armonico(T: float, fase: float = 0.0, n: int = 6000, dt: float = 0.01) -> SeismicRecord:
    t = np.arange(n) * dt
    return SeismicRecord(t, 0.3 * np.sin(2 * np.pi * t / T + fase),
                         RecordMetadata(name=f"arm{T}-{fase}"))


def test_ec8_comprueba_hasta_2T1_aunque_pase_de_4_s() -> None:
    """EN 1998-1 §3.2.3.1.2(4)c: [0,2T1; 2T1]. T1 = 3 s -> [0,6; 6] s. Antes se
    cortaba en 4 s. El objetivo es 0,01 g salvo un pico de 100 g en T > 5 s: el
    lote incumple allí de forma obvia."""
    T = np.linspace(0.0, 8.0, 801)
    Se = np.where(T > 5.0, 100.0, 0.01)
    recs = [_armonico(1.0), _armonico(1.3), _armonico(1.7)]
    r = EC8Validator(T1=3.0, target_T=T, target_Se=Se).validate(recs, [1.0] * 3)
    assert r["T_range"] == pytest.approx([0.6, 6.0])
    assert r["cr2_mean_90pct_ok"] is False
    assert r["all_criteria_ok"] is False


@pytest.mark.parametrize("cls", [EC8Validator, ASCE7Validator])
def test_objetivo_que_no_cubre_el_rango_se_rechaza(cls) -> None:
    """Sin el corte, `np.interp` prolongaría el último valor: un dato inventado."""
    T = np.linspace(0.0, 4.0, 401)
    with pytest.raises(ValueError, match="no cubre"):
        cls(3.0, T, np.full(T.size, 0.1))


def test_el_mismo_registro_tres_veces_no_son_tres_acelerogramas() -> None:
    T = np.linspace(0.0, 4.0, 401)
    ec = _el_centro()
    lote = [ec, ec.scale(2.0), ec.scale(-1.0)]
    r = EC8Validator(T1=0.5, target_T=T, target_Se=np.full(T.size, 0.01)).validate(lote, [5.0] * 3)
    assert r["cr2_mean_90pct_ok"] and r["cr4_mean_pga_ok"]     # solo fallan los repetidos
    assert r["n_unique_records"] == 1
    assert r["cr1_n_records_ok"] is False
    assert r["all_criteria_ok"] is False


def test_un_repetido_en_un_lote_de_cuatro_tambien_lo_invalida() -> None:
    """Hay tres distintos, pero la media pondera doble al repetido."""
    T = np.linspace(0.0, 4.0, 401)
    lote = [_armonico(0.3), _armonico(0.5), _armonico(0.9), _armonico(0.3)]
    r = EC8Validator(T1=0.5, target_T=T, target_Se=np.full(T.size, 0.001)).validate(lote, [1.0] * 4)
    assert r["cr1_n_records_ok"] and r["cr2_mean_90pct_ok"] and r["cr4_mean_pga_ok"]
    assert r["no_duplicates_ok"] is False
    assert r["all_criteria_ok"] is False


def test_asce7_no_cuenta_repetidos() -> None:
    T = np.linspace(0.0, 4.0, 401)
    r = ASCE7Validator(0.5, T, np.full(T.size, 0.001)).validate([_armonico(0.5)] * 11, [1.0] * 11)
    assert r["cr1_n_records_ok"] is False
    assert r["all_criteria_ok"] is False


def test_el_selector_no_devuelve_repetidos() -> None:
    """Antes, con [EC, EC, EC·2, X] y n = 3 devolvía El Centro tres veces."""
    T = np.linspace(0.05, 4.0, 80)
    ec = _el_centro()
    otro = _armonico(0.4)
    r = RecordSelector(T, np.full(T.size, 0.3), n_select=3).select([ec, ec, ec.scale(2.0), otro])
    assert r["n_selected"] == 2
    assert len(r["duplicates_skipped"]) == 2


# ---------------------------------------------------------------------------
# Ficheros truncados
# ---------------------------------------------------------------------------
def test_at2_con_menos_datos_que_npts_lanza(tmp_path) -> None:
    """Antes leía 285 de 2688 muestras de El Centro sin aviso."""
    p = write_at2(_el_centro(), tmp_path / "ec.AT2")
    p.write_text("\n".join(p.read_text().splitlines()[:60]) + "\n")
    with pytest.raises(ParseError, match="2688"):
        parse_at2(p)


def test_esm_con_menos_datos_que_ndata_lanza(tmp_path) -> None:
    p = tmp_path / "x.asc"
    p.write_text("SAMPLING_INTERVAL_S: 0.005\nNDATA: 10\nUNITS: cm/s^2\n1.0\n2.0\n3.0\n")
    with pytest.raises(ParseError, match="10"):
        parse_esm(p)


# ---------------------------------------------------------------------------
# IDA: un Δt por registro
# ---------------------------------------------------------------------------
_SDOF = SDOFModel(mass=100.0, k=100.0 * (2 * np.pi / 0.759) ** 2)


def test_ida_cada_registro_lleva_su_dt() -> None:
    out = generate_ida_script(IDAGenIn(sdof=_SDOF, records=["EC.txt", "AQ.txt"],
                                       scale_factors=[1.0], gm_dt=[0.02, 0.005], npts=[10, 20]))
    ts = [ln for ln in out.script.splitlines() if "timeSeries" in ln]
    assert "'-dt', 0.02," in ts[0] and "EC.txt" in ts[0]
    assert "'-dt', 0.005," in ts[1] and "AQ.txt" in ts[1]
    assert [ln for ln in out.script.splitlines() if "ops.analyze(" in ln] == [
        "ok = ops.analyze(10, DT)", "ok = ops.analyze(20, DT)"]


@pytest.mark.parametrize("kw", [{}, {"gm_dt": [0.02]}, {"gm_dt": [0.02, 0.0]},
                                {"gm_dt": 0.02, "npts": [5]}])
def test_ida_dt_ausente_o_incoherente_se_rechaza(kw: dict) -> None:
    """Antes, sin gm_dt se suponía 0,01 s para cualquier registro."""
    with pytest.raises(ValueError):
        IDAGenIn(sdof=_SDOF, records=["a.txt", "b.txt"], scale_factors=[1.0], **kw)


def test_ida_en_opensees_reproduce_la_solucion_exacta(tmp_path) -> None:
    """El Centro (0,02 s) y L'Aquila (0,005 s) en el mismo guion. Con un único
    Δt = 0,02 s el desplazamiento de L'Aquila salía un 15 % bajo."""
    pytest.importorskip("openseespy")
    ec = np.load(DATA / "el_centro_accel.npy") / 9.81
    aq = np.load(DATA / "laquila_accel.npy") / 9.81
    np.savetxt(tmp_path / "EC.txt", ec)
    np.savetxt(tmp_path / "AQ.txt", aq)
    out = generate_ida_script(IDAGenIn(sdof=_SDOF, records=["EC.txt", "AQ.txt"], scale_factors=[1.0],
                                       dt=0.005, gm_dt=[0.02, 0.005], npts=[10748, 2400]))
    (tmp_path / "ida.py").write_text(out.script, encoding="utf-8")
    subprocess.run([sys.executable, "ida.py"], cwd=tmp_path, check=True, timeout=60)
    for i, (a, dt) in enumerate([(ec, 0.02), (aq, 0.005)]):
        u = np.abs(np.loadtxt(tmp_path / f"ida_r{i}_s0.out")[:, 1]).max()
        assert u == pytest.approx(_exact_piecewise_linear_umax(a, dt, 0.759, 0.05, 4), rel=0.01)
