# Changelog

## 1.4.0 — 2026-12-23

Tablas y ecuaciones de NSR-10 leídas en el Título A (Decreto Final 2010-01-13) publicado por la Sociedad Colombiana
de Geotecnia. Las tablas de sitio y C_s de ASCE 7-16 y las condiciones de EN 1998-1 (90 % en [0,2T1; 2T1], tres
registros, a_g·S) se han contrastado con fuentes secundarias, no con el texto de las normas.

### Corregido
- `design_spectrum("CO", …)`: F_a y F_v eran fijos por suelo y T_L = 4 s. Ahora F_a(A_a) y F_v(A_v) salen de las tablas
  A.2.4-3 y A.2.4-4 y T_L = 2,4·F_v. Suelo E, meseta: el valor anterior era un 32 % menor con A_a = 0,1 y un 89 %
  mayor con A_a = 0,4. Nuevo argumento `av_g` (A_v).
- `design_spectrum("US", …)` ignoraba `importance`. Ahora multiplica (C_s = S_DS/(R/I_e)).
- `design_spectrum("US", …)`: F_a y F_v eran fijos por clase. Ahora salen de las tablas 11.4-1 y 11.4-2 de ASCE 7-16, y
  `ss_g`, `s1_g` y `TL_s` dan el espectro del sitio. Reproduce un ejemplo publicado (C_s = 0,0885 y 0,0645).
- `matching.spectral_match` y `spectral_matching.match_to_target` medían Sa con un Newmark al Δt del registro y daban
  «convergido» con un error real del 19,5 %. Ahora usan `ResponseSpectrum`; en el mismo ejemplo el error es del 9,4 %.
- `parse_at2` no leía la cabecera de NGA-West1 («4096 0.0100 NPTS, DT») y en los ficheros de PEER tomaba por evento la
  línea de unidades.
- `parse_esm` leía como cm/s² cualquier unidad desconocida y como aceleración un fichero de velocidad. Ahora
  `ParseError`, también si el pico no coincide con el de la cabecera (`PGA_CM/S^2`).
- `EC8Validator` y `ASCE7Validator` recortaban el rango a [0,05; 4] s. Ahora comprueban [0,2T1; 2T1] completo.
- El mismo registro repetido contaba como varios acelerogramas. Los validadores cuentan formas de onda distintas y
  rechazan el lote con repetidos (`no_duplicates_ok`, `n_unique_records`); `RecordSelector` los omite
  (`duplicates_skipped`). Nuevo módulo `duplicates`, que también reconoce copias recortadas, filtradas,
  remuestreadas o desplazadas (correlación ≥ 0,90; entre nueve registros reales distintos el máximo fue 0,41).
- `generate_ida_script` usaba un único Δt para todos los registros. `gm_dt` y `npts` admiten una lista por registro.
- `parse_at2` y `parse_esm` aceptaban sin aviso ficheros con menos datos que NPTS/NDATA. Ahora `ParseError`.
- Visor `web/`: Sa era una fórmula recortada sin relación con la señal (0,35 g en T = 4 s con PGA 0,35 g) e I_a salía
  unas 96 veces menor (a en g en vez de m/s²). Ahora integra el oscilador; la señal sigue siendo de demostración.
  `npm run build` fallaba en la comprobación de tipos. El CI prueba y compila el visor.

### Cambios incompatibles
- `IDAGenIn.gm_dt` es obligatorio (antes 0,01 s supuesto).
- `design_spectrum("US", …)` lanza `ValueError` en suelo E donde la tabla exige estudio de sitio y avisa en suelo D con
  S_1 ≥ 0,2 g.
- Los validadores lanzan `ValueError` si el espectro objetivo no cubre [0,2T1; 2T1].

## 1.3.1 — 2026-11-02

Fuente: Tabla 6.4 de AS 1170.4-2007 tal como la recoge la ayuda de RAM Structural System (fuente secundaria;
la norma no se ha consultado).

