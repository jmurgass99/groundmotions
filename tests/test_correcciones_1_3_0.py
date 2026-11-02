"""Correcciones de la 1.3.0, cada una con su oráculo independiente.

Cada test dice qué devolvía el código antes y de dónde sale el valor esperado
(cálculo a mano en el comentario, solución cerrada o un método distinto del
que se prueba).
"""
from __future__ import annotations

import json
import math
import tomllib
from pathlib import Path

import numpy as np
import pytest

from groundmotions import SeismicRecord, ResponseSpectrum, __version__
from groundmotions.record import RecordMetadata

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "tests" / "data"
FIX = ROOT / "tests" / "fixtures"


def _el_centro() -> SeismicRecord:
    ag = np.load(DATA / "el_centro_accel.npy")          # m/s²
    dt = json.loads((DATA / "time_histories_meta.json").read_text())["el_centro"]["dt"]
    return SeismicRecord(time=np.arange(ag.size) * dt, accel=ag / 9.81)


def _exact_piecewise_linear_umax(ag_g: np.ndarray, dt: float, T: float,
                                 xi: float, n_fine: int) -> float:
    """|u|max por la recurrencia EXACTA para excitación lineal a trozos
    (Nigam y Jennings; Chopra, *Dynamics of Structures*, §5.2, localizador sin
    contrastar; coeficientes A..D'), sobre una
    malla h = dt/n_fine con a_g interpolada linealmente. Es un método
    distinto del Newmark β = 1/6 que se prueba; sin error de integración,
    solo el de muestrear el máximo cada h."""
    h = dt / n_fine
    t = np.arange(ag_g.size) * dt
    tf = np.arange(0.0, t[-1] + h / 2, h)
    p = -np.interp(tf, t, ag_g * 9.81)
    w = 2 * np.pi / T
    k = w * w
    s1 = math.sqrt(1 - xi * xi)
    wd = w * s1
    e = math.exp(-xi * w * h)
    s, c = math.sin(wd * h), math.cos(wd * h)
    A = e * (xi / s1 * s + c)
    B = e * s / wd
    C = (2 * xi / (w * h) + e * (((1 - 2 * xi * xi) / (wd * h) - xi / s1) * s
                                 - (1 + 2 * xi / (w * h)) * c)) / k
    D = (1 - 2 * xi / (w * h) + e * ((2 * xi * xi - 1) / (wd * h) * s
                                     + 2 * xi / (w * h) * c)) / k
    A1 = -e * (w / s1 * s)
    B1 = e * (c - xi / s1 * s)
    C1 = (-1 / h + e * ((w / s1 + xi / (h * s1)) * s + c / h)) / k
    D1 = (1 - e * (xi / s1 * s + c)) / (k * h)
    u = v = umax = 0.0
    for i in range(p.size - 1):
        u, v = (A * u + B * v + C * p[i] + D * p[i + 1],
                A1 * u + B1 * v + C1 * p[i] + D1 * p[i + 1])
        umax = max(umax, abs(u))
    return umax


# ---------------------------------------------------------------------------
# spectra.ResponseSpectrum
# ---------------------------------------------------------------------------
def test_sa_en_T_cero_es_la_pga_en_g() -> None:
    """Antes: Sa(T=0) = PGA·g = 3,421 «g» con El Centro (PGA 0,349 g), ×9,81."""
    rec = _el_centro()
    rs = ResponseSpectrum(rec, np.array([0.0, 0.5]))
    assert rs.Sa[0] == pytest.approx(rec.PGA(), rel=1e-12)
    assert rs.Sa[0] == pytest.approx(0.3487, abs=1e-3)


@pytest.mark.parametrize("T", [0.01, 0.02, 0.03, 0.05, 0.1, 0.2, 0.444, 1.0])
def test_espectro_estable_y_exacto_en_periodos_cortos(T: float) -> None:
    """β = 1/6 con Δt = 0,02 s divergía para Δt/T > 0,551: Sa = inf en
    T ≤ 0,03 s y 2,31 g en 0,036 s. Con subpasos h ≤ T/50 coincide con la
    solución exacta lineal a trozos a menos de 0,5 % (medido: ≤ 0,26 %)."""
    rec = _el_centro()
    sa = ResponseSpectrum(rec, np.array([T]), xi=0.05).Sa[0]
    n_fine = max(1, math.ceil(rec.dt / (T / 50)))
    exact = (2 * np.pi / T) ** 2 * _exact_piecewise_linear_umax(
        rec.accel, rec.dt, T, 0.05, n_fine) / 9.81
    assert np.isfinite(sa)
    assert sa == pytest.approx(exact, rel=5e-3)


