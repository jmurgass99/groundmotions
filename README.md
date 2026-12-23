# groundmotions — registros sísmicos en Python: lectura, procesado, espectros, selección y escalado

**Español** · [English](README.en.md) · [Português](README.pt.md) · [Italiano](README.it.md)

Lectura de acelerogramas PEER AT2, CSV/ASCII y ESM, catálogos de metadatos y base de datos local con flat-file, corrección de línea base y filtros Butterworth, medidas de intensidad (Arias, Husid, D5-95, CAV), espectros de respuesta elásticos contrastados con la solución exacta, espectros elásticos de EN 1998-1 y formas simplificadas de ASCE 7 y NSR-10, espectro de Newmark-Hall, filtro, selección y escalado de registros, comprobación de las tres condiciones de EN 1998-1 §3.2.3.1.2 de un lote, correlación espectral de Baker y Jayaram, ajuste espectral en frecuencia, pulsos de campo cercano, guiones OpenSeesPy para IDA, puente de datos hacia SAP2000 y API REST. Dependencias: `numpy`, `scipy`, `pydantic`.

[![CI](https://github.com/jmurgass99/groundmotions/actions/workflows/ci.yml/badge.svg)](https://github.com/jmurgass99/groundmotions/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

## Qué problema resuelve

Antes de un análisis dinámico no lineal hay un trabajo previo que se suele hacer a mano y sin trazas: leer registros en formatos distintos y en unidades distintas, saber qué metadatos se conocen de verdad, calcular su espectro sin que el integrador falle en periodos cortos, elegir unos cuantos que se parezcan al espectro de proyecto, escalarlos y comprobar que el lote cumple lo que pide la norma. `groundmotions` cubre ese tramo con objetos pequeños (`SeismicRecord`, `ResponseSpectrum`, `RecordFilter`, `RecordSelector`, `SpectralScaler`, `EC8Validator`) que devuelven arrays y diccionarios. Lo que no se sabe se queda en `None` (una distancia desconocida no es 0, que significaría «sobre la falla»), y las salidas dicen qué criterio no se pudo comprobar y por qué.

**Úsalo cuando**

- tengas que leer acelerogramas PEER AT2, columnas CSV/ASCII en g, mg, m/s², cm/s² o gal, o ficheros con cabecera ESM, y exportarlos a AT2, CSV o JSON;
- quieras el espectro de respuesta elástico de un registro con un integrador que no diverge en periodos cortos (subpasos hasta T/50, error ≤ 0,3 % frente a la solución exacta en el ejemplo de El Centro), o medidas de intensidad (Arias, D5-95, CAV);
- estés preparando un lote para un análisis temporal: filtrar por Mw, distancia y vs30 sin descartar en silencio lo desconocido, escalar por mínimos cuadrados, buscar el factor común que cumple EN 1998-1 §3.2.3.1.2 (número de registros, PGA media ≥ a_g·S y 90 % del espectro en [0,2T1; 2T1]) y escribir la memoria en Markdown;
- necesites un espectro elástico de EN 1998-1 (Tipos 1 y 2, terrenos A–E, η), el de Newmark-Hall a partir de PGA, PGV y PGD, o comparar formas de espectro entre normas;
- quieras generar el guion OpenSeesPy de un IDA, pasar un espectro a un modelo canónico para SAP2000 o exponer el cálculo por REST.

**No lo uses para**

- obtener el espectro de proyecto de un emplazamiento fuera de EN 1998-1: las ramas US y CO de `design_spectrum` simplifican (US: S_S = 1,5·a_g y S_1 = 0,6·a_g si no se dan `ss_g` y `s1_g`; CO: A_v = A_a si no se da `av_g`) y la AU (AS 1170.4) sigue la Tabla 6.4 tal como la recoge una fuente secundaria;
- certificar un lote según ASCE 7: `ASCE7Validator` trabaja con una componente por registro y exige el 100 % del objetivo; la norma usa la media de RotD100 de pares al 90 %;
- un CMS de verdad: `cms_spectrum` supone una mediana plana y no usa ninguna ley de atenuación;
- descargar registros: `PEERDatabase`, `ESMDatabase` y `CESMDDatabase` no descargan nada; los catálogos solo traen metadatos transcritos, sin contrastar con los flat-files;
- un ajuste espectral de producción: `matching.spectral_match` aplica una ganancia en frecuencia (no ondículas) y juzga la convergencia con un Newmark al Δt del registro, que en periodos cortos se equivoca.

## Instalación

```bash
pip install git+https://github.com/jmurgass99/groundmotions.git
```

Extras: `api` (FastAPI, uvicorn, httpx), `ui` (visor Streamlit, matplotlib, pandas), `xlsx` (openpyxl), `test` (pytest, hypothesis, openpyxl). Para desarrollo: `git clone`, `pip install -e ".[test,api,ui]"`, `pytest -q` (32 ficheros de tests; `tests/test_examples.py` ejecuta los 30 ejemplos como subprocesos). En Windows, si la consola no es UTF-8, ejecuta los ejemplos con `python -X utf8 examples/<nombre>.py`.

## Capacidades

| Capacidad | Módulos | Norma o referencia | Casos de uso |
|---|---|---|---|
| Registros: lectura PEER AT2, CSV/ASCII con unidad declarada y ESM; escritura AT2, CSV y JSON; catálogos de metadatos (PEER NGA-West2, RENADIC, L'Aquila 2009, HW1) con sustitutos sintéticos declarados; base de datos local con flat-file y consulta por filtro; memoria Markdown de una selección | `record`, `parsers`, `catalogs`, `database`, `filter`, `export` | Formato PEER NGA-West2 (Ancheta et al. 2014); ficha W00010 (El Centro, Δt = 0,02 s, PGA 0,349 g) | [5 casos](#1-registros-lectura-catálogos-y-base-de-datos) |
| Procesado e intensidad: Arias, Husid, D5-95 y D5-75, CAV, a_rms y PGV; corrección de línea base; filtro Butterworth de fase cero; correlación cruzada y detección de duplicados; pulso de velocidad de Mavroeidis y Papageorgiou | `intensity_measures`, `filter`, `baseline_correction`, `signal_processing`, `cross_correlation`, `analysis`, `near_fault_pulses` | Arias (1970); Trifunac y Brady (1975); Mavroeidis y Papageorgiou (2003); ficha W00034 | [6 casos](#2-procesado-de-señal-e-intensidad) |
| Espectros: espectro de respuesta elástico (β = 1/6 con subpasos y β = 1/4) frente a la solución exacta y a las hojas del HW1; elástico EN 1998-1 Tipos 1 y 2 con η; formas multi-norma; Newmark-Hall con esquinas por intersección; correlación de Baker y Jayaram | `spectra`, `services.spectrum`, `spectra_ec8`, `spectra_codes`, `signal_processing`, `conditional_mean_spectrum` | EN 1998-1 §3.2.2.2 (Tablas 3.2 y 3.3); Nigam y Jennings (solución exacta lineal a trozos); Newmark y Hall (1982); Baker y Jayaram (2008); ficha W00021 (S_d = 3,79 cm) | [6 casos](#3-espectros-de-respuesta-y-de-norma) |
| Selección, escalado y validación: factor por mínimos cuadrados y por PGA con recorte, filtro y selección por error espectral, tres condiciones de EN 1998-1 §3.2.3.1.2 con factor común, ley de periodo de retorno, comprobación previa tipo ASCE 7, ajuste espectral en frecuencia frente a escalado uniforme, agrupamiento PCA + k-medias | `scaling`, `selection`, `validation`, `matching`, `spectral_matching`, `clustering` | EN 1998-1 §3.2.3.1.2(4); ASCE 7-16/7-22 cap. 16 (fuentes secundarias); fichas W00934 y W00034 | [7 casos](#4-selección-escalado-y-validación) |
| Integración: servicios funcionales con errores tipados, API REST, guion OpenSeesPy de IDA, puente a seismodyn (Sa(T1)), puente de datos a SAP2000, flujo completo con exportación y gráficos | `services`, `api`, `idagen`, `integration`, `sap_bridge`, `visualization` | — | [6 casos](#5-integración-y-entregables) |

Los 30 scripts de `examples/` se ejecutaron en un entorno limpio antes de publicarse; su salida está en `examples/output/` y es la que se reproduce aquí. Usan los registros que trae el repositorio en `tests/data/` (El Centro 1940 NS, 2688 muestras a 0,02 s; L'Aquila 2009 del ejercicio HW1, 2401 muestras a 0,005 s; las dos hojas de espectros del HW1) y registros sintéticos declarados como tales; ninguno descarga datos.

## Casos de uso

### 1. Registros: lectura, catálogos y base de datos

#### El Centro 1940 NS escrito y releído en AT2, CSV y JSON: cabecera NPTS/DT y pérdida por redondeo

<details><summary>Salida real de <code>python examples/records_el_centro_1940_ns_at2_csv_json_round_trip_header_npts_dt_and_lossless_check.py</code></summary>

```text
Registro: ElCentro_1940_NS, 2688 muestras × 0.02 s = 53.74 s, PGA = 0.3487 g (ficha W00010: 0,349 g; meta: 0.34874 g)
Metadatos sismológicos sin catálogo: Mw = None, Rjb = None, vs30 = None (None = desconocido, no 0)

Cabecera del AT2 escrito:
  | Generated by GroundMotions (SF=1.0000) - units: g
  | Imperial Valley 1940, El Centro NS
  |    NPTS=   2688, DT=   0.020000 SEC
  |   -1.4275799E-03  -1.1012760E-02  -1.0298970E-02  -8.9733599E-03  -9.6871497E-03
  ... 541 líneas = 3 de cabecera + ceil(2688/5) = 541

AT2 releído: 2688 muestras, Δt = 0.020000 s, PGA = 0.348737 g, evento leído de la cabecera = 'Imperial Valley 1940, El Centro NS'
  error máximo de redondeo = 2.78e-17 g (8.0e-17 de la PGA; la cota con 7 decimales es 5e-8 por muestra, y el registro de origen ya tiene ≤ 7 cifras)
CSV releído: 2688 muestras, Δt = 0.020000 s, máx |Δa| = 2.78e-17 g, cabecera 'time_s,accel_g'
JSON: claves ['PGA_g', 'accel_g', 'dt', 'duration', 'metadata', 'scale_factor', 'time_s']; dt = 0.02, PGA = 0.348737 g, máx |Δa| = 0.0e+00 g (sin pérdida)

Los tres formatos conservan muestras, Δt y PGA: sí. Ficheros en out/: ElCentro_1940_NS.AT2, ElCentro_1940_NS.csv, ElCentro_1940_NS.json
```

</details>

#### CSV en g, mg, m/s², cm/s² y gal con separadores distintos; columna única con Δt; unidad desconocida rechazada

<details><summary>Salida real de <code>python examples/records_csv_units_g_mg_m_s2_cm_s2_gal_conversion_single_column_dt_and_unknown_unit_rejected.py</code></summary>

```text
Tramo 0–10 s de El Centro NS: 501 muestras, PGA = 3.4211 m/s² → a mano 0.34886 g con g = 9.80665

   unidad separador          1.ª fila de datos  PGA leída [g]     error
        g      coma        0.000,-1.428068e-03        0.34886  -0.0000%
       mg p. y coma        0.000;-1.428068e+00        0.34886  -0.0000%
     m/s²   espacio        0.000 -1.400456e-02        0.34886  +0.0000%
    cm/s2 tabulador        0.000 -1.400456e+00        0.34886  +0.0000%
      gal      coma        0.000,-1.400456e+00        0.34886  +0.0000%

Las cinco lecturas coinciden (dispersión 1.2e-07, del orden del redondeo a 7 cifras); la ficha da 0.34874 g porque el .npy se generó con g = 9,81 (-0.034 %).

Una columna sin dt: ValueError «Single-column accelerogram requires explicit `dt`.»
Con dt = 0.02 s: 501 muestras, duración 10.00 s, PGA 0.34886 g
unidad 'ft/s2': ValueError «Unidad de aceleración no reconocida: 'ft/s2'»
unidad 'm/s^3': ValueError «Unidad de aceleración no reconocida: 'm/s^3'»
```

</details>

#### Cabecera ESM: cm/s² → g, truncado a NDATA y metadatos ausentes como None (la distancia epicentral no es Rjb)

<details><summary>Salida real de <code>python examples/records_esm_ascii_header_parsing_cm_s2_to_g_ndata_truncation_and_unknown_metadata_left_as_none.py</code></summary>

```text
L'Aquila HW1: 2401 muestras × 0.005 s, PGA = 2.5449 m/s² = 254.49 cm/s² → a mano 0.25951 g

Fichero ESM (cm/s^2, NDATA = 2401 y 5 valores sobrantes de 9999):
  muestras leídas = 2401 (NDATA corta los sobrantes: sí), Δt = 0.0050 s, duración = 12.00 s
  PGA = 0.25951 g (a mano 0.25951 g, diferencia 1.9e-08 g)
  evento = 'LAQUILA_2009_HW1 (20090406)', estación = 'HW1', Mw = 6.3, mecanismo = normal
  Rjb = None, Rrup = None, vs30 = None  → desconocidos, no 0
  RecordFilter(Mw 6–7, Rjb 0–30 km, vs30 360–800 m/s): pasa = True, sin comprobar por falta de dato = ('Rjb', 'Rrup', 'vs30')

Con EPICENTRAL_DISTANCE_KM = 5.0, VS30_M/S = 550 y UNITS = m/s^2: Rjb = None, Rrup = None, vs30 = 550.0, PGA = 0.25951 g
  La distancia epicentral no es Rjb (en la 1.2 se copiaba como Rjb y además como Rrup).

Con JOYNER_BOORE_DISTANCE_KM = 0.0 (estación sobre la proyección de la rotura): Rjb = 0.0, Rrup = 4.6; un filtro Rjb 10–50 km lo excluye (Rjb = 0 es un dato).
```

</details>

#### Catálogos de metadatos PEER, RENADIC, L'Aquila y HW1: cargadores y sustitutos sintéticos

<details><summary>Salida real de <code>python examples/records_catalogs_peer_nga_renadic_laquila_hw1_metadata_only_loaders_and_synthetic_placeholders.py</code></summary>

```text
14 entradas de catálogo (solo metadatos, sin forma de onda):
  nombre                     evento                             Mw   Rrup   vs30    PGA mecanismo   base
  RSN1086_NORTHR_SYL360      Northridge-01                    6.69    5.3    440  0.604 reverse     PEER NGA-West2
  RSN752_LOMAP_CAP000        Loma Prieta                      6.93   15.2    289  0.529 oblique     PEER NGA-West2
  RSN6_IMPVALL_I-ELC180      Imperial Valley-02 (El Centro)   6.95    6.1    213  0.281 strike-slip PEER NGA-West2
  RSN1119_KOBE_TAK000        Kobe                             6.90    1.5    256  0.611 strike-slip PEER NGA-West2
  RSN1244_CHICHI_CHY101-N    Chi-Chi                          7.62    9.9    259  0.353 reverse     PEER NGA-West2
  Concepcion_2010_CCSP_L     Maule 2010 (Concepcion centro)   8.80  110.0    350  0.650 reverse     RENADIC
  Llolleo_1985_N10E          Valparaiso 1985                  7.80   42.0    380  0.669 reverse     RENADIC
  Constitucion_2010_L        Maule 2010                       8.80   85.0    550  0.640 reverse     RENADIC
  Angol_2010_L               Maule 2010                       8.80   70.0    400  0.930 reverse     RENADIC
  ConcepcionCentro_2010_L    Maule 2010                       8.80  109.0    305  0.400 reverse     RENADIC
  LAquila_2009_AQK_EW        L'Aquila 2009-04-06              6.30    4.6    717  0.330 normal      ESM (INGV)
  HW1_R1_low                 HW1 record 1 (low PGA)           6.00   20.0    360  0.200 strike-slip UPC HW1
  HW1_R2_med                 HW1 record 2 (medium PGA)        6.50   15.0    300  0.300 reverse     UPC HW1
  HW1_R3_high                HW1 record 3 (high PGA)          7.00    8.0    270  0.400 reverse     UPC HW1

Registros RENADIC del Maule 2010 (Mw 8.8): 4 de 5; PGA máxima del catálogo: Angol_2010_L (0.930 g)

load_peer_at2(fixture, entry=RSN6_IMPVALL_I-ELC180): 10 muestras, Δt = 0.005 s, PGA medida 0.050 g; metadato PGA del catálogo 0.281 g
  Mw = 6.95, Rrup = 6.09 km, Rjb = None (no se copia Rrup)
load_renadic_dat(component=0): 10 muestras, PGA 0.080 g, Mw 7.8, Rrup 42.0, Rjb None
load_renadic_dat(component=1): 10 muestras, PGA 0.040 g, Mw 7.8, Rrup 42.0, Rjb None
load_renadic_dat(component=2): 10 muestras, PGA 0.010 g, Mw 7.8, Rrup 42.0, Rjb None
  component=3: ValueError «component=3 no existe; el fichero tiene 3 columna(s) de aceleracion (0..2).»

load_laquila() sin ruta: 4001 muestras × 0.005 s, PGA 0.330 g (catálogo 0.330 g), base = 'ESM (INGV) (synthetic placeholder)'
  ruta inexistente: FileNotFoundError «L'Aquila ESM file not found: AQK_EW_mal_escrito.asc»

HW1 (sustitutos sintéticos de los tres registros del ejercicio):
  HW1_R1_low   PGA 0.200 g (catálogo 0.20), 20 s × 0.01 s, base = 'UPC HW1 (synthetic placeholder)'
  HW1_R2_med   PGA 0.300 g (catálogo 0.30), 20 s × 0.01 s, base = 'UPC HW1 (synthetic placeholder)'
  HW1_R3_high  PGA 0.400 g (catálogo 0.40), 20 s × 0.01 s, base = 'UPC HW1 (synthetic placeholder)'
```

</details>

#### Base de datos local con flat-file: consulta con `RecordFilter`, criterios sin comprobar, exportación y memoria

<details><summary>Salida real de <code>python examples/records_local_database_flatfile_query_record_filter_unknown_criteria_export_batch_and_report.py</code></summary>

```text
LocalDatabase('local_db'): 6 registros, flat-file = metadata.csv
Filtro: Mw 6,0–7,5; Rjb 5–40 km; vs30 180–800 m/s

  registro        Mw   Rjb  Rrup   vs30    PGA  pasa  sin comprobar
  ElCentro_NS   6.95     —   6.1    213  0.349    sí  Rjb
  LAquila_HW1   6.30     —     —      —  0.259    sí  Rjb, Rrup, vs30
  SYN01         6.20  12.0  14.0    380  0.250    sí  —
  SYN02         7.10   0.0   3.5    520  0.450    no  —
  SYN03            —  25.0     —    300  0.150    sí  Mw, Rrup
  SYN04         5.40  45.0  47.0    760  0.080    no  —

db.query(filtro) devuelve 4 registros (la tabla: 4); 3 de ellos entran con algún criterio sin comprobar.
SYN02 tiene Rjb = 0.0 (sobre la rotura): es un dato y el Rjb mínimo de 5 km lo excluye; hasta la 1.2 se tomaba por desconocido y pasaba.

export_batch: 12 ficheros (4 registros × 3 formatos) en out/local_db_export/
Memoria Markdown (selection_report):
  | # | Name | Event | Mw | Rjb (km) | Vs30 (m/s) | PGA (g) | SF | Scaled PGA (g) |
  |---|------|-------|----|----------|------------|---------|----|---------------|
  | 1 | ElCentro_NS | Imperial Valley-02 | 6.95 | — | 213 | 0.349 | 1.000 | 0.349 |
  | 2 | LAquila_HW1 | L'Aquila 2009 | 6.30 | — | — | 0.259 | 1.000 | 0.259 |
  | 3 | SYN01 | sintético | 6.20 | 12.0 | 380 | 0.250 | 1.000 | 0.250 |
  | 4 | SYN03 | sintético | — | 25.0 | 300 | 0.150 | 1.000 | 0.150 |

PEERDatabase.search: NotImplementedError — Remote search not implemented for peer. Registros en la caché local: 0
```

</details>

### 2. Procesado de señal e intensidad

#### El Centro: Arias con las dos implementaciones del paquete y una propia, Husid, D5-95, CAV, PGV y escalado con SF²

<details><summary>Salida real de <code>python examples/intensity_el_centro_arias_husid_d5_95_d5_75_cav_arms_pgv_two_implementations_and_sf2_scaling.py</code></summary>

```text
El Centro NS: 2688 muestras × 0.02 s, PGA = 0.3487 g = 3.421 m/s²

Intensidad de Arias Ia = π/(2g)·∫a²dt [m/s]:
  intensity_measures.arias_intensity (trapecios, g = 9,81)      1.8237
  filter.arias_intensity(rec)[-1] (rectángulos, g = 9,80665)   1.8231  (-0.034 %)
  integración NumPy escrita aquí (trapecios, g = 9,81)          1.8237  (+3.3e-13 %)
  Diferencia entre las dos del paquete: efecto de g (9,80665/9,81 − 1) = -0.034 %, efecto de la regla de integración = +0.0000 %.

Duración significativa (Trifunac-Brady): D5-95 = 24.44 s (filter: 24.42 s; SeismicRecord.D595: 24.42 s); D5-75 = 10.54 s
  D5-95 dentro del rango de la literatura (24–26 s); el 75 % de la energía llega en 43 % de D5-95.
  Husid: H = 0.05 en t = 1.68 s, H = 0.25 en t = 2.40 s, H = 0.50 en t = 4.96 s, H = 0.75 en t = 12.22 s, H = 0.95 en t = 26.12 s

CAV = ∫|a|dt = 14.31 m/s; a_rms en D5-95 = 0.648 m/s² (0.0660 g, PGA/a_rms = 5.28)
PGV = 39.3 cm/s (SeismicRecord.PGV, suma rectangular) y 38.1 cm/s (trapecios, aquí), sin corrección de línea base; velocidad final +2.6 cm/s

Escalado: Ia y CAV frente a SF (Ia ∝ SF², CAV ∝ SF, D5-95 no cambia)
  SF = 0.62: Ia/Ia0 = 0.3844 (SF² = 0.3844), CAV/CAV0 = 0.6200, D5-95 = 24.44 s
  SF = 1.05: Ia/Ia0 = 1.1025 (SF² = 1.1025), CAV/CAV0 = 1.0500, D5-95 = 24.44 s
  SF = 1.34: Ia/Ia0 = 1.7956 (SF² = 1.7956), CAV/CAV0 = 1.3400, D5-95 = 24.44 s
  SF = 1.84: Ia/Ia0 = 3.3856 (SF² = 3.3856), CAV/CAV0 = 1.8400, D5-95 = 24.44 s
```

</details>

#### Señal armónica: Arias, CAV, D5-95, a_rms y PGV del paquete frente a la solución cerrada

<details><summary>Salida real de <code>python examples/intensity_harmonic_signal_closed_forms_arias_cav_d5_95_arms_pgv_against_package.py</code></summary>

```text
a(t) = 0.3 g · sen(2π·2.0·t), T = 10.0 s (20 ciclos), Δt = 0.005 s, 2001 muestras

  medida           paquete    cerrada fórmula       diferencia
  Ia [m/s]          6.9343     6.9343 π·A²·T/(4g)      -0.000 %
  CAV [m/s]        18.7296    18.7357 2·A·T/π          -0.033 %
  D5-95 [s]         8.9950     9.0000 0,90·T           -0.056 %
  D5-75 [s]         6.9950     7.0000 0,70·T           -0.071 %
  a_rms [m/s²]      2.0810     2.0810 A/√2             -0.000 %
  PGV [m/s]         0.4682     0.4684 A/(π·f)          -0.033 %

Mayor diferencia: 0.07 %. D5-95 y D5-75 difieren por la oscilación de H(t) alrededor de t/T (amplitud 1/(4πfT) = 0.40 % de T) y por el paso de 0.005 s; CAV, por los trapecios sobre |sen|, que tiene un pico en cada cero; PGV, por la suma rectangular de SeismicRecord.PGV.

Mismas medidas con la entrada en g (g_units=True): Ia = 6.9343 m/s, CAV = 18.7296 m/s (idénticas: la conversión interna usa g = 9,81)
```

</details>

#### Corrección de línea base sobre El Centro con un error artificial de 0,002 g

<details><summary>Salida real de <code>python examples/processing_baseline_correction_el_centro_with_artificial_offset_velocity_displacement_drift_and_spectrum.py</code></summary>

```text
El Centro NS, 53.74 s; error de línea base simulado a₀ = 0,002 g = 0.0196 m/s²
  deriva a mano: Δv = a₀·T = 1.054 m/s, Δd = a₀·T²/2 = 28.3 m

  señal                           PGA [g] v_fin [cm/s] d_fin [cm] PGV [cm/s]  PGD [cm]  Sa/Sa_orig en T = 0.2, 0.5, 1, 2, 4 s
  original                         0.3487         2.62      251.3       38.1     251.3  1.000, 1.000, 1.000, 1.000, 1.000
  con a₀                           0.3507       108.05     3084.4      111.1    3084.4  0.997, 0.998, 1.005, 1.010, 0.988
  park_otsuka(a₀)                  0.3488         6.17      346.7       38.3     346.7  1.000, 1.000, 1.000, 1.000, 1.000
  baseline_correction grado 1      0.3487         2.51      248.5       38.1     248.5  1.000, 1.000, 1.000, 1.000, 1.000
  baseline_correction grado 2      0.3487         2.51      233.4       38.0     233.4  1.000, 1.000, 1.000, 1.000, 1.000

Deriva medida que introduce a₀: Δv = 1.054 m/s (a mano 1.054); Δd = 28.3 m (a mano 28.3).
Menor desplazamiento final tras corregir: baseline_correction grado 2 (233.4 cm); el registro original ya acaba en 251 cm, así que ninguna da un desplazamiento físico.
La menor velocidad final corregida es 2.51 cm/s, no 0: park_otsuka la deja en la ordenada de la recta ajustada a la cola y el ajuste global de grado 1-2 deja el residuo del ajuste.
park_otsuka también devuelve v y d integradas: v_fin = 6.17 cm/s, d_fin = 346.7 cm; deriva antes de corregir: v = 0.03 cm/s, d = 181.8 cm (tras quitar la media).
```

</details>

#### Butterworth de fase cero: ganancia 1/2 en la frecuencia de corte y efecto en el espectro de El Centro

<details><summary>Salida real de <code>python examples/processing_butterworth_zero_phase_filter_gain_at_cutoff_and_el_centro_bandpass_lowpass_highpass_spectra.py</code></summary>

```text
Paso bajo y paso alto Butterworth n = 4, f_c = 5.0 Hz, filtfilt (ganancia = |H|²), Δt = 0.005 s
  f [Hz]  paso bajo   teórica  paso alto   teórica
     1.0     1.0000    1.0000     0.0000    0.0000
     2.5     0.9962    0.9961     0.0038    0.0039
     5.0     0.5000    0.5000     0.5000    0.5000
    10.0     0.0037    0.0039     0.9963    0.9961

El Centro NS (PGA 0.3487 g). Sa filtrado / Sa original, ξ = 5 %:
  filtro                  PGA [g]  lag    0.05    0.1    0.2    0.5      1      2      4
  paso bajo 5 Hz           0.3379    0   0.735  0.630  0.642  1.002  1.000  1.001  0.999
  paso alto 0,5 Hz         0.3545    0   0.951  0.956  0.962  1.000  0.968  0.473  0.282
  paso banda 0,1–20 Hz     0.3415    0   0.797  0.999  1.002  1.002  0.997  1.007  0.915
  (lag = retardo de máxima correlación con el original, en muestras: 0 = sin desfase)

El paso bajo de 5 Hz (T < 0,2 s) quita 26 % de Sa en 0,05 s y 0.1 % en 4 s; el paso alto de 0,5 Hz (T > 2 s) quita 72 % en 4 s y 4.4 % en 0,1 s.
```

</details>

#### Duplicados por correlación cruzada: copias desplazadas, escaladas, invertidas, remuestreadas y recortadas

Con longitudes distintas la 1.2 daba un «coeficiente» de +1,40 (El Centro frente a sus primeros 25 s); ahora 1,00.

<details><summary>Salida real de <code>python examples/processing_cross_correlation_duplicate_detection_shifted_scaled_inverted_resampled_copies_of_el_centro.py</code></summary>

```text
Correlación de cada registro con El Centro:
  registro          Δt [s]     n coef. (analysis) r con signo  retardo
  ElCentro           0.020  2688           1.0000     +1.0000  +0.00 s
  ElCentro+1s        0.020  2688           0.9998     +0.9998  -1.00 s
  ElCentro×1.5       0.020  2688           1.0000     +1.0000  +0.00 s
  ElCentro×(-1)      0.020  2688           1.0000     -1.0000  +0.00 s
  ElCentro_dt0.01    0.010  5375           1.0000   (otro Δt)        —
  ElCentro_0-25s     0.020  1250           1.0000     +1.0000  +0.00 s
  LAquila_HW1        0.005  2401           0.2423   (otro Δt)        —
  ruido_blanco       0.020  2001           0.1066     -0.1066  -0.54 s

Retardo recuperado de la copia desplazada: -50 muestras = -1.00 s (introducido: 50 muestras = 1.00 s). El signo del retardo es el de numpy.correlate(a, b).
find_duplicates(umbral 0,95): 15 pares
  ElCentro          ~ ElCentro+1s       0.9998
  ElCentro          ~ ElCentro×1.5      1.0000
  ElCentro          ~ ElCentro×(-1)     1.0000
  ElCentro          ~ ElCentro_dt0.01   1.0000
  ElCentro          ~ ElCentro_0-25s    1.0000
  ElCentro+1s       ~ ElCentro×1.5      0.9998
  ElCentro+1s       ~ ElCentro×(-1)     0.9998
  ElCentro+1s       ~ ElCentro_dt0.01   0.9998
  ElCentro+1s       ~ ElCentro_0-25s    0.9857
  ElCentro×1.5      ~ ElCentro×(-1)     1.0000
  ElCentro×1.5      ~ ElCentro_dt0.01   1.0000
  ElCentro×1.5      ~ ElCentro_0-25s    1.0000
  ElCentro×(-1)     ~ ElCentro_dt0.01   1.0000
  ElCentro×(-1)     ~ ElCentro_0-25s    1.0000
  ElCentro_dt0.01   ~ ElCentro_0-25s    1.0000
Sin pareja por encima del umbral: LAquila_HW1, ruido_blanco
```

</details>

#### Pulso de campo cercano de Mavroeidis y Papageorgiou: PGV, PGA analítica y pico espectral frente al periodo del pulso

<details><summary>Salida real de <code>python examples/processing_near_fault_velocity_pulse_mavroeidis_papageorgiou_peak_velocity_pga_and_spectral_peak_vs_pulse_period.py</code></summary>

```text
Pulso M&P: V_p = 1.0 m/s, f_p = 0.5 Hz (T_p = 2.0 s), Δt = 0.01 s, ξ = 5 %

     γ      ν PGV [m/s] dura [s] PGA paq. [g] PGA anal. [g] PGD [m] d_fin [m] T(PSV máx) [s]  /T_p PSV máx [m/s]
   2.0  0.000    1.0000     3.98       0.2901        0.2901   0.309    -0.000            1.7  0.85         2.494
   1.5  0.000    1.0000     2.98       0.2815        0.2817   0.430     0.255            1.7  0.85         2.045
   2.0  1.571    0.8696     3.98       0.3202        0.3202   0.424    -0.000            1.8  0.90         2.561

Con ν = 0 la velocidad máxima es V_p y el pulso dura γ/f_p (4 s con γ = 2, 3 s con γ = 1,5; la columna mide entre la primera y la última muestra no nula). La PGA por diferencias centradas difiere de la analítica como mucho un 0.05 %. El pico de PSV cae entre 0.85·T_p y 0.90·T_p.
∫a dt = -1.11e-16 m/s (la velocidad empieza y acaba en 0): el pulso no deja velocidad residual.
```

</details>

### 3. Espectros de respuesta y de norma

#### Espectro de El Centro frente a la solución exacta para excitación lineal a trozos y el ancla de la ficha W00021

Hasta la 1.2 el β = 1/6 se integraba con el Δt del registro: Sa = `inf` para T ≤ 0,03 s y Sa(0) en m/s² dentro de un array en g.

<details><summary>Salida real de <code>python examples/spectra_el_centro_response_spectrum_linear_acceleration_substeps_vs_exact_piecewise_linear_and_w00021_379cm.py</code></summary>

```text
El Centro NS: 2688 muestras × 0.02 s, PGA = 0.3487 g, ξ = 5 %
   T [s] Sa exacta Sa β=1/6+subp.   error PSa β=1/4 Δt   error S_d [cm]   Sv=ωSd
   0.000    0.3487         0.3487  +0.00%            —       —    0.000     0.00
   0.010    0.3495         0.3495  -0.00%       0.3436  -1.70%    0.001     0.55
   0.020    0.3507         0.3507  -0.00%       0.3510  +0.06%    0.003     1.10
   0.030    0.3649         0.3647  -0.06%       0.3902  +6.95%    0.008     1.71
   0.050    0.4645         0.4650  +0.09%       0.3825 -17.66%    0.029     3.63
   0.100    0.5697         0.5701  +0.07%       0.5081 -10.81%    0.142     8.90
   0.200    0.6499         0.6508  +0.14%       0.6583  +1.29%    0.647    20.32
   0.300    0.7075         0.7079  +0.06%       0.7058  -0.24%    1.583    33.16
   0.444    0.7704         0.7725  +0.26%       0.7977  +3.54%    3.784    53.55
   0.500    0.8311         0.8320  +0.11%       0.8284  -0.33%    5.169    64.95
   0.750    0.5816         0.5816  +0.00%       0.5801  -0.26%    8.130    68.11
   1.000    0.5148         0.5147  -0.01%       0.5137  -0.22%   12.790    80.36
   1.500    0.1897         0.1898  +0.04%       0.1898  +0.02%   10.612    44.45
   2.000    0.1777         0.1778  +0.02%       0.1777  +0.01%   17.669    55.51
   3.000    0.1143         0.1143  -0.01%       0.1143  -0.05%   25.561    53.54
   4.000    0.0456         0.0456  -0.01%       0.0455  -0.05%   18.113    28.45

Máxima diferencia con la solución exacta: β = 1/6 con subpasos 0.26 %; β = 1/4 con el Δt del registro 17.7 % (en T = 0.05 s, solo 2.5 pasos por periodo).
Ficha W00021, S_d(0,444 s) = 3,79 cm: β = 1/6 + subpasos 3.784 cm, exacta 3.774 cm, β = 1/4 con Δt = 0,02 s 3.908 cm.
Sa(T = 0) = 0.3487 g = PGA; Sa(0,01 s) = 0.3495 g (+0.23 % de la PGA).
Máximo de esta malla de periodos: Sa = 0.832 g en T = 0.5 s (amplificación 2.39 sobre la PGA); entre los periodos tabulados hay picos estrechos: Sa(0,25 s) = 0.921 g.
```

</details>

#### El Centro y L'Aquila frente a las hojas de cálculo del HW1: error por banda de periodos

<details><summary>Salida real de <code>python examples/spectra_response_spectrum_vs_hw1_student_spreadsheets_el_centro_and_laquila_error_by_period_band.py</code></summary>

```text
el_centro: 2688 muestras × 0.02 s, PGA 3.421 m/s²; hoja 'Resultados_El_Centro.xlsx' con 200 periodos (0.01–3.99 s); en la hoja Sa ≈ ω²·S_d (desviación máx. 1.5 %)
  banda T [s]    n β=1/6 mediana     máx β=1/4 Δt mediana     máx
   0.0–0.1       5         0.17%   0.31%            7.64%  17.99%
   0.1–0.5      20         0.25%   1.11%            1.74%  10.97%
   0.5–1.5      50         0.54%   0.89%            0.73%   1.79%
   1.5–4.0     125         0.87%   1.57%            0.91%   1.61%
  Global: β = 1/6 + subpasos máx. 1.57 % (T = 3.33 s); β = 1/4 con Δt nativo máx. 17.99 % (T = 0.05 s).
  Pico de la hoja: 9.081 m/s² en T = 0.25 s; paquete (β = 1/6): 9.031 m/s²

laquila: 2401 muestras × 0.005 s, PGA 2.545 m/s²; hoja 'Results_LAquila.xlsx' con 200 periodos (0.01–3.99 s); en la hoja Sa ≈ ω²·S_d (desviación máx. 2.7 %)
  banda T [s]    n β=1/6 mediana     máx β=1/4 Δt mediana     máx
   0.0–0.1       5         0.33%   0.56%            3.12%   4.39%
   0.1–0.5      20         0.26%   0.82%            0.35%   1.39%
   0.5–1.5      50         0.46%   1.12%            0.48%   1.14%
   1.5–4.0     125         0.99%   2.66%            0.99%   2.66%
  Global: β = 1/6 + subpasos máx. 2.66 % (T = 3.99 s); β = 1/4 con Δt nativo máx. 4.39 % (T = 0.05 s).
  Pico de la hoja: 8.364 m/s² en T = 0.13 s; paquete (β = 1/6): 8.342 m/s²
```

</details>

#### Espectro elástico de EN 1998-1, Tipos 1 y 2, terrenos A–E: esquinas a mano y corrección η

<details><summary>Salida real de <code>python examples/spectra_ec8_elastic_type1_type2_ground_types_a_to_e_corner_ordinates_damping_eta_and_hand_checks.py</code></summary>

```text
a_g = 0.3 g, γ_I = 1,0, ξ = 5 % (η = 1). Se en g.

  tipo terreno     S   T_B   T_C  T_D Se(0)=a_g·S  meseta  Se(T_C)  Se(T_D)  Se(4 s) máx|paq−mano|
     1       A  1.00  0.15  0.40  2.0      0.3000  0.7500   0.7500   0.1500   0.0375       0.0e+00
     1       B  1.20  0.15  0.50  2.0      0.3600  0.9000   0.9000   0.2250   0.0563       1.1e-16
     1       C  1.15  0.20  0.60  2.0      0.3450  0.8625   0.8625   0.2587   0.0647       0.0e+00
     1       D  1.35  0.20  0.80  2.0      0.4050  1.0125   1.0125   0.4050   0.1013       2.2e-16
     1       E  1.40  0.15  0.50  2.0      0.4200  1.0500   1.0500   0.2625   0.0656       5.6e-17
     2       A  1.00  0.05  0.25  1.2      0.3000  0.7500   0.7500   0.1563   0.0141       2.8e-17
     2       B  1.35  0.05  0.25  1.2      0.4050  1.0125   1.0125   0.2109   0.0190       2.2e-16
     2       C  1.50  0.10  0.25  1.2      0.4500  1.1250   1.1250   0.2344   0.0211       5.6e-17
     2       D  1.80  0.10  0.30  1.2      0.5400  1.3500   1.3500   0.3375   0.0304       0.0e+00
     2       E  1.60  0.05  0.25  1.2      0.4800  1.2000   1.2000   0.2500   0.0225       2.2e-16

Todas las ordenadas del paquete coinciden con las fórmulas a mano (máx. diferencia 2.2e-16 g).
design_spectrum('EU', q = 1) = Sa_EC8 Tipo 1 en 81 periodos de 0 a 4 s para los cinco terrenos.

Corrección por amortiguamiento, terreno C Tipo 1: η = √(10/(5 + ξ))
  ξ [%]      η Se(T_C) [g] Se(1 s) [g] Se(1 s)/Se5%
      2  1.195      1.0309      0.6185        1.195
      5  1.000      0.8625      0.5175        1.000
     10  0.816      0.7042      0.4225        0.816
     20  0.632      0.5455      0.3273        0.632
  En T = 0 la ordenada no depende de η: Se(0; ξ = 2 %) = 0.3450 g = a_g·S = 0.3450 g.

Tipo 1 frente a Tipo 2 en terreno C con la misma a_g = 0.3 g (en la norma cada tipo tiene su propia a_g):
  T = 0.10 s: Tipo 1 0.604 g, Tipo 2 1.125 g → mayor el Tipo 2
  T = 0.25 s: Tipo 1 0.862 g, Tipo 2 1.125 g → mayor el Tipo 2
  T = 0.50 s: Tipo 1 0.862 g, Tipo 2 0.562 g → mayor el Tipo 1
  T = 1.00 s: Tipo 1 0.517 g, Tipo 2 0.281 g → mayor el Tipo 1
  T = 2.00 s: Tipo 1 0.259 g, Tipo 2 0.084 g → mayor el Tipo 1
```

</details>

#### Mismo emplazamiento con EU, US y CO: formas simplificadas comprobadas a mano y la rama AU frente a la Tabla 6.4

<details><summary>Salida real de <code>python examples/spectra_multi_code_eu_us_co_same_site_hand_checks_of_simplified_shapes_and_au_shape_vs_table_6_4.py</code></summary>

```text
Códigos admitidos: ['EU', 'AU', 'SG', 'US', 'CO']; a_g = 0.25 g, suelo C, I = 1, R = q = 1. Sa en g.

  T [s]      EU      SG      US      CO
   0.00  0.2875  0.2875  0.1300  0.2875
   0.05  0.3953  0.3953  0.2356  0.4475
   0.10  0.5031  0.5031  0.3250  0.6075
   0.20  0.7188  0.7188  0.3250  0.7188
   0.50  0.7188  0.7188  0.3000  0.7188
   0.60  0.7188  0.7188  0.2500  0.7188
   1.00  0.4312  0.4312  0.1500  0.4650
   2.00  0.2156  0.2156  0.0750  0.2325
   3.00  0.0958  0.0958  0.0500  0.1550
   4.00  0.0539  0.0539  0.0375  0.1081
   5.00  0.0345  0.0345  0.0300  0.0692

Comprobación a mano:
  EU: Sa(0) = 0.2875, Sa(0.5) = 0.7188, Sa(1) = 0.4312, Sa(4) = 0.0539 → máx. diferencia 0.0e+00 g
  US: Sa(0) = 0.1300, Sa(0.2) = 0.3250, Sa(1) = 0.1500, Sa(4) = 0.0375 → máx. diferencia 0.0e+00 g
  CO: Sa(0) = 0.2875, Sa(0.5) = 0.7188, Sa(1) = 0.4650, Sa(5) = 0.0692 → máx. diferencia 0.0e+00 g
  US: S_S = 0.375 g, S_1 = 0.150 g, S_DS = 0.325 g, S_D1 = 0.150 g, T_0 = 0.09 s, T_s = 0.46 s
  CO: meseta 2,5·A_a·F_a = 0.719 g, T_C = 0,48·A_v·F_v/(A_a·F_a) = 0.65 s, T_L = 2,4·F_v = 3.72 s
  US con S_S = 0,885 g, S_1 = 0,402 g, T_L = 16 s, suelo C, R = 8: C_s = 0.0885 en la meseta y 0.0645 con T = 0,7792 s (ejemplo publicado: 0,0885 y 0,0645)
  Meseta más alta: EU (0.719 g) — el US la rebaja con el ⅔ de S_DS y la S_S inferida.

Con q = 3.0 el paquete divide el elástico: Se/q = 0.0958 g en T = 0 y 0.0180 g en T = 4 s. El espectro de cálculo de EN 1998-1 §3.2.2.5 tiene otra rama en 0–T_B y una cota inferior β·a_g (β = 0,2 recomendado) = 0.050 g, mayor que lo que da el paquete en 4 s.

AU (AS 1170.4): C_h(T) del paquete (a_g = 1, I = 1, R = 1) frente a la Tabla 6.4 a mano
  clase   0.00   0.05   0.10   0.30   0.50   1.00   1.50   2.00   3.00   máx. dif.
  Ae     0.800  1.575  2.350  2.347  1.408  0.704  0.469  0.264  0.117   5.6e-17
  Be     1.000  1.970  2.940  2.933  1.760  0.880  0.587  0.330  0.147   0.0e+00
  Ce     1.300  2.490  3.680  3.680  2.500  1.250  0.833  0.468  0.208   4.4e-16
  De     1.100  2.390  3.680  3.680  3.680  1.980  1.320  0.743  0.330   4.4e-16
  Ee     1.100  2.390  3.680  3.680  3.680  3.080  2.053  1.155  0.513   4.4e-16
  Con a_g = 0.25 g y clase Ce: Sa(0,5 s) = 0.25 × 2,50 = 0.625 g (k_p = 1, I = 1, R = 1). Tabla tomada de fuente secundaria: no usar para proyecto sin contrastarla en la norma.
design_spectrum('EU', soil_class='Ce'): ValueError «soil_class 'Ce' no válida para EU: use una de ['A', 'B', 'C', 'D', 'E']»
design_spectrum('US', soil_class='F'): ValueError «soil_class 'F' no válida para US: use una de ['A', 'B', 'C', 'D', 'E']»
design_spectrum('CO', soil_class='S1'): ValueError «soil_class 'S1' no válida para CO: use una de ['A', 'B', 'C', 'D', 'E']»
```

</details>

#### Newmark-Hall a partir de PGA, PGV y PGD: esquinas por intersección, amortiguamiento y percentil 84,1 %

<details><summary>Salida real de <code>python examples/spectra_newmark_hall_elastic_spectrum_from_pga_pgv_pgd_corner_periods_damping_and_84th_percentile.py</code></summary>

```text
PGA = 1.0 g, PGV = 121.92 cm/s, PGD = 91.44 cm;  a·d/v² = 6.03

  ξ [%]   pct    α_A    α_V    α_D a mano α_A T_c [s] T_d [s] Sa meseta [g] Sv [cm/s] Sd [cm]
      2  50.0  2.739  2.026  1.633      2.739   0.578   3.798         2.739     247.0   149.3
      5  50.0  2.116  1.650  1.385      2.116   0.609   3.957         2.116     201.2   126.7
     10  50.0  1.644  1.366  1.198      1.644   0.649   4.134         1.644     166.5   109.6
      2  84.1  3.659  2.916  2.418      3.659   0.622   3.908         3.659     355.5   221.1
      5  84.1  2.706  2.302  2.006      2.706   0.664   4.107         2.706     280.6   183.4
     10  84.1  1.985  1.837  1.694      1.985   0.723   4.345         1.985     224.0   154.9

Espectro mediano con ξ = 5 % (Sa en g; rama que manda):
  T =   0.020 s  Sa =  1.0000 g  S_d =    0.01 cm   PGA
  T =   0.030 s  Sa =  1.0000 g  S_d =    0.02 cm   PGA
  T =   0.060 s  Sa =  1.4351 g  S_d =    0.13 cm   rampa log-log
  T =   0.125 s  Sa =  2.1156 g  S_d =    0.82 cm   α_A·PGA
  T =   0.300 s  Sa =  2.1156 g  S_d =    4.73 cm   α_A·PGA
  T =   0.600 s  Sa =  2.1156 g  S_d =   18.92 cm   α_A·PGA
  T =   0.700 s  Sa =  1.8414 g  S_d =   22.41 cm   ω·α_V·PGV
  T =   1.000 s  Sa =  1.2890 g  S_d =   32.02 cm   ω·α_V·PGV
  T =   2.000 s  Sa =  0.6445 g  S_d =   64.04 cm   ω·α_V·PGV
  T =   3.900 s  Sa =  0.3305 g  S_d =  124.88 cm   ω·α_V·PGV
  T =   4.000 s  Sa =  0.3187 g  S_d =  126.69 cm   ω²·α_D·PGD
  T =   6.000 s  Sa =  0.1417 g  S_d =  126.69 cm   ω²·α_D·PGD
  T =  10.000 s  Sa =  0.0510 g  S_d =  126.69 cm   ω²·α_D·PGD
  T =  20.000 s  Sa =  0.0106 g  S_d =  104.84 cm   S_d → PGD
  T =  33.000 s  Sa =  0.0034 g  S_d =   91.44 cm   S_d → PGD
  T =  50.000 s  Sa =  0.0015 g  S_d =   91.44 cm   S_d → PGD

Continuidad (variación entre T·(1 − 1e-6) y T·(1 + 1e-6)): en T_c = 0.609 s 1.0e-06; en T_d = 3.957 s 3.0e-06. Con esquinas fijas en 0,5 y 4 s (versión 1.2) el salto en 0,5 s era de 2,12 g a 2.58 g para este movimiento.
Cociente 84,1 % / mediana en T = 0,3; 1; 5 s: 1.279, 1.395, 1.448
```

</details>

#### Correlación de Baker y Jayaram comprobada a mano y el «CMS» con mediana plana frente al espectro EC8

<details><summary>Salida real de <code>python examples/spectra_conditional_mean_spectrum_baker_jayaram_correlation_hand_check_and_flat_median_simplification.py</code></summary>

```text
T* = 0.759 s, Sa* = Se_EC8(T*) = 0,30·1,2·2,5·0,5/0.759 = 0.5929 g

   T [s] ρ paquete ρ a mano  CMS ε=1  CMS ε=2 a mano ε=2  Se EC8
   0.050    0.4846   (T<0,109)   0.4241   0.3034     0.3034  0.5400
   0.100    0.3520   (T<0,109)   0.3891   0.2553     0.2553  0.7200
   0.200    0.5310   0.5310   0.4371   0.3223     0.3223  0.9000
   0.300    0.6668   0.6668   0.4774   0.3844     0.3844  0.9000
   0.500    0.8478   0.8478   0.5370   0.4865     0.4865  0.9000
   0.759    1.0000   1.0000   0.5929   0.5929     0.5929  0.5929
   1.000    0.8992   0.8992   0.5553   0.5201     0.5201  0.4500
   1.500    0.7532   0.7532   0.5050   0.4302     0.4302  0.3000
   2.000    0.6528   0.6528   0.4731   0.3775     0.3775  0.2250
   3.000    0.5179   0.5179   0.4334   0.3168     0.3168  0.1000
   4.000    0.4285   0.4285   0.4089   0.2820     0.2820  0.0563

ρ del paquete frente a la fórmula para T_mín ≥ 0,109 s: máx. diferencia 1.1e-16.
Simetría ρ(T1, T2) = ρ(T2, T1): máx. diferencia 0.0e+00; ρ(T*, T*) = 1.0.
En T* el «CMS» vale Sa* para cualquier ε (0.5929 y 0.5929 g); lejos de T* cae como exp(−ε·σ·(1 − ρ)): en T = 0,05 s, 0.51·Sa* con ε = 2.
El «CMS» con ε = 2 queda por debajo del espectro EC8 en 5 de 11 periodos; con mediana plana, sin embargo, sube por encima del EC8 en periodos largos (0.282 frente a 0.056 g en 4 s): es el efecto de no usar un GMPE.
```

</details>

### 4. Selección, escalado y validación

#### Factor por mínimos cuadrados comprobado a mano, escalado por PGA y recorte a [0,25; 4]

<details><summary>Salida real de <code>python examples/scaling_uniform_least_squares_factor_hand_check_peak_scaling_and_clipping_el_centro_laquila_to_ec8.py</code></summary>

```text
Objetivo EC8 Tipo 1 B, a_g = 0,30 g; rango [0.152; 1.518] s, 50 periodos; límites SF [0.25; 4.0]

  registro               PGA SF paq. SF mano recortado en límites SF(T1) SF geom media esc./obj SF PGA
  El Centro 1940 NS    0.349   1.082   1.082     1.082       True  1.030   1.158          0.970  1.032
                      residuo Σ(obj − SF·Sa)²: mínimos cuadrados 0.6898, media geométrica 0.7856 (≥ el de mínimos cuadrados, como debe)
  L'Aquila 2009 HW1    0.259   1.539   1.539     1.539       True  1.664   1.638          0.962  1.388
                      residuo Σ(obj − SF·Sa)²: mínimos cuadrados 0.7658, media geométrica 0.8463 (≥ el de mínimos cuadrados, como debe)
  sintético débil      0.020  53.368  53.368     4.000      False 85.688  68.109          0.063 18.000
                      residuo Σ(obj − SF·Sa)²: mínimos cuadrados 2.7513, media geométrica 4.0904 (≥ el de mínimos cuadrados, como debe)

scale_factor_peak toma la PGA objetivo de Se(T = 0) = 0.360 g (= a_g·S). El SF de PGA y el espectral difieren porque el contenido en frecuencia del registro no es el del espectro.
```

</details>

#### Tres condiciones de EN 1998-1 §3.2.3.1.2 en un lote de 7 registros y factor común; caso en que manda la PGA media

<details><summary>Salida real de <code>python examples/validation_ec8_3_2_3_1_2_three_conditions_set_of_seven_records_common_factor_for_90_percent_and_mean_pga.py</code></summary>

```text
Objetivo EC8 Tipo 1, terreno B, a_g = 0,30 g → a_g·S = 0,36 g; 7 registros

T1 = 0.759 s, rango [0.152; 1.518] s
  Factores por mínimos cuadrados: ElCentro_NS 1.082, LAquila_HW1 1.539, SYN1_2Hz 1.371, SYN2_3Hz 1.362, SYN3_4Hz 1.651, SYN4_5Hz 1.675, SYN5_6Hz 1.744
  1) cr1 n≥3 True | cr4 PGA media 0.334 ≥ a_g·S 0.360: False | cr2 mín(media/Se) = 0.5871 ≥ 0,90: False | cr3 (recom.) 0.312 → all_criteria_ok = False
     λ_90 = 0,90/(0.5871 − 0,00005) = 1.5331; λ_PGA = 0.360/(0.3339 − 0,00005) = 1.0783 → λ = 1.534, manda el 90 % del espectro
  2) cr1 n≥3 True | cr4 PGA media 0.512 ≥ a_g·S 0.360: True | cr2 mín(media/Se) = 0.9006 ≥ 0,90: True | cr3 (recom.) 0.479 → all_criteria_ok = True

T1 = 1.6 s, rango [0.320; 3.200] s
  Factores por mínimos cuadrados: ElCentro_NS 1.059, LAquila_HW1 1.522, SYN1_2Hz 0.966, SYN2_3Hz 1.092, SYN3_4Hz 1.143, SYN4_5Hz 1.617, SYN5_6Hz 1.631
  1) cr1 n≥3 True | cr4 PGA media 0.293 ≥ a_g·S 0.360: False | cr2 mín(media/Se) = 0.7381 ≥ 0,90: False | cr3 (recom.) 0.251 → all_criteria_ok = False
     λ_90 = 0,90/(0.7381 − 0,00005) = 1.2194; λ_PGA = 0.360/(0.2934 − 0,00005) = 1.2272 → λ = 1.228, manda la PGA media (condición b)
  2) cr1 n≥3 True | cr4 PGA media 0.360 ≥ a_g·S 0.360: True | cr2 mín(media/Se) = 0.9064 ≥ 0,90: True | cr3 (recom.) 0.308 → all_criteria_ok = True
     Con λ = 1.220 (solo el 90 %): cr2 = True, cr4 = False (PGA media 0.358 g) → la versión 1.2, que no miraba la PGA, habría aceptado este lote 0.7 % por debajo de lo exigido.

Recomendación del validador con 7 registros: Using mean responses (≥7 records).
```

</details>

#### Ley de periodo de retorno de la ficha W00934 y factores del lote para 100, 475, 1000 y 2500 años

<details><summary>Salida real de <code>python examples/validation_hazard_scaling_return_period_law_w00934_ag_tr_100_475_1000_2500_and_set_scale_factors.py</code></summary>

```text
Ley de peligrosidad a_g(T_R) = 0,30·(T_R/475)^(1/3) [g]:
  T_R [años]  a_g [g] (T_R/475)^(1/3)      SF ficha SF/SF(475) ficha diferencia
         100   0.1785          0.5949  0.618–0.621            0.5906     -0.73 %
         475   0.3000          1.0000  1.049–1.049            1.0000     +0.00 %
        1000   0.3845          1.2816  1.332–1.338            1.2726     -0.70 %
        2500   0.5218          1.7395  1.838–1.838            1.7521     +0.73 %
  Ficha: a_g(1000) = 0,3845 g y a_g(2500) = 0,522 g. Los cocientes de los factores de la ficha siguen la ley con una desviación máxima de 0.73 %.

Lote a 475 años: factores por mínimos cuadrados [1.082, 1.539, 1.362], factor común λ = 1.567
    T_R  a_g [g]  ElCentro_NS  LAquila_HW1      SYN_3Hz mín media/Se PGA media/a_g·S cumple
    100   0.1785        1.009        1.435        1.270       0.9006          1.5219   True
    475   0.3000        1.696        2.412        2.135       0.9006          1.5222   True
   1000   0.3845        2.174        3.091        2.736       0.9006          1.5223   True
   2500   0.5218        2.950        4.196        3.713       0.9006          1.5224   True

El cociente media/Se varía 0.0e+00 entre periodos de retorno (el de PGA solo por el redondeo a 4 decimales del validador): escalar lote y objetivo por el mismo k deja la validación igual, como predice la linealidad del espectro elástico.
```

</details>

#### Selección de 7 entre 12 candidatos: filtro, error espectral y comprobación EC8 del lote

<details><summary>Salida real de <code>python examples/selection_record_selector_twelve_candidates_metadata_filter_spectral_mse_ranking_and_ec8_check.py</code></summary>

```text
Filtro: Mw 6,0–7,5; Rjb 0–50 km; vs30 180–800 m/s
  excluido SYN04: Mw 5.6, Rjb 15.0, vs30 400.0
  excluido SYN05: Mw 6.2, Rjb 70.0, vs30 380.0
  excluido SYN06: Mw 6.7, Rjb 30.0, vs30 150.0
  excluido SYN09: Mw 7.9, Rjb 40.0, vs30 300.0

12 candidatos → 8 tras el filtro → 7 seleccionados (orden por error espectral):
   # registro         SF en límites  MSE [g²]    PGA PGA esc. sin comprobar  
   1 LAquila_HW1   1.539       True   0.01515  0.259    0.399 Rjb, Rrup, vs30
   2 SYN07         1.325       True   0.01522  0.280    0.371 Mw, Rrup       
   3 ElCentro_NS   1.082       True   0.01546  0.349    0.377 Rjb            
   4 SYN10         1.355       True   0.03320  0.240    0.325 —              
   5 SYN03         0.964       True   0.06936  0.250    0.241 —              
   6 SYN08         1.072       True   0.07832  0.350    0.375 —              
   7 SYN02         1.087       True   0.09764  0.220    0.239 —              
  3 de 7 entran con algún criterio sin comprobar (dato desconocido).

EC8 §3.2.3.1.2 del lote elegido: n = 7 (True), PGA media 0.333 g frente a a_g·S 0.360 g (False), mín(media/Se) = 0.674 (False) → False
Los factores individuales minimizan el error de cada registro, no garantizan la media: hace falta un factor común λ = 1.336 (ver el ejemplo de validación EC8).
```

</details>

#### Comprobación previa tipo ASCE 7 con 11 registros: 100 % de una componente frente al 90 % de RotD100

<details><summary>Salida real de <code>python examples/validation_asce7_screening_eleven_records_single_component_100_percent_check_vs_90_percent_rotd100_rule.py</code></summary>

```text
MCE_R: S_MS = 1,5 g, S_M1 = 0,9 g → T_0 = 0.12 s, T_s = 0.60 s; T1 = 1.0 s, rango [0.2; 2.0] s
Factores por mínimos cuadrados: ElCentro_NS 1.99, LAquila_HW1 2.85, SYN_1Hz 1.27, SYN_1.5Hz 1.19, SYN_2Hz 1.50, SYN_2.5Hz 1.34, SYN_3Hz 2.08, SYN_4Hz 1.68, SYN_5Hz 1.53, SYN_6Hz 2.46, SYN_8Hz 1.99
   7 registros: n ≥ 11 False, mín(media/MCE_R) = 0.432, ≥ 100 % False, ≥ 90 % False → all_criteria_ok = False
  11 registros: n ≥ 11 True, mín(media/MCE_R) = 0.664, ≥ 100 % False, ≥ 90 % False → all_criteria_ok = False

Factor común para el 100 % (validador): λ = 1.507 → mín = 1.0005, all_criteria_ok = True
Factor común para el 90 % (regla de la norma, aquí sobre componentes individuales): λ = 1.356 → mín = 0.9002; el validador lo rechaza: all_criteria_ok = False
El 100 % pide 1.111 veces más amplitud que el 90 %. Con RotD100 de pares reales la media sube respecto a una componente y el factor necesario baja todavía más; el paquete no calcula RotD100.
Clave 'scope' del resultado: screening: single-component mean >= 100 % of target; the standard uses RotD100 of pairs >= 90 %
```

</details>

#### Ajuste espectral en frecuencia frente a escalado uniforme, medido con la solución exacta

<details><summary>Salida real de <code>python examples/matching_frequency_domain_spectral_match_el_centro_to_ec8_vs_uniform_median_scaling_and_independent_spectrum_check.py</code></summary>

```text
El Centro NS → EC8 Tipo 1 B, a_g = 0,30 g. Sa [g] con la solución exacta (independiente del ajuste) y,
para el registro ajustado, también la Sa que declara el propio ajuste:
  T [s] objetivo original ajuste FFT   error su motor uniforme   error
   0.10    0.720    0.570      0.711   -1.2%    0.712    0.721   +0.2%
   0.15    0.900    0.582      0.885   -1.7%    0.884    0.736  -18.2%
   0.20    0.900    0.650      0.889   -1.2%    0.890    0.823   -8.6%
   0.30    0.900    0.707      0.887   -1.5%    0.887    0.895   -0.5%
   0.50    0.900    0.831      0.914   +1.5%    0.915    1.052  +16.9%
   0.75    0.600    0.582      0.570   -5.0%    0.570    0.736  +22.7%
   1.00    0.450    0.515      0.492   +9.3%    0.492    0.652  +44.8%
   1.50    0.300    0.190      0.278   -7.3%    0.278    0.240  -20.0%
   2.00    0.225    0.178      0.226   +0.4%    0.226    0.225   -0.0%

spectral_match: 4 iteraciones, converged = True, error máx. según su motor 9.4 %; historia [36.7, 22.3, 12.7, 9.4] %
  error máx. medido con la solución exacta: 9.3 % en T = 1.0 s, donde su motor da 0.492 g y la exacta 0.492 g; diferencia máx. entre ambas 0.14 %
match_to_target: factor 1.2657 en 5 iteraciones, converged = False, error máx. 44.8 % (su motor) / 44.8 % (exacta)
  un único factor: Sa_uniforme/Sa_original = 1.2657–1.2657 en todos los periodos

Efecto en el registro: PGA 0.349 → 0.432 g (FFT) y 0.441 g (uniforme); Arias 1.824 → 2.675 m/s (FFT)
Correlación original–ajustado (FFT): 0.984 con retardo 0 muestras: la fase se conserva (la ganancia es real y positiva) y la forma de onda cambia poco.
Con el mismo objetivo y tolerancia, el ajuste en frecuencia queda más cerca (9.3 % frente a 44.8 %).
```

</details>

#### Agrupamiento PCA + k-medias de los registros de catálogo: corticales frente a subducción

<details><summary>Salida real de <code>python examples/selection_clustering_pca_kmeans_catalog_records_by_magnitude_distance_vs30_pga_crustal_vs_subduction.py</code></summary>

```text
k = 2: varianza explicada por PC1 y PC2 = 0.558 + 0.258 = 0.815
  grupo 0: 5 registros, Mw medio 8.60, Rrup medio 83 km, origen {'RENADIC': 5} → pureza 100% (RENADIC)
    Concepcion_2010_CCSP_L, Llolleo_1985_N10E, Constitucion_2010_L, Angol_2010_L, ConcepcionCentro_2010_L
  grupo 1: 6 registros, Mw medio 6.90, Rrup medio 7 km, origen {'PEER': 5, 'ESM': 1} → pureza 83% (PEER)
    RSN1086_NORTHR_SYL360, RSN752_LOMAP_CAP000, RSN6_IMPVALL_I-ELC180, RSN1119_KOBE_TAK000, RSN1244_CHICHI_CHY101-N, LAquila_2009_AQK_EW

k = 3: varianza explicada por PC1 y PC2 = 0.558 + 0.258 = 0.815
  grupo 0: 7 registros, Mw medio 7.03, Rrup medio 12 km, origen {'PEER': 5, 'RENADIC': 1, 'ESM': 1} → pureza 71% (PEER)
    RSN1086_NORTHR_SYL360, RSN752_LOMAP_CAP000, RSN6_IMPVALL_I-ELC180, RSN1119_KOBE_TAK000, RSN1244_CHICHI_CHY101-N, Llolleo_1985_N10E, LAquila_2009_AQK_EW
  grupo 1: 3 registros, Mw medio 8.80, Rrup medio 96 km, origen {'RENADIC': 3} → pureza 100% (RENADIC)
    Concepcion_2010_CCSP_L, Angol_2010_L, ConcepcionCentro_2010_L
  grupo 2: 1 registros, Mw medio 8.80, Rrup medio 85 km, origen {'RENADIC': 1} → pureza 100% (RENADIC)
    Constitucion_2010_L

Cargas de la PC1 (calculadas aquí con NumPy): Mw +0.64, Rrup +0.62, PGA +0.45, vs30 +0.01
Con k = 2 los 5 registros de RENADIC (Mw 7,8–8,8, Rrup 42–110 km) caen en el mismo grupo; la PC1 la dominan Mw y Rrup, que en este catálogo pequeño separan subducción de corteza.
Para seleccionar registros esto es solo exploratorio: no sustituye a un filtro por Mw, distancia y suelo.
```

</details>

### 5. Integración y entregables

#### Servicios funcionales: parseo, espectro, factor de escala y selección con errores tipados

<details><summary>Salida real de <code>python examples/services_functional_api_parse_record_compute_spectrum_scale_factor_select_records_and_typed_errors.py</code></summary>

```text
parse_record: ElCentro_services, 2688 muestras, Δt = 0.02 s, 53.74 s, PGA = 0.3487 g, PGV = 39.3 cm/s, D5-95 = 24.42 s
compute_spectrum: 80 periodos, Sa máx = 0.921 g en T = 0.25 s; igual a ResponseSpectrum: True
compute_scale_factor(uniform): SF = 1.0823, recortado 1.0823, en límites True, extras ['T_high', 'T_low', 'mean_ratio']
compute_scale_factor(peak): SF = 1.0323, recortado 1.0323, en límites True, extras ['PGA_record_g', 'PGA_target_g']
  SpectralScaler directo: SF = 1.0823
select_records: 4 candidatos → 3 tras filtro Mw 6–7 → 2: ElCentro_services (SF 1.08, Mw None), SYN2 (SF 3.52, Mw 6.8)

Errores tipados (todos son RecordError y ValueError):
  parse_record fmt='xyz': ParseError (ValueError: True) «Formato no soportado: 'xyz'»
  compute_scale_factor T_low ≥ T_high: ScalingError (ValueError: True) «Rango [T_low, T_high] invalido»
  select_records n_select = 0: SelectionError (ValueError: True) «n_select debe ser > 0»
  compute_spectrum n_T = 1: RecordError (ValueError: True) «n_T debe ser >= 2»
```

</details>

#### API REST con `TestClient`: rutas, errores 400/422 y el endpoint de ajuste espectral sin montar

<details><summary>Salida real de <code>python examples/rest_api_testclient_info_spectrum_scale_select_400_errors_and_unmounted_spectral_match_endpoint.py</code></summary>

```text
GET /api/records/info → groundmotions 1.4.0 (OpenAPI: 1.4.0); rutas ['/api/records/info', '/api/records/spectrum', '/api/records/scale', '/api/records/select']
POST /spectrum (El Centro 0–20 s) → 200: PGA 0.3487 g, Sa máx 0.853 g en T = 0.60 s; máx |API − ResponseSpectrum| = 0.0e+00 g
POST /scale (uniform) → 200: SF = 1.0828, recortado 1.0828, en límites True
POST /scale (peak) → 200: SF = 1.0323, recortado 1.0323, en límites True
POST /select (Mw 6–7,5) → 200: 3 candidatos, 2 tras filtro: SF 4.00 Mw 6.2 Rjb 12.0, SF 4.00 Mw None Rjb 20.0
  serie sin aceleraciones: 400 — accel_g requerido si kind='series'
  método desconocido: 422 — 1 error(es) de validación
  rango invertido: 400 — ScalingError: Rango [T_low, T_high] invalido
  n_T fuera de rango: 422 — 1 error(es) de validación

POST /api/records/spectral-match sin registrar → 404
Tras register_spectral_match_endpoint(app) → factor uniforme 1.0817, error máx. 23.7 %, converged = False (un solo factor: la forma no cambia)
```

</details>

#### Guion OpenSeesPy de un IDA de 1 GDL: 3 registros × 5 factores, compilado y contado

<details><summary>Salida real de <code>python examples/ida_opensees_script_generator_sdof_three_records_five_scale_factors_text_only_compiled_counted_and_rayleigh_check.py</code></summary>

```text
SDOF: m = 100.0 t, T = 0.759 s → ω = 8.2782 rad/s, k = m·ω² = 6852.9 kN/m; a₀ = 2ξω = 0.82782 1/s

Guion escrito en out/ida_sdof_opensees.py: 268 líneas, compila sin errores
  n_records = 3, n_scales = 5, n_analyses = 15; 'ops.analyze(' aparece 15 veces; 15 ficheros de salida distintos; 189 llamadas ops.*
  a₀ en el guion = 0.82782 (a mano 0.82782); duración de cada análisis = NPTS·DT = 30 s
  Primer bloque de análisis:
    | # ===== Analisis 1/15: record 'ElCentro_NS_g.txt', escala 0.5 =====
    | build_model()
    | ops.timeSeries('Path', 101, '-dt', 0.02, '-filePath', 'ElCentro_NS_g.txt', '-factor', G * 0.5)
    | ops.pattern('UniformExcitation', 201, 1, '-accel', 101)
    | ops.recorder('Node', '-file', 'ida_r0_s0.out', '-time', '-node', 2, '-dof', 1, 'disp')
  openseespy instalado: False. El generador no ejecuta nada en ningún caso.

Validación de la entrada (Pydantic):
  registros duplicados: ValidationError — Value error, Nombres de registros duplicados.
  factor no positivo: ValidationError — Value error, Factor de escala no positivo: 0.0.
  sin modelo: ValidationError — Value error, Debe darse 'model_snippet' o 'sdof'.
  sin Δt del registro: ValidationError — Field required
```

</details>

#### Puente con seismodyn: entradas del IDA y Sa(T1) de respaldo frente al espectro directo

<details><summary>Salida real de <code>python examples/ida_seismodyn_bridge_inputs_dictionary_and_sa_t1_fallback_intensities_vs_direct_response_spectrum.py</code></summary>

```text
build_ida_inputs: T1 = 0.759 s, ξ = 0.05, IM = Sa_T1, 8 entradas; la primera: {'name': 'ElCentro_NS', 'SF': 0.5, 'dt': 0.02, 'npts': 2688}
seismodyn instalado: False
run_ida_via_dynamicsjm: used_dynamicsjm = False; extras = {'note': 'fallback Sa(T1) — DynamicsJm no disponible'}

  registro       SF Sa(T1) puente [g] directo [g] SF·Sa(T1; 1)
  ElCentro_NS   0.5            0.2877      0.2877       0.2877
  ElCentro_NS   1.0            0.5755      0.5755       0.5755
  ElCentro_NS   1.5            0.8632      0.8632       0.8632
  ElCentro_NS   2.0            1.1509      1.1509       1.1509
  LAquila_HW1   0.5            0.1782      0.1782       0.1782
  LAquila_HW1   1.0            0.3563      0.3563       0.3563
  LAquila_HW1   1.5            0.5345      0.5345       0.5345
  LAquila_HW1   2.0            0.7127      0.7127       0.7127

Máxima diferencia entre el puente, el cálculo directo y la linealidad: 6.2e-14 g. La curva IDA (respuesta frente a IM) la tiene que dar un modelo estructural; el puente solo aporta la IM.
```

</details>

#### Puente de datos a SAP2000: función espectral EC8 y caso de espectro sobre un modelo canónico, sin abrir SAP2000

<details><summary>Salida real de <code>python examples/sap2000_bridge_ec8_spectrum_function_and_response_spectrum_load_case_on_canonical_model_without_sap.py</code></summary>

```text
SpectrumDefinition 'EC8_T1_C_025g': 41 puntos, ξ = 0.05, Sa(0) = 0.2875 g, meseta 0.7188 g, Sa(4 s) = 0.0539 g
LoadCase 'RS_X': tipo ResponseSpectrum, patterns (('EC8_T1_C_025g', 9.80665),) (Sa[g]·9,80665 = m/s²), Mass Source (('DEAD', 1.0), ('LIVE', 0.3))

apply_spectrum_to_model: casos ['DEAD', 'LIVE', 'MODAL'] → ['DEAD', 'LIVE', 'MODAL', 'RS_X']
  campos conservados: {'project': True, 'stories': True, 'combinations': True, 'elements': True}
  Model.to_dict → 3560 caracteres en out/modelo_con_espectro.json; ¿aparece la función espectral (sus Sa) en el modelo? False; ¿la dirección U1? False
  Repetir con case_name existente: 4 casos (se conserva el existente, no se duplica)

Rechazos:
  modelo sin caso modal: ValueError «El modelo debe contener un caso modal previo (buscado 'MODAL') antes de agregar un espectro de respuesta.»
  modelo sin Mass Source: ValueError «El modelo debe tener una Mass Source definida antes de aplicar un espectro.»
  caso sin Mass Source: ValueError «Mass Source es obligatoria para construir un caso de espectro de respuesta.»
  periodos y Sa de distinta longitud: ValueError «Longitud de períodos (41) != aceleraciones (40)»
  amortiguamiento 1,5: ValueError «damping_ratio debe estar en [0, 1], obtenido 1.5»
```

</details>

#### Flujo completo: filtro, selección, escalado EC8, exportación, memoria y gráficos

<details><summary>Salida real de <code>python examples/end_to_end_filter_select_scale_ec8_validate_export_at2_csv_json_markdown_report_and_plots.py</code></summary>

```text
1) Filtro: 10 → 7 (excluidos: SYN04, SYN05, SYN08)
2) Selección: 7 registros: ElCentro_NS ×0.92, SYN07 ×1.27, LAquila_HW1 ×1.28, SYN06 ×1.04, SYN03 ×1.21, SYN02 ×1.08, SYN01 ×1.39
3) EC8: antes mín(media/Se) = 0.606, PGA media 0.288 g → λ = 1.485 → mín = 0.900, PGA media 0.427 g ≥ 0.287: all_criteria_ok = True
4) Exportados 21 ficheros en end_to_end/records/; memoria seleccion.md (40 líneas). Tabla de la memoria:
   | # | Name | Event | Mw | Rjb (km) | Vs30 (m/s) | PGA (g) | SF | Scaled PGA (g) |
   |---|------|-------|----|----------|------------|---------|----|---------------|
   | 1 | ElCentro_NS | Imperial Valley 1940 | 6.95 | — | 213 | 0.349 | 1.369 | 0.477 |
   | 2 | SYN07 | sintético | 6.10 | 9.0 | 330 | 0.240 | 1.886 | 0.453 |
   | 3 | LAquila_HW1 | L'Aquila 2009 | 6.30 | — | — | 0.259 | 1.898 | 0.492 |
   | 4 | SYN06 | sintético | 6.90 | 18.0 | 240 | 0.280 | 1.551 | 0.434 |
   | 5 | SYN03 | sintético | 7.10 | 35.0 | 220 | 0.180 | 1.794 | 0.323 |
   | 6 | SYN02 | sintético | 6.80 | 22.0 | 300 | 0.250 | 1.603 | 0.401 |
   | 7 | SYN01 | sintético | 6.30 | 14.0 | 260 | 0.200 | 2.059 | 0.412 |
5) Gráficos: ['acelerogramas.png', 'espectros.png'] (289 kB en total)
```

</details>

## Verificación

- Espectro de respuesta: `tests/test_correcciones_1_3_0.py` compara `ResponseSpectrum` con la recurrencia exacta para excitación lineal a trozos (Nigam y Jennings, escrita en el propio test) de 0,01 a 1 s con El Centro (tolerancia 0,5 %; medido ≤ 0,26 %), comprueba Sa(0) = PGA y el ancla W00021 (S_d(0,444 s) = 3,79 cm a 1 %). `test_golden_el_centro.py` y `test_response_spectrum_numeric.py` anclan `build_response_spectrum` a la misma ficha y a las hojas del HW1.
- Intensidad: PGA de la ficha W00010, D5-95 en la banda de la literatura y Arias/CAV acotados por plausibilidad física (`test_golden_el_centro.py`); Arias de una señal armónica frente a la forma cerrada y escalado con SF² (`test_golden_fichas_seismic_records.py`).
- Normas: ordenadas de EN 1998-1 Tipo 1 terreno B a mano y protocolo de escalado de W00934 (`test_golden_fichas_seismic_records.py`); factores de Newmark-Hall, esquinas y continuidad; condición de PGA media de EN 1998-1 §3.2.3.1.2 con un lote que solo cambia a_g·S (`test_correcciones_1_3_0.py`).
- Datos que no se inventan: metadatos desconocidos como `None` en RENADIC, ESM, flat-file y catálogos, Δt obligatorio, unidad desconocida rechazada, Rjb = 0 como dato (`test_renadic_no_inventa_metadatos.py`, `test_b51_from_at2_y_selection_no_inventan_datos.py`, `test_correcciones_1_3_0.py`).
- Cada corrección de la 1.3.0 tiene su test en `tests/test_correcciones_1_3_0.py`; ejecutados contra el código de la 1.2, fallan todos menos el de un periodo que no cambia (T = 1 s).
- `tests/test_examples.py` ejecuta los 30 ejemplos como subprocesos en ubuntu y windows × Python 3.11–3.13.

## Limitaciones

- Dos motores de espectro con convenios distintos: `ResponseSpectrum` (β = 1/6 con subpasos hasta T/50, Sa = ω²·S_d en g), `services.build_response_spectrum` (β = 1/4 con el Δt del registro; Sa total y PSa en m/s²; con Δt = 0,02 s se desvía hasta un 18 % en T = 0,05 s). Los módulos de ajuste usan `ResponseSpectrum` desde la 1.4.0.
- `spectral_matching.match_to_target` es un único factor uniforme (la mediana de los cocientes), no un ajuste; `matching.spectral_match` modifica el espectro con una ganancia en frecuencia y conserva la fase, sin ondículas. El endpoint `/api/records/spectral-match` no se monta en `create_app()`.
- `ASCE7Validator` es un filtro previo (componente única, 100 % del objetivo, [0,2T1; 2T1]); la norma (ASCE 7-16/7-22 cap. 16, contrastado solo con fuentes secundarias) usa la media de RotD100 de 11 pares al 90 % en su propio rango de periodos.
- `design_spectrum`: la rama EU/SG es el elástico Tipo 1 con η = 1 dividido por q (no el espectro de cálculo de §3.2.2.5, que tiene otra rama corta y la cota β·a_g); la US usa las tablas 11.4-1 y 11.4-2 de ASCE 7-16 (fuente secundaria) con `ss_g`, `s1_g` y `TL_s`; sin ellos infiere S_S = 1,5·a_g y S_1 = 0,6·a_g, y en ningún caso aplica las cotas mínimas de C_s ni el aumento de §11.4.8; la CO usa desde la 1.4.0 F_a(A_a) y F_v(A_v) de las tablas A.2.4-3 y A.2.4-4 de NSR-10 y T_L = 2,4·F_v, con A_v = A_a si no se da `av_g`, y aplica la rampa T < T_0 también al periodo fundamental; la AU (AS 1170.4) usa desde la 1.3.1 el C_h(T) de la Tabla 6.4 para las clases Ae-Ee (`as1170_4_spectral_shape`); hasta la 1.3.0 era una forma propia con una meseta de 3,3·C_h, un 17 % por encima de la tabla en la clase Ce. Las expresiones de la tabla están tomadas de la ayuda de RAM Structural System (fuente secundaria): no se han contrastado en el texto de la norma. El anejo nacional de Singapur no está contrastado.
- `cms_spectrum` supone mediana ln Sa plana y σ única: fuera de T* el resultado no es un espectro de escenario y en periodos largos supera al espectro EC8.
- `EC8Validator` comprueba [0,2T1; 2T1] completo, lo publica en `T_range` y lanza `ValueError` si el objetivo no lo cubre; rechaza lotes con registros repetidos (no detecta copias recortadas, filtradas o remuestreadas); si a_g·S no se pasa, lo extrae del objetivo (Se(0) o extrapolación lineal de los dos primeros puntos). El criterio del 50 % individual es una recomendación sin respaldo en EC8. `EC8Validator` publica los cocientes redondeados a 4 decimales.
- Corrección de línea base: `park_otsuka` y `baseline_correction` reducen la deriva de la velocidad pero no la anulan ni corrigen el desplazamiento; la atribución «Park-Otsuka» no se ha podido contrastar.
- Metadatos de los catálogos transcritos sin contrastar con los flat-files de PEER, RENADIC y ESM; los registros de HW1 y el de L'Aquila sin ruta son ruido blanco modulado con la PGA del catálogo. La cabecera ESM se ha probado con dos ficheros de AFAD (mismo formato DYNA 1.2), no con una descarga de ESM; una unidad desconocida se rechaza.
- `integration.seismodyn_bridge` no puede llamar a la firma actual de `seismodyn.services.analysis.run_ida` y siempre devuelve Sa(T1) de cada registro escalado; no es un IDA. `idagen` solo escribe texto: `timeSeries Path` necesita ficheros de valores sin cabecera, y `gm_dt` es obligatorio (uno común o uno por registro). El visor de `web/` calcula el espectro de una señal de demostración, no de un registro.
- `sap_bridge`: el `Model` canónico no guarda la función espectral ni la dirección; el caso modal se exige por tipo, no por nombre. `_common/csi_types.CSIFrameForce.to_canonical_units` importa un módulo vendorizado que no está (no se alcanza desde la API pública).
- Dos funciones `cross_correlate` con firmas distintas (`cross_correlation`, con retardo y mismo Δt; `analysis`, coeficiente con remuestreo). g = 9,81 en unos módulos y 9,80665 en otros (diferencia de 0,03 % en Arias). `SeismicRecord.synthetic` es ruido blanco modulado y trae metadatos de ejemplo (Mw 6,5, Rjb 20 km, vs30 360 m/s).
- El visor `streamlit_viewer.py` no está cubierto por los ejemplos (solo su espectro y la lectura, por test).

## Normas y referencias

- EN 1998-1:2004 §3.2.2.2 (espectro elástico, Tablas 3.2 y 3.3, contrastadas con manuales de programas que las reproducen) y §3.2.3.1.2(4) (tres condiciones de un lote de acelerogramas, contrastadas con Lu, Chen y Liang 2015 y Craifaleanu y Borcia 2012); la cota β·a_g de §3.2.2.5 (β = 0,2 recomendado) contrastada con fuentes secundarias; la expresión de η y su cota 0,55, sin contrastar.
- ASCE 7-16/7-22 cap. 16: 11 pares y media de RotD100 ≥ 90 % del objetivo, contrastado solo con fuentes secundarias; §11.4 (forma del espectro) y tablas de sitio según [S. K. Ghosh Associates](https://www.skghoshassociates.com/blog/a-few-things-you-need-to-know-about-the-new-site-coefficients-in-asce-7-16/), y C_s según el [ejemplo de SkyCiv](https://skyciv.com/docs/tech-notes/loading/asce-7-16-seismic-load-calculation-example/).
- Newmark, N. M. y Hall, W. J. (1982), *Earthquake Spectra and Design*, EERI: factores α = c + d·ln(ξ %) y construcción del espectro, contrastados con una reproducción docente en línea (el localizador en Chopra, *Dynamics of Structures*, §6.9, sin contrastar). Recurrencia exacta para excitación lineal a trozos (Nigam y Jennings; Chopra §5.2, localizador sin contrastar), comprobada numéricamente: tiende a la PGA cuando T → 0 y coincide con el Newmark β = 1/6 con subpasos a ≤ 0,05 % en 0,75–4 s.
- Arias, A. (1970), A measure of earthquake intensity; Trifunac, M. D. y Brady, A. G. (1975), A study on the duration of strong earthquake ground motion, *BSSA* 65(3).
- Baker, J. W. y Jayaram, N. (2008), Correlation of spectral acceleration values from NGA ground motion models, *Earthquake Spectra* 24(1); Baker, J. W. (2011), Conditional mean spectrum, *J. Struct. Eng.* 137(3).
- Mavroeidis, G. P. y Papageorgiou, A. S. (2003), A mathematical representation of near-fault ground motions, *BSSA* 93(3).
- Ancheta, T. et al. (2014), NGA-West2 database, *Earthquake Spectra* 30(3) (formato AT2).
- UPC, Máster en Ingeniería Estructural y de la Construcción: fichas W00010 (El Centro), W00021 (S_d = 3,79 cm), W00034 (reglas de selección) y W00934 (escalado del Workshop 2), y las hojas de espectros del ejercicio HW1.

## Licencia

MIT. Consulta [LICENSE](LICENSE).

---

Parte de **Loadpath**, la colección de librerías estructurales de código abierto de [Jesús Murgas](https://github.com/jmurgass99).