### Corregido
- `design_spectrum("AU", …)`: la forma espectral era propia (rampa hasta 3,3·C_h, rama 2,75·C_h/T, C_h = 0,8-1,9
  por clase) y no seguía la Tabla 6.4. Ahora C_h(T) es el de la tabla para las clases Ae-Ee: rampa a + b·T hasta
  0,1 s, meseta (2,35 / 2,94 / 3,68), rama c/T hasta 1,5 s y d/T² después. Clase Ce: meseta 4,29 → 3,68
  (−14 %). Nuevos `AS1170_4_TABLE_6_4` y `as1170_4_spectral_shape` en `_common.seismic_spectra`.

## 1.3.0 — 2026-11-01

### Corregido
- `spectra.ResponseSpectrum`: para `T <= 0` devolvía `PGA·g` (m/s²) dentro de un array en g. El Centro: Sa(0) = 3,421 «g» con PGA 0,349 g (×9,81). Ahora Sa(0) = PGA en g.
- `spectra.ResponseSpectrum`: el Newmark de aceleración lineal (β = 1/6) es condicionalmente estable (Δt/T ≤ 0,551) y se integraba con el Δt del registro. El Centro (Δt = 0,02 s): Sa = `inf` para T ≤ 0,03 s, 2,31 g en T = 0,036 s y 0,66 g en 0,04 s (exacto: 0,358 y 0,363 g). Ahora el paso se subdivide hasta h ≤ T/50 con a_g interpolada linealmente (la regla de la ficha W00021); frente a la solución exacta para excitación lineal a trozos la diferencia es ≤ 0,26 % de 0,01 a 2 s, y S_d(0,444 s) pasa de 3,85 a 3,78 cm (ficha: 3,79 cm). Para T ≥ 50·Δt no cambia nada. Afecta a todo lo que usa este motor: escalado, selección, validadores y gráficos.
- `validation.EC8Validator`: faltaba una de las tres condiciones obligatorias de EN 1998-1 §3.2.3.1.2(4): la media de las aceleraciones de periodo cero (PGA) de los registros escalados no puede ser menor que a_g·S. Ahora es el criterio `cr4_mean_pga_ok`, entra en `all_criteria_ok` y en `mandatory_criteria`; a_g·S se pasa con `agS_g` o se lee del espectro objetivo (Se(0) o extrapolación lineal de la rama 0–T_B, exacta en EC8) y la salida dice de dónde salió. `tests/test_ec8_obligatorio_vs_recomendado.py` se actualiza a las tres condiciones.
- `export.selection_report`: formateaba `Mw`, `Rjb` y `vs30` con `:.2f`; con cualquier registro leído sin catálogo (metadatos `None`) lanzaba `TypeError`. Ahora escribe «—».
- `parsers.csv_parser`: una unidad no reconocida se leía como g. «m/s²» con superíndice (la grafía del propio docstring) multiplicaba la aceleración por 9,81. Ahora admite `²` y `/s/s` y lanza `ValueError` con cualquier otra unidad; el docstring decía que la unidad se autodetectaba y no es así.
- `signal_processing.newmark_hall_spectrum`: las esquinas estaban fijas en 0,5 s y 4 s (el espectro saltaba en 0,5 s: con PGA 1 g y PGV 122 cm/s, de 2,12 g a 2,58 g), la rampa 1/33–1/8 s era lineal y `damping` no se usaba. Ahora T_c y T_d salen de las intersecciones de α_A·PGA, ω·α_V·PGV y ω²·α_D·PGD, las rampas son log-log, el tramo 10–33 s lleva S_d a PGD y los factores dependen del amortiguamiento y del percentil (50 % u 84,1 %) con α = c + d·ln(ξ %). Nueva función `newmark_hall_amplification`.
- Metadatos inventados (el paquete ya había decidido que lo desconocido es `None`, no 0):
  - `parsers.esm`: Mw, vs30 y distancias ausentes eran 0,0; Rjb tomaba la distancia epicentral y Rrup copiaba Rjb. Ahora `None` y sin sustitutos.
  - `database`: una celda vacía del flat-file era 0,0, y una fila con Mw vacío perdía todo su metadato al cargar el registro. Ahora `None` y la fila se usa si trae cualquier dato sismológico; la PGA se mide si falta.
  - `catalogs.load_peer_at2`, `load_laquila` y `load_hw1_record` copiaban Rrup en Rjb (Rjb ≤ Rrup siempre); ahora Rjb queda desconocido, como ya hacía RENADIC.
  - `catalogs.load_laquila` y `load_hw1_record`: una ruta inexistente devolvía en silencio el sustituto sintético (ruido blanco); ahora `FileNotFoundError`. El sintético de HW1 lo dice en `metadata.database`.
  - `catalogs.load_renadic_dat`: una componente inexistente se cambiaba por la 0; ahora `ValueError`.
  - `filter.RecordFilter`: Rjb = 0 o Rrup = 0 (estación sobre la rotura) se tomaba por «desconocido» y pasaba cualquier filtro de distancia mínima. Ahora 0 es un dato; Mw ≤ 0 y vs30 ≤ 0 siguen siendo desconocidos.
  - `api.CandidateMeta`: Mw, Rjb y vs30 valían 6,5 / 20 km / 360 m/s por defecto; ahora son opcionales (`None`).