def test_periodo_casi_nulo_tiende_a_la_pga() -> None:
    """Oscilador rígido: Sa(T → 0) → PGA (definición). T = 0,01 s, Δt = 0,02 s."""
    rec = _el_centro()
    assert ResponseSpectrum(rec, np.array([0.01])).Sa[0] == pytest.approx(rec.PGA(), rel=5e-3)


def test_sd_de_la_ficha_w00021_con_el_dt_nativo() -> None:
    """W00021: S_d(0,444 s, 5 %) = 3,79 cm con Δt interpolado a T/50. La
    1.2 daba 3,85 cm con el Δt nativo; ahora el subpaso es la misma regla."""
    rec = _el_centro()
    sd_cm = ResponseSpectrum(rec, np.array([0.444])).Sd[0] * 100
    assert sd_cm == pytest.approx(3.79, rel=0.01)


# ---------------------------------------------------------------------------
# export.selection_report
# ---------------------------------------------------------------------------
def test_informe_con_metadatos_desconocidos_no_revienta(tmp_path) -> None:
    """Un AT2 leído sin catálogo tiene Mw = Rjb = vs30 = None; antes
    `f"{m.Mw:.2f}"` lanzaba TypeError."""
    from groundmotions import export
    from groundmotions.parsers import parse_at2

    rec = parse_at2(FIX / "synthetic_peer.at2")
    assert rec.metadata.Mw is None
    out = export.selection_report([rec], [2.0], tmp_path / "sel.md")
    fila = [ln for ln in out.read_text(encoding="utf-8").splitlines()
            if ln.startswith("| 1 |")][0]
    assert fila.count("—") == 3
    assert f"{rec.PGA() * 2.0:.3f}" in fila


# ---------------------------------------------------------------------------
# parsers.csv_parser
# ---------------------------------------------------------------------------
def test_csv_unidad_desconocida_lanza_y_m_s2_con_superindice(tmp_path) -> None:
    """Antes «m/s²» (superíndice) y cualquier unidad desconocida se leían
    como g: 9,80665 m/s² salía como 9,81 g."""
    from groundmotions.parsers import parse_csv

    p = tmp_path / "r.csv"
    p.write_text("t,a\n0.00,0.0\n0.01,9.80665\n0.02,-4.903325\n", encoding="utf-8")
    assert parse_csv(p, unit="m/s²").PGA() == pytest.approx(1.0, rel=1e-12)
    assert parse_csv(p, unit="cm/s/s").PGA() == pytest.approx(0.01, rel=1e-12)
    with pytest.raises(ValueError, match="no reconocida"):
        parse_csv(p, unit="ft/s2")


