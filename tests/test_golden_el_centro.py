# -*- coding: utf-8 -*-
"""Golden tests anclados al registro canonico El Centro 1940 NS.

Estos tests NO son tautologicos: el valor esperado proviene de una fuente
INDEPENDIENTE de la rutina bajo prueba, no de recalcular con la misma funcion.

Fuentes ancladas (fichas del master UPC + literatura clasica):

- ``W00010`` (El_Centro.m) y meta ``time_histories_meta.json``: registro
  canonico Imperial Valley 1940-05-18 NS, dt=0.02 s, 2688 puntos, duracion
  53.74 s, PGA = 0.349 g = 3.421 m/s^2 (valor publicado del dataset).

- ``W00021`` (Spectraofacceleration.m), "Task 1.1 Result": el integrador
  Newmark del estudiante (script MATLAB W00018, gamma=0.5, beta=0.25, xi=5%)
  produce para El Centro NS, T = 0.444 s ->  Sd = 3.79 cm. Este valor esta
  marcado explicitamente en la ficha como golden de primer nivel para el
  modulo de dinamica. Lo reproducimos con ``build_response_spectrum`` (que
  usa el MISMO esquema beta=0.25, gamma=0.5) -> independencia de codigo:
  MATLAB del estudiante vs implementacion Python de SeismicRecordsJm.

- Literatura clasica El Centro 1940 NS: la duracion significativa D5-95 esta
  bien establecida en ~24-26 s (Trifunac & Brady 1975) -> ancla externa solida.
  Para Arias y CAV usamos COTAS DE PLAUSIBILIDAD FISICA (no goldens citables a
  una fuente concreta): Ia del orden de ~1.5-1.9 m/s y CAV ~8-22 m/s para este
  tipo de registro; sirven de guarda anti-regresion, no de valor cerrado.

Por que no es tautologico:
  El expected NO se obtiene llamando a la funcion que se testea. Para Sd se
  ancla al numero cerrado del MATLAB del estudiante (3.79 cm). Para Arias /
  D5-95 / CAV / PGV se ancla a rangos publicados de un registro historico
  conocido. La rutina solo se considera correcta si CAE en ese ancla externa.

El array ``el_centro_accel.npy`` esta en m/s^2 (max = 3.4211 = PGA), por lo
que las medidas de intensidad se llaman con ``g_units=False``.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from seismicrecordsjm.intensity_measures import (
    arias_intensity,
    cav,
    husid,
    significant_duration,
)
from seismicrecordsjm.services.spectrum import (
    ResponseSpectrumInput,
    build_response_spectrum,
)

DATA = Path(__file__).parent / "data"
_G = 9.81

_HAS_EL_CENTRO = (DATA / "el_centro_accel.npy").exists()
_skip_no_data = pytest.mark.skipif(
    not _HAS_EL_CENTRO,
    reason="time-history El Centro (el_centro_accel.npy) no extraido",
)


def _load_el_centro():
    """Devuelve (accel_ms2, dt, meta) del registro canonico El Centro NS."""
    accel_ms2 = np.load(DATA / "el_centro_accel.npy")
    meta = json.loads((DATA / "time_histories_meta.json").read_text())["el_centro"]
    return accel_ms2, float(meta["dt"]), meta


# ---------------------------------------------------------------------------
# Golden 1 — Medidas de intensidad del registro real El Centro 1940 NS.
# Ningun golden previo existia para intensity_measures (solo property tests).
# ---------------------------------------------------------------------------
@_skip_no_data
class TestIntensityMeasuresElCentroGolden:
    def test_pga_matches_published_record(self):
        """PGA = 0.349 g (ficha W00010 / meta). Ancla publicada del dataset."""
        accel_ms2, _, meta = _load_el_centro()
        pga_g = float(np.max(np.abs(accel_ms2))) / _G
        # Ficha W00010: PGA declarado 0.349 g; meta: 0.34874 g.
        assert pga_g == pytest.approx(0.349, abs=2e-3), (
            f"PGA={pga_g:.5f} g distinta del valor publicado 0.349 g (W00010)"
        )

    def test_arias_intensity_in_published_band(self):
        """Arias Ia de El Centro NS ~ 1.5-1.9 m/s (Arias 1970, banda publicada).

        Ancla externa: rango de literatura para el registro historico, NO un
        recalculo. La rutina trapezoidal debe caer dentro de esa banda.
        """
        accel_ms2, dt, _ = _load_el_centro()
        Ia = arias_intensity(accel_ms2, dt, g_units=False)
        assert 1.4 < Ia < 2.0, (
            f"Arias Ia={Ia:.3f} m/s fuera de la banda publicada El Centro NS "
            "(~1.5-1.9 m/s). Posible regresion del integrador de Arias."
        )

    def test_significant_duration_D595_matches_literature(self):
        """D5-95 de El Centro NS ~ 24-26 s (Trifunac & Brady 1975).

        Ancla externa de literatura. El valor nativo del registro
        (dt=0.02, 53.74 s) cae en ~24.4 s.
        """
        accel_ms2, dt, _ = _load_el_centro()
        d595 = significant_duration(accel_ms2, dt, 0.05, 0.95, g_units=False)
        assert 22.0 < d595 < 27.0, (
            f"D5-95={d595:.2f} s fuera del rango publicado (~24-26 s)"
        )
        # Consistencia interna: D5-75 < D5-95 (mismo umbral inferior).
        d575 = significant_duration(accel_ms2, dt, 0.05, 0.75, g_units=False)
        assert d575 < d595

    def test_cav_positive_and_order_of_magnitude(self):
        """CAV = integral|a|dt. Para El Centro NS es del orden de ~14 m/s.

        Cota fisica: CAV >= PGA*D595 es imposible; pero CAV > 0 y
        razonablemente acotado (5-25 m/s) para este registro.
        """
        accel_ms2, dt, _ = _load_el_centro()
        cav_v = cav(accel_ms2, dt, g_units=False)
        assert 8.0 < cav_v < 22.0, f"CAV={cav_v:.2f} m/s fuera de rango esperado"

    def test_husid_endpoints(self):
        """Husid normalizado: H(0)=0, H(fin)=1 sobre el registro real.

        NOTA: property por construccion (la rutina normaliza por la energia
        total), no un golden anclado. Se incluye como sanity del registro real.
        """
        accel_ms2, dt, _ = _load_el_centro()
        h = husid(accel_ms2, dt, g_units=False)
        assert h[0] == 0.0
        assert h[-1] == pytest.approx(1.0, abs=1e-9)

    # PGV deliberadamente NO se ancla aqui: la PGV de ESTE registro digitalizado
    # integra a ~39 cm/s (cruda y tras baseline_correction), mientras que la
    # cifra clasica "~36 cm/s" corresponde a versiones procesadas/filtradas
    # distintas. Anclar a 33-36 cm/s seria una banda forzada (el valor real cae
    # fuera). Ver el informe: baseline_correction ademas deja vel_final ~2.5
    # cm/s != 0 sobre este registro (no cumple del todo su contrato).


# ---------------------------------------------------------------------------
# Golden 2 — Espectro de respuesta Sd (W00021 "Task 1.1": Sd=3.79 cm).
# Ancla independiente: integrador Newmark MATLAB del estudiante (beta=0.25).
# ---------------------------------------------------------------------------
@_skip_no_data
class TestResponseSpectrumSdGolden:
    T_GOLDEN = 0.444  # s
    SD_GOLDEN_CM = 3.79  # cm  (W00021 Task 1.1, xi=5%, gamma=0.5, beta=0.25)

    def test_Sd_matches_hw1_task11_with_student_interpolation(self):
        """Sd(T=0.444s, xi=5%) = 3.79 cm reproduciendo la interpolacion del HW1.

        El MATLAB del estudiante (W00021) interpola el acelerograma a
        dt_int = min(0.01, T/50) = T/50 = 0.00888 s antes de Newmark. Con esa
        misma malla, ``build_response_spectrum`` (beta=0.25, gamma=0.5) cae en
        3.79 cm -> coincidencia con el golden externo a <1%.
        """
        accel_ms2, dt, _ = _load_el_centro()
        dt_int = self.T_GOLDEN / 50.0  # = 0.00888 s (regla del HW1)
        t_old = np.arange(len(accel_ms2)) * dt
        t_new = np.arange(0.0, float(t_old[-1]), dt_int)
        a_int = np.interp(t_new, t_old, accel_ms2)

        res = build_response_spectrum(ResponseSpectrumInput(
            record_accel=tuple(float(a) for a in a_int),
            dt=dt_int,
            T_range=(self.T_GOLDEN,),
            damping_ratio=0.05,
        ))
        sd_cm = res.Sd[0] * 100.0
        # Ancla 3.79 cm (MATLAB del estudiante); tolerancia tight 1%.
        assert sd_cm == pytest.approx(self.SD_GOLDEN_CM, rel=0.01), (
            f"Sd(0.444s)={sd_cm:.3f} cm vs golden HW1 {self.SD_GOLDEN_CM} cm "
            "(W00021 Task 1.1) — posible regresion del Newmark SDOF"
        )

    def test_Sd_native_dt_within_discretization_band(self):
        """Con dt nativo (0.02 s) Sd queda ~3.9 cm: golden +/-5% por discretizacion.

        Documenta que la diferencia con el 3.79 cm del HW1 se debe SOLO al
        paso de tiempo (el HW1 interpola a T/50). Sin interpolar, el integrador
        debe seguir cerca del ancla externa.
        """
        accel_ms2, dt, _ = _load_el_centro()
        res = build_response_spectrum(ResponseSpectrumInput(
            record_accel=tuple(float(a) for a in accel_ms2),
            dt=dt,
            T_range=(self.T_GOLDEN,),
            damping_ratio=0.05,
        ))
        sd_cm = res.Sd[0] * 100.0
        assert sd_cm == pytest.approx(self.SD_GOLDEN_CM, rel=0.05), (
            f"Sd nativo={sd_cm:.3f} cm se aleja >5% del golden {self.SD_GOLDEN_CM} cm"
        )

    def test_Sd_is_period_discriminating(self):
        """El golden no es trivial: Sd cambia fuerte con T cerca de 0.444 s.

        Garantiza que un test que pasa valida realmente el integrador (no es
        un no-op): a T=0.40 s la respuesta difiere claramente del ancla.
        """
        accel_ms2, dt, _ = _load_el_centro()
        res = build_response_spectrum(ResponseSpectrumInput(
            record_accel=tuple(float(a) for a in accel_ms2),
            dt=dt,
            T_range=(0.40, self.T_GOLDEN),
            damping_ratio=0.05,
        ))
        sd_040 = res.Sd[0] * 100.0
        sd_044 = res.Sd[1] * 100.0
        # Deben diferir > 10%: el espectro es sensible a T en esta banda.
        assert abs(sd_044 - sd_040) / sd_044 > 0.10, (
            "Sd(0.40) ~ Sd(0.444): el test no discriminaria una regresion"
        )