- `parsers.write_at2`: escribía la descripción en la primera línea y «Generated by GroundMotions (SF=…)» en la segunda, que es la que `parse_at2` lee como evento; un AT2 escrito y releído perdía la descripción. Ahora la descripción va justo antes de `NPTS=`.
- `cross_correlation.cross_correlate`: normalizaba cada señal con su propia longitud y después las recortaba a la común; con longitudes distintas el «coeficiente» salía de [−1, 1] (El Centro frente a sus primeros 25 s: +1,40). Ahora recorta antes de normalizar (1,00).
- `api.endpoints_match.register_spectral_match_endpoint`: con `from __future__ import annotations` FastAPI no resolvía la clase local `MatchPayload`, tomaba `payload` por un parámetro de consulta y el endpoint registrado respondía siempre 422. Ahora responde 200 (sigue sin montarse por defecto en `create_app()`).
- `spectra_codes.design_spectrum` (`_common.seismic_spectra`): una clase de suelo desconocida se sustituía por B (EU/SG) o por F_a = 1,2 y F_v = 1,5 (US/CO). Ahora `ValueError`.
- `sap_bridge.apply_spectrum_to_model`: reconstruía el `Model` con los 11 campos legacy y perdía en silencio proyecto, plantas, pórticos, muros, losas, paneles, diafragmas, combinaciones y relaciones. Ahora usa `dataclasses.replace`.
- `streamlit_viewer.py`: su integrador propio («aproximación rápida») daba Sa ≈ 0 (El Centro, T = 0,1 s: 0,002 m/s² frente a 4,985 m/s²), usaba `np.trapz` (eliminado en NumPy 2.x: el botón «match» fallaba) e inventaba dt = 0,01 s en ficheros de una columna. Ahora delega en `build_response_spectrum`, usa `np.trapezoid` si existe y exige el dt.
- Versión única 1.3.0 en `pyproject.toml`, `groundmotions.__version__` y la API, que la lee de `__version__` (antes 1.0.0 / 1.2.0 / 1.2.0 fijo).
- Docstrings que prometían lo que el código no hace: el ejemplo de `groundmotions/__init__` usaba una API inexistente (`SpectralScaler(target_spectrum, T_range=…)`, `scale_factor`); `spectral_matching.match_to_target` se describía como ajuste en frecuencia «Hancock» y es un único factor uniforme; `baseline_correction`/`signal_processing` atribuían el método a «Park-Otsuka» con dos años distintos (1965/1995) sin fuente localizable; `conditional_mean_spectrum` se presentaba como CMS y supone una mediana plana; `spectra_codes` citaba un módulo `_platform` que no existe; `ASCE7Validator` decía aplicar ASCE 7-22 §16.2.