# ---------------------------------------------------------------------------
# signal_processing.newmark_hall_spectrum
# ---------------------------------------------------------------------------
def test_newmark_hall_factores_esquinas_y_amortiguamiento() -> None:
    """Newmark y Hall (1982), mediana: α = c + d·ln(ξ%).
    ξ = 5 %: α_A = 3,21 − 0,68·ln 5 = 2,1156; α_V = 2,31 − 0,41·ln 5 = 1,6501;
    α_D = 1,82 − 0,27·ln 5 = 1,3855. Movimiento de referencia (PGA 1 g, PGV 121,92
    cm/s, PGD 91,44 cm): T_c = 2π·1,6501·1,2192/(2,1156·9,80665) = 0,6098 s,
    T_d = 2π·1,3855·0,9144/(1,6501·1,2192) = 3,957 s. Antes las esquinas
    estaban fijas en 0,5 y 4 s y `damping` no se usaba."""
    from groundmotions.signal_processing import (
        newmark_hall_amplification, newmark_hall_spectrum,
    )

    a = newmark_hall_amplification(0.05)
    assert a["A"] == pytest.approx(2.1156, abs=1e-4)
    assert a["V"] == pytest.approx(1.6501, abs=1e-4)
    assert a["D"] == pytest.approx(1.3855, abs=1e-4)
    g = 9.80665
    Tc = 2 * math.pi * a["V"] * 1.2192 / (a["A"] * g)
    Td = 2 * math.pi * a["D"] * 0.9144 / (a["V"] * 1.2192)
    assert Tc == pytest.approx(0.6098, abs=1e-3)
    assert Td == pytest.approx(3.957, abs=2e-3)
    sa = newmark_hall_spectrum(np.array([0.02, 0.3, Tc * 0.9999, Tc * 1.0001, 2.0,
                                         Td * 0.9999, Td * 1.0001, 40.0]),
                               PGA_g=1.0, PGV_cm_s=121.92, PGD_cm=91.44)
    assert sa[0] == pytest.approx(g)                       # T < 1/33 s: PGA
    assert sa[1] == pytest.approx(a["A"] * g)              # meseta
    assert sa[2] == pytest.approx(sa[3], rel=1e-3)         # continuo en T_c
    assert sa[4] == pytest.approx(2 * math.pi / 2.0 * a["V"] * 1.2192)
    assert sa[5] == pytest.approx(sa[6], rel=1e-3)         # continuo en T_d
    assert sa[7] == pytest.approx((2 * math.pi / 40.0) ** 2 * 0.9144)  # S_d = PGD
    # Más amortiguamiento, menos amplificación: ξ = 2 % → α_A = 3,21 − 0,68·ln 2
    assert newmark_hall_amplification(0.02)["A"] == pytest.approx(2.7387, abs=1e-4)
    sa2 = newmark_hall_spectrum(np.array([0.3]), 1.0, 121.92, 91.44, damping=0.02)
    assert sa2[0] == pytest.approx(2.7387 * g, rel=1e-4)


# ---------------------------------------------------------------------------
# validation.EC8Validator — condición (b) de EN 1998-1 §3.2.3.1.2(4)
# ---------------------------------------------------------------------------
def _lote_fuerte() -> list[SeismicRecord]:
    t = np.arange(3000) * 0.01
    out = []
    for k in range(3):
        rng = np.random.default_rng(100 + k)
        a = rng.normal(0.0, 0.9, t.size) * np.exp(-t / 15.0)
        out.append(SeismicRecord(time=t, accel=a, metadata=RecordMetadata(name=f"R{k}")))
    return out


def test_ec8_pga_media_menor_que_ags_tumba_el_lote() -> None:
    """Mismo lote, mismo 90 %: solo cambia a_g·S. La 1.2 no miraba la PGA
    media y daba `all_criteria_ok = True` en los dos casos."""
    from groundmotions.validation import EC8Validator

    recs = _lote_fuerte()
    T = np.linspace(0.05, 4.0, 40)
    Se = np.full_like(T, 0.30)
    mean_pga = float(np.mean([r.PGA() for r in recs]))
    ok = EC8Validator(T1=0.5, target_T=T, target_Se=Se, agS_g=0.5 * mean_pga
                      ).validate(recs, [1.0] * 3)
    ko = EC8Validator(T1=0.5, target_T=T, target_Se=Se, agS_g=1.5 * mean_pga
                      ).validate(recs, [1.0] * 3)
    assert ok["cr2_mean_90pct_ok"] and ko["cr2_mean_90pct_ok"]
    assert ok["cr4_mean_pga_g"] == pytest.approx(mean_pga, abs=1e-4)
    assert ok["all_criteria_ok"] is True
    assert ko["cr4_mean_pga_ok"] is False and ko["all_criteria_ok"] is False


