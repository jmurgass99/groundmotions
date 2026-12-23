"""Pendientes cerrados en la 1.4.0: ASCE 7, lectores con el formato real, copias
alteradas y ajuste espectral. Los valores esperados salen de fuentes externas o
de una solución exacta, nunca de la función que se prueba.

ASCE 7-16: tablas de S. K. Ghosh Associates (IBC 2018 y Suplemento 1),
https://www.skghoshassociates.com/blog/a-few-things-you-need-to-know-about-the-new-site-coefficients-in-asce-7-16/
y ejemplo resuelto de SkyCiv,
https://skyciv.com/docs/tech-notes/loading/asce-7-16-seismic-load-calculation-example/
"""
from __future__ import annotations

import numpy as np
import pytest
from scipy.signal import butter, sosfiltfilt

from groundmotions import SeismicRecord
from groundmotions.duplicates import find_duplicates
from groundmotions.exceptions import ParseError
from groundmotions.matching import spectral_match
from groundmotions.parsers import parse_at2, parse_esm
from groundmotions.spectra_codes import design_spectrum
from groundmotions.spectra_ec8 import EC8SpectrumInput, spectrum_array
from groundmotions.validation import EC8Validator

from test_correcciones_1_3_0 import DATA, _el_centro, _exact_piecewise_linear_umax

G = 9.80665


def _us(T: float, soil: str, ss: float, s1: float, **kw) -> float:
    return design_spectrum("US", 0.0, np.array([T]), soil, ss_g=ss, s1_g=s1, **kw)["Sa_m_per_s2"][0] / G


# --- ASCE 7 ------------------------------------------------------------------
_SS = (0.25, 0.5, 0.75, 1.0, 1.25, 1.5)
_S1 = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6)
_FA = {"A": (0.8,) * 6, "B": (0.9,) * 6, "C": (1.3, 1.3, 1.2, 1.2, 1.2, 1.2),
       "D": (1.6, 1.4, 1.2, 1.1, 1.0, 1.0)}
_FV = {"A": (0.8,) * 6, "B": (0.8,) * 6, "C": (1.5, 1.5, 1.5, 1.5, 1.5, 1.4),
       "D": (2.4, 2.2, 2.0, 1.9, 1.8, 1.7)}


@pytest.mark.filterwarnings("ignore:ASCE 7-16")
@pytest.mark.parametrize("soil", "ABCD")
@pytest.mark.parametrize("i", range(6))
def test_us_meseta_y_rama_de_velocidad_segun_tablas(soil: str, i: int) -> None:
    ss, s1 = _SS[i], _S1[i]
    sds, sd1 = 2 / 3 * _FA[soil][i] * ss, 2 / 3 * _FV[soil][i] * s1
    ts = sd1 / sds
    assert _us(0.9 * ts, soil, ss, s1) == pytest.approx(sds)
    assert _us(3.0, soil, ss, s1) == pytest.approx(sd1 / 3.0)


def test_us_reproduce_el_ejemplo_resuelto_de_portland() -> None:
    """Suelo C, S_1 = 0,402, S_DS = 0,708 (S_S = 0,708·1,5/1,2 = 0,885), R = 8:
    C_s = 0,0885 en la meseta, 0,0645 con T = 0,7792 s y T_0 = 0,114 s."""
    kw = dict(R_or_q=8.0, TL_s=16.0)
    assert _us(0.3, "C", 0.885, 0.402, **kw) == pytest.approx(0.0885, abs=5e-5)
    assert _us(0.7792, "C", 0.885, 0.402, **kw) == pytest.approx(0.0645, abs=5e-5)
    assert _us(0.114, "C", 0.885, 0.402, **kw) == pytest.approx(0.0885, abs=5e-5)
    assert _us(0.057, "C", 0.885, 0.402, **kw) == pytest.approx(0.7 * 0.0885, abs=2e-4)
    # T > T_L: S_D1·T_L/T²
    assert _us(20.0, "C", 0.885, 0.402, **kw) == pytest.approx(0.402 * 16 / 400 / 8, rel=1e-3)


@pytest.mark.parametrize("ss, s1", [(1.0, 0.1), (0.9, 0.1), (0.5, 0.2), (0.5, 0.15)])
def test_us_suelo_e_sin_valor_tabulado_exige_estudio(ss: float, s1: float) -> None:
    with pytest.raises(ValueError, match="11.4.8"):
        _us(1.0, "E", ss, s1)


def test_us_suelo_e_con_valor_tabulado() -> None:
    assert _us(0.3, "E", 0.75, 0.1) == pytest.approx(2 / 3 * 1.3 * 0.75)
    assert _us(3.0, "E", 0.75, 0.1) == pytest.approx(2 / 3 * 4.2 * 0.1 / 3)


def test_us_suelo_d_avisa_y_argumentos_incoherentes_se_rechazan() -> None:
    with pytest.warns(UserWarning, match="11.4.8"):
        _us(1.0, "D", 1.0, 0.4)
    with pytest.raises(ValueError, match="juntos"):
        design_spectrum("US", 0.2, ss_g=1.0)
    with pytest.raises(ValueError, match="solo se usan"):
        design_spectrum("CO", 0.2, ss_g=1.0, s1_g=0.4)


# --- Lectores ----------------------------------------------------------------
_PEER = ("PEER NGA STRONG MOTION DATABASE RECORD\n"
         "SUCESO 01/02/03, ESTACION, 090\n"
         "ACCELERATION TIME HISTORY IN UNITS OF G\n")