### Añadido
- `tests/test_correcciones_1_3_0.py`: un test por corrección con su oráculo (solución exacta para excitación lineal a trozos de Nigam y Jennings implementada en el propio test, ficha W00021, factores de Newmark-Hall calculados a mano, lote que solo cambia a_g·S, ficheros ESM y flat-file mínimos).
- `signal_processing.newmark_hall_amplification(damping, percentile)`.
- 30 casos de uso ejecutables en `examples/` (5 de registros, 6 de procesado e intensidad, 6 de espectros, 7 de selección, escalado y validación, 6 de integración) con su salida en `examples/output/`, y `tests/test_examples.py`, que los ejecuta en CI. Sustituyen a `examples/end_to_end_synthetic.py`; `examples/out/` deja de versionarse.
- README reescrito con las salidas reales, los límites y las referencias contrastadas; `docs/TESTING.md` describía marcadores, un umbral de cobertura y un script que no existen.

### Límites documentados (sin cambio de código)
- `ASCE7Validator` es un filtro previo: media de espectros de UNA componente ≥ 100 % del objetivo en [0,2T1; 2T1]. ASCE 7-16/7-22 piden 11 pares y la media de los espectros de dirección máxima (RotD100) ≥ 90 % del objetivo en el rango de periodos de §16.2 (fuentes secundarias). Pasarlo implica cumplir esa condición; no pasarlo no demuestra lo contrario.
- `spectra_codes`: la rama US infiere S_S = 1,5·a_g y S_1 = 0,6·a_g, con F_a/F_v fijos por clase y sin T_L; la CO usa A_v = A_a, F_a/F_v fijos y T_L = 4 s; la EU/SG es el elástico Tipo 1 con η = 1 dividido por q (no el espectro de cálculo de EN 1998-1 §3.2.2.5); la AU (AS 1170.4) no está acotada (salta en T = 0,1 s) y no se usa.
- `cms_spectrum`: mediana ln Sa plana y σ única; no sustituye a un CMS con GMPE.
- `spectral_matching.match_to_target`: escalado uniforme; `matching.spectral_match` modifica la forma con una ganancia en frecuencia, no con ondículas, y juzga la convergencia con un Newmark β = 1/4 al Δt del registro: con El Centro (Δt = 0,02 s) declara «convergido» al 9,5 % y el error medido con `ResponseSpectrum` es del 19,5 % en T = 0,15 s. El endpoint `/api/records/spectral-match` no está montado en `create_app()`.
- `integration.seismodyn_bridge`: la firma actual de `seismodyn.services.analysis.run_ida` no es la que usa el puente; siempre cae en el cálculo de Sa(T1) del registro escalado (no es un IDA).
- `sap_bridge`: el `Model` canónico no guarda la función espectral (periodos y Sa) ni la dirección; el caso modal se exige por tipo, no por nombre.
- Tres motores de espectro con convenios distintos: `ResponseSpectrum` (β = 1/6 con subpasos, Sa en g), `services.build_response_spectrum` (β = 1/4 con el Δt del registro, Sa total y PSa en m/s²) y los Newmark β = 1/4 de los módulos de ajuste. Dos funciones `cross_correlate` con firmas distintas (`cross_correlation` y `analysis.cross_correlation`). g = 9,81 en unos módulos y 9,80665 en otros (0,03 %).
- `parsers.esm`: claves de cabecera no contrastadas con una descarga real de ESM; unidad desconocida → cm/s². Formato PEER antiguo (NGA-West1, «NPTS, DT» al final de la línea) no soportado.
- Metadatos de los catálogos (`PEER_NGA_TOP`, `RENADIC_RECORDS`, `LAQUILA_2009`) transcritos sin contrastar con los flat-files; `HW1_RECORDS` son sustitutos sintéticos con metadatos ficticios.
- `baseline_correction.park_otsuka` y `signal_processing.baseline_correction` reducen la deriva de la velocidad pero no la anulan (El Centro: ver el ejemplo); no corrigen el desplazamiento.
- `_common/csi_types.CSIFrameForce.to_canonical_units` importa un módulo `units` que no está vendorizado (código vendorizado no alcanzable desde la API pública).
- `database.PEERDatabase`, `ESMDatabase` y `CESMDDatabase` no descargan: `search`/`fetch` lanzan `NotImplementedError`.