def test_ec8_ags_extrapolado_del_objetivo_es_exacto_en_la_rampa() -> None:
    """Sin `agS_g`, se extrapola a T = 0 la recta de los dos primeros puntos.
    EC8 Tipo 1, suelo B, a_g = 0,20 g: Se(0) = a_g·S = 0,20·1,2 = 0,24 g, y la
    rama 0–T_B es lineal, así que la extrapolación es exacta."""
    from groundmotions.spectra_ec8 import EC8SpectrumInput, spectrum_array
    from groundmotions.validation import EC8Validator

    T = np.linspace(0.01, 4.0, 200)
    Se = spectrum_array(T, EC8SpectrumInput(ag_g=0.20, soil_class="B")) / 9.80665
    v = EC8Validator(T1=0.5, target_T=T, target_Se=Se)
    agS, fuente = v._agS()
    assert agS == pytest.approx(0.24, rel=1e-9)
    assert "extrapolación" in fuente


# ---------------------------------------------------------------------------
# Metadatos: None = desconocido (ESM, flat-file, catálogos, filtro)
# ---------------------------------------------------------------------------
def _esm(tmp_path, extra: str = "") -> Path:
    p = tmp_path / "rec.asc"
    p.write_text(
        "EVENT_NAME: TEST\nNETWORK: IT\nSTATION_CODE: XYZ\n"
        "EPICENTRAL_DISTANCE_KM: 12.5\n" + extra +
        "SAMPLING_INTERVAL_S: 0.01\nNDATA: 4\nUNITS: cm/s^2\n"
        "0.0\n980.665\n-490.3325\n0.0\n", encoding="utf-8")
    return p


def test_esm_sin_campos_no_fabrica_ceros_ni_sustitutos(tmp_path) -> None:
    """Antes: Mw = 0, vs30 = 0, Rjb = distancia epicentral (12,5) y Rrup = Rjb."""
    from groundmotions.parsers import parse_esm

    m = parse_esm(_esm(tmp_path)).metadata
    assert (m.Mw, m.Rjb, m.Rrup, m.vs30) == (None, None, None, None)
    rec = parse_esm(_esm(tmp_path, "JOYNER_BOORE_DISTANCE_KM: 3.0\nMAGNITUDE_W: 6.1\n"))
    assert rec.metadata.Rjb == 3.0 and rec.metadata.Rrup is None
    assert rec.metadata.Mw == 6.1
    assert rec.PGA() == pytest.approx(1.0, rel=1e-12)      # 980,665 cm/s² = 1 g


def test_flatfile_celda_vacia_es_desconocida_y_no_se_pierde_la_fila(tmp_path) -> None:
    """Antes: celda vacía → 0.0, y una fila con Mw vacío perdía TODO su
    metadato al cargar (se usaba solo si había Mw)."""
    from groundmotions.database import LocalDatabase, write_flatfile
    from groundmotions.parsers import write_at2

    rec = SeismicRecord.synthetic(duration=2.0, dt=0.01, PGA_g=0.2, seed=3)
    write_at2(rec, tmp_path / "A.AT2")
    write_flatfile(tmp_path / "metadata.csv", [
        {"name": "A", "filename": "A.AT2", "format": "at2", "Rjb": "8.5",
         "vs30": "450", "event": "Ev"},
    ])
    db = LocalDatabase(tmp_path)
    m = db.load("A").metadata
    assert m.Mw is None and m.Rrup is None
    assert m.Rjb == 8.5 and m.vs30 == 450.0 and m.event == "Ev"
    assert m.PGA_g == pytest.approx(0.2, rel=1e-6)


def test_filtro_rjb_cero_es_un_dato_de_campo_cercano() -> None:
    """Rjb = 0: estación sobre la proyección de la rotura. Antes se tomaba
    por desconocido y pasaba un filtro Rjb ≥ 10 km."""
    from groundmotions.filter import RecordFilter

    f = RecordFilter(Rjb_min=10.0, Rjb_max=50.0)
    m = RecordMetadata(name="NF", Mw=6.3, Rjb=0.0, Rrup=4.6, vs30=700.0)
    assert f.matches(m) is False
    assert f.unknown_criteria(m) == ()
    assert f.matches(RecordMetadata(name="U", Mw=6.3)) is True   # desconocido no filtra