@pytest.mark.parametrize("npts_line", [
    "4    0.0100    NPTS, DT",                                      # NGA-West1
    "NPTS=   4, DT=   .0100 SEC,   0 POLE @    30.00000 HZ",
    "NPTS=      4, DT=   0.010 SEC          ",                      # NGA-West2
])
def test_at2_con_las_cabeceras_reales_de_peer(tmp_path, npts_line: str) -> None:
    """La primera cabecera no se leía y en las tres el evento era la línea de unidades."""
    f = tmp_path / "x.AT2"
    f.write_text(_PEER + npts_line + "\n  .1E+00 -.2E+00\n  .3E+00  .0E+00\n")
    r = parse_at2(f)
    assert r.accel.tolist() == [0.1, -0.2, 0.3, 0.0]
    assert r.dt == pytest.approx(0.01)
    assert r.metadata.event == "SUCESO 01/02/03, ESTACION, 090"


def _dyna(tmp_path, **kw):
    """Cabecera DYNA 1.2 con campos vacíos y ':' en los valores, como la de AFAD."""
    h = {"EVENT_TIME_HHMMSS": "17:55:11.00000", "MAGNITUDE_L": "", "MAGNITUDE_W": "6.8",
         "SAMPLING_INTERVAL_S": "0.01", "NDATA": "3", "UNITS": "cm/s^2", "PGA_CM/S^2": "98.0665",
         "HEADER_FORMAT": "DYNA 1.2", "DATA_TYPE": "Acceleration", "USER5": ""} | kw
    f = tmp_path / "x.asc"
    f.write_text("".join(f"{k}: {v}\n" for k, v in h.items()) + "0.0\n-98.0665\n49.0\n")
    return f


@pytest.mark.parametrize("unit", ["cm/s^2", "cm/sn2"])
def test_esm_cabecera_dyna(tmp_path, unit: str) -> None:
    r = parse_esm(_dyna(tmp_path, UNITS=unit))
    assert r.accel[1] == pytest.approx(-0.1)
    assert r.accel.size == 3 and r.metadata.Mw == 6.8


@pytest.mark.parametrize("kw", [{"UNITS": "ft/s2"}, {"UNITS": "m/s^2"}, {"DATA_TYPE": "Velocity"}])
def test_esm_rechaza_unidad_o_magnitud_incoherente(tmp_path, kw: dict) -> None:
    """Antes una unidad desconocida se leía como cm/s² y una velocidad como aceleración."""
    with pytest.raises(ParseError):
        parse_esm(_dyna(tmp_path, **kw))


# --- Copias alteradas ----------------------------------------------------------
def _copias() -> dict[str, SeismicRecord]:
    r = _el_centro()
    a, dt = r.accel, r.dt
    e = np.cumsum(a * a) / np.sum(a * a)
    i5, i95 = np.searchsorted(e, [0.05, 0.95])
    sos = butter(4, [0.1, 20.0], "band", fs=1 / dt, output="sos")
    fino = np.arange(0.0, (a.size - 1) * dt, dt / 4)
    def rec(x, h):
        return SeismicRecord(np.arange(x.size) * h, x)
    return {
        "recortada a D5-95": rec(a[i5:i95 + 1], dt),
        "filtrada": rec(sosfiltfilt(sos, a), dt),
        "remuestreada": rec(np.interp(fino, np.arange(a.size) * dt, a), dt / 4),
        "desplazada": rec(np.concatenate([np.zeros(500), a]), dt),
        "todo a la vez": rec(-2.0 * np.interp(fino, np.arange(a.size) * dt, sosfiltfilt(sos, a))[400:], dt / 4),
    }


@pytest.mark.parametrize("nombre", list(_copias()))
def test_copia_alterada_invalida_el_lote(nombre: str) -> None:
    assert find_duplicates([_el_centro(), _copias()[nombre]]) == {1: 0}


def test_registros_distintos_no_son_copias() -> None:
    """Ruido blanco independiente con la misma envolvente y una deriva común."""
    t = np.arange(4000) * 0.01
    env = np.exp(-((t - 10) / 6) ** 2)
    rng = np.random.default_rng(5)
    lote = [_el_centro()] + [SeismicRecord(t, env * rng.standard_normal(t.size) * 0.1 + 0.5) for _ in range(4)]
    assert find_duplicates(lote) == {}


# --- Ajuste espectral --------------------------------------------------------
def test_ajuste_convergido_cumple_la_tolerancia_con_la_solucion_exacta() -> None:
    """Antes declaraba converged=True con un error real del 19,5 % en T = 0,15 s."""
    a = np.load(DATA / "el_centro_accel.npy") / 9.81
    dt = 0.02
    T = np.array([0.1, 0.15, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5, 2.0])
    obj = spectrum_array(T, EC8SpectrumInput(ag_g=0.30, soil_class="B")) / G
    out = spectral_match(a, dt, T, obj, max_iter=10, tol=0.10)
    exacto = np.array([(2 * np.pi / x) ** 2 * _exact_piecewise_linear_umax(out.matched_accel, dt, x, 0.05, 10)
                       for x in T]) / 9.81
    assert np.max(np.abs(out.achieved_sa / exacto - 1)) < 0.01
    assert out.converged == bool(np.max(np.abs(exacto / obj - 1)) < 0.10)