def test_catalogos_no_copian_rrup_en_rjb_ni_inventan_registros(tmp_path) -> None:
    from groundmotions.catalogs import (
        PEER_NGA_TOP, load_hw1_record, load_laquila, load_peer_at2,
    )

    m = load_peer_at2(FIX / "synthetic_peer.at2", entry=PEER_NGA_TOP[0]).metadata
    assert m.Rjb is None and m.Rrup == PEER_NGA_TOP[0].Rrup_km
    assert load_laquila().metadata.Rjb is None
    sint = load_hw1_record(0)
    assert sint.metadata.Rjb is None and "synthetic" in sint.metadata.database
    with pytest.raises(FileNotFoundError):
        load_hw1_record(0, path=tmp_path / "no_existe.AT2")


def test_renadic_componente_inexistente_lanza() -> None:
    """El fixture tiene 3 componentes (ax, ay, az); antes component=5 daba la 0."""
    from groundmotions.catalogs import load_renadic_dat

    assert load_renadic_dat(FIX / "synthetic_renadic.dat", component=2).accel.size > 0
    with pytest.raises(ValueError, match="component=5"):
        load_renadic_dat(FIX / "synthetic_renadic.dat", component=5)


# ---------------------------------------------------------------------------
# Espectros por norma: clase de suelo desconocida
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("code, soil", [("EU", "Ce"), ("SG", "b"), ("US", "F"), ("CO", "S1")])
def test_clase_de_suelo_desconocida_lanza(code: str, soil: str) -> None:
    """Antes EU/SG la cambiaban por B y US/CO usaban F_a = 1,2, F_v = 1,5."""
    from groundmotions.spectra_codes import design_spectrum

    with pytest.raises(ValueError, match="soil_class"):
        design_spectrum(code, ag_g=0.25, soil_class=soil)


# ---------------------------------------------------------------------------
# sap_bridge.apply_spectrum_to_model
# ---------------------------------------------------------------------------
def test_aplicar_espectro_conserva_todo_el_modelo() -> None:
    """Antes el modelo se reconstruía con 11 campos legacy y se perdían
    plantas, combinaciones, proyecto... sin aviso."""
    from groundmotions._common.model import (
        LoadCase, LoadCombination, LoadPattern, MassSource, Model, Node, Project, Story,
    )
    from groundmotions.sap_bridge import apply_spectrum_to_model

    ms = MassSource(from_patterns=(("DEAD", 1.0),))
    model = Model(
        nodes=(Node("N1", 0, 0, 0), Node("N2", 0, 0, 3)),
        patterns=(LoadPattern("DEAD", "Dead", 1.0),),
        mass_source=ms,
        cases=(LoadCase("DEAD", "LinearStatic", (("DEAD", 1.0),)),
               LoadCase("MODAL", "Modal", (), mass_source=ms)),
        project=Project(name="P1", code="EC8"),
        stories=(Story("PB", 0.0), Story("P1", 3.0)),
        combinations=(LoadCombination("ELU", (("DEAD", 1.35),)),),
    )
    out = apply_spectrum_to_model(model, "EC8_B", (0.0, 1.0), (0.3, 0.3), case_name="RS_X")
    assert out.project == model.project
    assert out.stories == model.stories
    assert out.combinations == model.combinations
    assert [c.name for c in out.cases] == ["DEAD", "MODAL", "RS_X"]


# ---------------------------------------------------------------------------
# Versión única y API
# ---------------------------------------------------------------------------
def test_version_unica() -> None:
    """Antes: pyproject 1.0.0, __version__ 1.2.0, FastAPI 1.2.0 fijo."""
    py = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert py["project"]["version"] == __version__ == "1.3.1"
    pytest.importorskip("fastapi")
    from groundmotions.api.app import create_app

    assert create_app().version == __version__


def test_api_candidato_sin_metadatos_queda_desconocido() -> None:
    """Antes CandidateMeta rellenaba Mw 6,5 / Rjb 20 / vs30 360 por defecto."""
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    from groundmotions.api.app import create_app

    T = np.linspace(0.05, 3.0, 30).tolist()
    r = TestClient(create_app()).post("/api/records/select", json={
        "candidates": [{"seed": 1}, {"seed": 2, "Mw": 7.0}],
        "target_T": T, "target_Sa": [0.5] * len(T), "n_select": 2,
        "Mw_min": 6.0, "Mw_max": 7.5,
    })
    assert r.status_code == 200
    mws = sorted((s["Mw"] for s in r.json()["selected"]), key=lambda x: (x is not None, x))
    assert mws == [None, 7.0]


# ---------------------------------------------------------------------------
# streamlit_viewer.py
# ---------------------------------------------------------------------------
def test_visor_usa_el_espectro_del_paquete_y_exige_dt() -> None:
    """El integrador propio del visor daba Sa(0,1 s) = 0,002 m/s² para El
    Centro (el paquete: 4,985); además inventaba dt = 0,01 s."""
    pytest.importorskip("streamlit")
    pytest.importorskip("matplotlib")
    import importlib.util

    from groundmotions.services.spectrum import ResponseSpectrumInput, build_response_spectrum

    spec = importlib.util.spec_from_file_location("streamlit_viewer", ROOT / "streamlit_viewer.py")
    sv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sv)
    ag = np.load(DATA / "el_centro_accel.npy")
    T = np.array([0.1, 0.5])
    ref = build_response_spectrum(ResponseSpectrumInput(tuple(ag), 0.02, tuple(T))).PSa
    assert np.allclose(sv.response_spectrum(ag, 0.02, T), ref)
    assert sv.response_spectrum(ag, 0.02, T)[0] == pytest.approx(4.985, abs=0.01)
    with pytest.raises(ValueError, match="dt"):
        sv.parse_record("0.1\n0.2\n0.3\n")
    t, a, dt = sv.parse_record("# dt = 0.005\n0.1\n0.2\n0.3\n")
    assert dt == 0.005 and t[-1] == pytest.approx(0.01)


# ---------------------------------------------------------------------------
# parsers.at2: ida y vuelta de la descripción
# ---------------------------------------------------------------------------
def test_at2_escrito_y_releido_conserva_la_descripcion(tmp_path) -> None:
    """`parse_at2` lee como evento la línea anterior a NPTS; `write_at2`
    ponía allí «Generated by GroundMotions (SF=…)» y la descripción se perdía."""
    from groundmotions.parsers import parse_at2, write_at2

    rec = SeismicRecord.synthetic(duration=1.0, dt=0.01, PGA_g=0.1, seed=7)
    p = write_at2(rec, tmp_path / "x.AT2", description="Imperial Valley 1940, El Centro NS")
    back = parse_at2(p)
    assert back.metadata.event == "Imperial Valley 1940, El Centro NS"
    assert back.accel.size == rec.accel.size and back.dt == pytest.approx(0.01)


# ---------------------------------------------------------------------------
# cross_correlation.cross_correlate con longitudes distintas
# ---------------------------------------------------------------------------
def test_correlacion_de_senales_de_distinta_longitud_no_pasa_de_uno() -> None:
    """Se normalizaba cada señal con su longitud y después se recortaba: El
    Centro frente a sus primeros 25 s daba max_corr = +1,40. Sobre el tramo
    común las dos señales son idénticas, así que el coeficiente es 1."""
    from groundmotions.cross_correlation import cross_correlate

    a = _el_centro().accel
    r = cross_correlate(a, a[:1250], 0.02)
    assert r.max_corr == pytest.approx(1.0, abs=1e-9)
    assert r.lag_samples == 0 and r.is_duplicate


# ---------------------------------------------------------------------------
# api.endpoints_match: el endpoint registrado respondía siempre 422
# ---------------------------------------------------------------------------
def test_endpoint_spectral_match_registrado_responde() -> None:
    """Con `from __future__ import annotations` FastAPI no resolvía la clase
    local `MatchPayload` y pedía `payload` como parámetro de consulta (422).
    Sin registrar sigue sin existir (404)."""
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    from groundmotions.api.app import create_app
    from groundmotions.api.endpoints_match import register_spectral_match_endpoint

    a = (0.1 * np.sin(np.arange(1000) * 0.2)).tolist()
    body = {"accelerogram": a, "dt_s": 0.01, "periods": [0.2, 0.5], "target_Sa": [0.3, 0.3]}
    app = create_app()
    assert TestClient(app).post("/api/records/spectral-match", json=body).status_code == 404
    register_spectral_match_endpoint(app)
    r = TestClient(app).post("/api/records/spectral-match", json=body)
    assert r.status_code == 200, r.text
    assert r.json()["scale_factor"] > 0
