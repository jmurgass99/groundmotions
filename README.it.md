# groundmotions — registrazioni sismiche in Python: lettura, elaborazione, spettri, selezione e scalatura

[Español](README.md) · [English](README.en.md) · [Português](README.pt.md) · **Italiano**

Lettura di accelerogrammi PEER AT2, CSV/ASCII ed ESM, cataloghi di metadati e database locale con flat-file, correzione della linea di base e filtri Butterworth, misure di intensità (Arias, Husid, D5-95, CAV), spettri di risposta elastici confrontati con la soluzione esatta, spettri elastici della EN 1998-1 e forme semplificate della ASCE 7 e della NSR-10, spettro di Newmark-Hall, filtraggio, selezione e scalatura delle registrazioni, verifica delle tre condizioni della EN 1998-1 §3.2.3.1.2 per un gruppo, correlazione spettrale di Baker e Jayaram, adattamento spettrale in frequenza, impulsi di campo vicino, script OpenSeesPy per IDA, ponte di dati verso SAP2000 e API REST. Dipendenze: `numpy`, `scipy`, `pydantic`.

[![CI](https://github.com/jmurgass99/groundmotions/actions/workflows/ci.yml/badge.svg)](https://github.com/jmurgass99/groundmotions/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

## Quale problema risolve

Prima di un'analisi dinamica non lineare c'è un lavoro preliminare che di solito si fa a mano e senza tracce: leggere registrazioni in formati diversi e in unità diverse, sapere quali metadati sono davvero noti, calcolarne lo spettro senza che l'integratore fallisca ai periodi brevi, sceglierne alcune che somiglino allo spettro di progetto, scalarle e verificare che il gruppo soddisfi quanto chiede la norma. `groundmotions` copre questo tratto con oggetti piccoli (`SeismicRecord`, `ResponseSpectrum`, `RecordFilter`, `RecordSelector`, `SpectralScaler`, `EC8Validator`) che restituiscono array e dizionari. Ciò che non si sa resta `None` (una distanza sconosciuta non è 0, che significherebbe «sulla faglia»), e gli output dicono quale criterio non è stato possibile verificare e perché.

**Usalo quando**

- devi leggere accelerogrammi PEER AT2, colonne CSV/ASCII in g, mg, m/s², cm/s² o gal, o file con intestazione ESM, ed esportarli in AT2, CSV o JSON;
- vuoi lo spettro di risposta elastico di una registrazione con un integratore che non diverge ai periodi brevi (sottopassi fino a T/50, errore ≤ 0,3 % rispetto alla soluzione esatta nell'esempio di El Centro), o misure di intensità (Arias, D5-95, CAV);
- stai preparando un gruppo per un'analisi nel tempo: filtrare per Mw, distanza e vs30 senza scartare in silenzio ciò che è sconosciuto, scalare ai minimi quadrati, cercare il fattore comune che soddisfa la EN 1998-1 §3.2.3.1.2 (numero di registrazioni, PGA media ≥ a_g·S e 90 % dello spettro in [0,2T1; 2T1]) e scrivere la relazione in Markdown;
- ti serve uno spettro elastico della EN 1998-1 (Tipi 1 e 2, terreni A–E, η), quello di Newmark-Hall a partire da PGA, PGV e PGD, o confrontare forme spettrali tra norme;
- vuoi generare lo script OpenSeesPy di un IDA, passare uno spettro a un modello canonico per SAP2000 o esporre il calcolo via REST.

**Non usarlo per**

- ottenere lo spettro di progetto di un sito al di fuori della EN 1998-1: i rami US e CO di `design_spectrum` sono semplificati (US: S_S = 1,5·a_g e S_1 = 0,6·a_g se non si forniscono `ss_g` e `s1_g`; CO: A_v = A_a se non si fornisce `av_g`) e quello AU (AS 1170.4) segue la Tabella 6.4 come la riporta una fonte secondaria;
- certificare un gruppo secondo la ASCE 7: `ASCE7Validator` lavora con una componente per registrazione ed esige il 100 % dell'obiettivo; la norma usa la media del RotD100 di coppie al 90 %;
- un CMS vero: `cms_spectrum` suppone una mediana piatta e non usa alcuna legge di attenuazione;
- scaricare registrazioni: `PEERDatabase`, `ESMDatabase` e `CESMDDatabase` non scaricano nulla; i cataloghi contengono solo metadati trascritti, non confrontati con i flat-file;
- un adattamento spettrale di produzione: `matching.spectral_match` applica un guadagno in frequenza (non ondine) e giudica la convergenza con un Newmark al Δt della registrazione, che sbaglia ai periodi brevi.

## Installazione

```bash
pip install git+https://github.com/jmurgass99/groundmotions.git
```

Extra: `api` (FastAPI, uvicorn, httpx), `ui` (visualizzatore Streamlit, matplotlib, pandas), `xlsx` (openpyxl), `test` (pytest, hypothesis, openpyxl). Per lo sviluppo: `git clone`, `pip install -e ".[test,api,ui]"`, `pytest -q` (32 file di test; `tests/test_examples.py` esegue i 30 esempi come sottoprocessi). Su Windows, se la console non è UTF-8, esegui gli esempi con `python -X utf8 examples/<nome>.py`.

## Capacità

| Capacità | Moduli | Norma o riferimento | Casi d'uso |
|---|---|---|---|
| Registrazioni: lettura PEER AT2, CSV/ASCII con unità dichiarata ed ESM; scrittura AT2, CSV e JSON; cataloghi di metadati (PEER NGA-West2, RENADIC, L'Aquila 2009, HW1) con sostituti sintetici dichiarati; database locale con flat-file e interrogazione per filtro; relazione Markdown di una selezione | `record`, `parsers`, `catalogs`, `database`, `filter`, `export` | Formato PEER NGA-West2 (Ancheta et al. 2014); scheda W00010 (El Centro, Δt = 0,02 s, PGA 0,349 g) | [5 casi](#1-registrazioni-lettura-cataloghi-e-database) |
| Elaborazione e intensità: Arias, Husid, D5-95 e D5-75, CAV, a_rms e PGV; correzione della linea di base; filtro Butterworth a fase nulla; correlazione incrociata e rilevamento dei duplicati; impulso di velocità di Mavroeidis e Papageorgiou | `intensity_measures`, `filter`, `baseline_correction`, `signal_processing`, `cross_correlation`, `analysis`, `near_fault_pulses` | Arias (1970); Trifunac e Brady (1975); Mavroeidis e Papageorgiou (2003); scheda W00034 | [6 casi](#2-elaborazione-del-segnale-e-intensità) |
| Spettri: spettro di risposta elastico (β = 1/6 con sottopassi e β = 1/4) rispetto alla soluzione esatta e ai fogli dell'HW1; elastico EN 1998-1 Tipi 1 e 2 con η; forme multinorma; Newmark-Hall con spigoli per intersezione; correlazione di Baker e Jayaram | `spectra`, `services.spectrum`, `spectra_ec8`, `spectra_codes`, `signal_processing`, `conditional_mean_spectrum` | EN 1998-1 §3.2.2.2 (Tabelle 3.2 e 3.3); Nigam e Jennings (soluzione esatta lineare a tratti); Newmark e Hall (1982); Baker e Jayaram (2008); scheda W00021 (S_d = 3,79 cm) | [6 casi](#3-spettri-di-risposta-e-di-norma) |
| Selezione, scalatura e validazione: fattore ai minimi quadrati e per PGA con limitazione, filtraggio e selezione per errore spettrale, tre condizioni della EN 1998-1 §3.2.3.1.2 con fattore comune, legge del periodo di ritorno, verifica preliminare tipo ASCE 7, adattamento spettrale in frequenza rispetto alla scalatura uniforme, raggruppamento PCA + k-medie | `scaling`, `selection`, `validation`, `matching`, `spectral_matching`, `clustering` | EN 1998-1 §3.2.3.1.2(4); ASCE 7-16/7-22 cap. 16 (fonti secondarie); schede W00934 e W00034 | [7 casi](#4-selezione-scalatura-e-validazione) |
| Integrazione: servizi funzionali con errori tipizzati, API REST, script OpenSeesPy di IDA, ponte verso seismodyn (Sa(T1)), ponte di dati verso SAP2000, flusso completo con esportazione e grafici | `services`, `api`, `idagen`, `integration`, `sap_bridge`, `visualization` | — | [6 casi](#5-integrazione-ed-elaborati) |

I 30 script di `examples/` sono stati eseguiti in un ambiente pulito prima della pubblicazione; il loro output è in `examples/output/` ed è quello riprodotto qui. Usano le registrazioni incluse nel repository in `tests/data/` (El Centro 1940 NS, 2688 campioni a 0,02 s; L'Aquila 2009 dell'esercizio HW1, 2401 campioni a 0,005 s; i due fogli di spettri dell'HW1) e registrazioni sintetiche dichiarate come tali; nessuno scarica dati.

## Casi d'uso

Gli output sono riportati esattamente come li stampano gli script, in spagnolo.

### 1. Registrazioni: lettura, cataloghi e database

#### El Centro 1940 NS scritto e riletto in AT2, CSV e JSON: intestazione NPTS/DT e perdita per arrotondamento

<details><summary>Output reale di <code>python examples/records_el_centro_1940_ns_at2_csv_json_round_trip_header_npts_dt_and_lossless_check.py</code></summary>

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

#### CSV in g, mg, m/s², cm/s² e gal con separatori diversi; colonna singola con Δt; unità sconosciuta rifiutata

<details><summary>Output reale di <code>python examples/records_csv_units_g_mg_m_s2_cm_s2_gal_conversion_single_column_dt_and_unknown_unit_rejected.py</code></summary>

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

#### Intestazione ESM: cm/s² → g, troncamento a NDATA e metadati mancanti come None (la distanza epicentrale non è Rjb)

<details><summary>Output reale di <code>python examples/records_esm_ascii_header_parsing_cm_s2_to_g_ndata_truncation_and_unknown_metadata_left_as_none.py</code></summary>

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

#### Cataloghi di metadati PEER, RENADIC, L'Aquila e HW1: caricatori e sostituti sintetici

<details><summary>Output reale di <code>python examples/records_catalogs_peer_nga_renadic_laquila_hw1_metadata_only_loaders_and_synthetic_placeholders.py</code></summary>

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

#### Database locale con flat-file: interrogazione con `RecordFilter`, criteri non verificati, esportazione e relazione

<details><summary>Output reale di <code>python examples/records_local_database_flatfile_query_record_filter_unknown_criteria_export_batch_and_report.py</code></summary>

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

### 2. Elaborazione del segnale e intensità

#### El Centro: Arias con le due implementazioni del pacchetto e una propria, Husid, D5-95, CAV, PGV e scalatura con SF²

<details><summary>Output reale di <code>python examples/intensity_el_centro_arias_husid_d5_95_d5_75_cav_arms_pgv_two_implementations_and_sf2_scaling.py</code></summary>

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

#### Segnale armonico: Arias, CAV, D5-95, a_rms e PGV del pacchetto rispetto alla soluzione chiusa

<details><summary>Output reale di <code>python examples/intensity_harmonic_signal_closed_forms_arias_cav_d5_95_arms_pgv_against_package.py</code></summary>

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

#### Correzione della linea di base su El Centro con un errore artificiale di 0,002 g

<details><summary>Output reale di <code>python examples/processing_baseline_correction_el_centro_with_artificial_offset_velocity_displacement_drift_and_spectrum.py</code></summary>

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

#### Butterworth a fase nulla: guadagno 1/2 alla frequenza di taglio ed effetto sullo spettro di El Centro

<details><summary>Output reale di <code>python examples/processing_butterworth_zero_phase_filter_gain_at_cutoff_and_el_centro_bandpass_lowpass_highpass_spectra.py</code></summary>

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

#### Duplicati per correlazione incrociata: copie traslate, scalate, invertite, ricampionate e tagliate

Con lunghezze diverse la 1.2 dava un «coefficiente» di +1,40 (El Centro rispetto ai suoi primi 25 s); ora 1,00.

<details><summary>Output reale di <code>python examples/processing_cross_correlation_duplicate_detection_shifted_scaled_inverted_resampled_copies_of_el_centro.py</code></summary>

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

#### Impulso di campo vicino di Mavroeidis e Papageorgiou: PGV, PGA analitica e picco spettrale rispetto al periodo dell'impulso

<details><summary>Output reale di <code>python examples/processing_near_fault_velocity_pulse_mavroeidis_papageorgiou_peak_velocity_pga_and_spectral_peak_vs_pulse_period.py</code></summary>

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

### 3. Spettri di risposta e di norma

#### Spettro di El Centro rispetto alla soluzione esatta per eccitazione lineare a tratti e l'ancoraggio della scheda W00021

Fino alla 1.2 il β = 1/6 si integrava con il Δt della registrazione: Sa = `inf` per T ≤ 0,03 s e Sa(0) in m/s² dentro un array in g.

<details><summary>Output reale di <code>python examples/spectra_el_centro_response_spectrum_linear_acceleration_substeps_vs_exact_piecewise_linear_and_w00021_379cm.py</code></summary>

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

#### El Centro e L'Aquila rispetto ai fogli di calcolo dell'HW1: errore per banda di periodi

<details><summary>Output reale di <code>python examples/spectra_response_spectrum_vs_hw1_student_spreadsheets_el_centro_and_laquila_error_by_period_band.py</code></summary>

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

#### Spettro elastico della EN 1998-1, Tipi 1 e 2, terreni A–E: spigoli a mano e correzione η

<details><summary>Output reale di <code>python examples/spectra_ec8_elastic_type1_type2_ground_types_a_to_e_corner_ordinates_damping_eta_and_hand_checks.py</code></summary>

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

#### Stesso sito con EU, US e CO: forme semplificate verificate a mano e il ramo AU rispetto alla Tabella 6.4

<details><summary>Output reale di <code>python examples/spectra_multi_code_eu_us_co_same_site_hand_checks_of_simplified_shapes_and_au_shape_vs_table_6_4.py</code></summary>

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

#### Newmark-Hall a partire da PGA, PGV e PGD: spigoli per intersezione, smorzamento e percentile 84,1 %

<details><summary>Output reale di <code>python examples/spectra_newmark_hall_elastic_spectrum_from_pga_pgv_pgd_corner_periods_damping_and_84th_percentile.py</code></summary>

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

#### Correlazione di Baker e Jayaram verificata a mano e il «CMS» con mediana piatta rispetto allo spettro EC8

<details><summary>Output reale di <code>python examples/spectra_conditional_mean_spectrum_baker_jayaram_correlation_hand_check_and_flat_median_simplification.py</code></summary>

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

### 4. Selezione, scalatura e validazione

#### Fattore ai minimi quadrati verificato a mano, scalatura per PGA e limitazione a [0,25; 4]

<details><summary>Output reale di <code>python examples/scaling_uniform_least_squares_factor_hand_check_peak_scaling_and_clipping_el_centro_laquila_to_ec8.py</code></summary>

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

#### Tre condizioni della EN 1998-1 §3.2.3.1.2 su un gruppo di 7 registrazioni e fattore comune; caso in cui governa la PGA media

<details><summary>Output reale di <code>python examples/validation_ec8_3_2_3_1_2_three_conditions_set_of_seven_records_common_factor_for_90_percent_and_mean_pga.py</code></summary>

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

#### Legge del periodo di ritorno della scheda W00934 e fattori del gruppo per 100, 475, 1000 e 2500 anni

<details><summary>Output reale di <code>python examples/validation_hazard_scaling_return_period_law_w00934_ag_tr_100_475_1000_2500_and_set_scale_factors.py</code></summary>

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

#### Selezione di 7 tra 12 candidati: filtro, errore spettrale e verifica EC8 del gruppo

<details><summary>Output reale di <code>python examples/selection_record_selector_twelve_candidates_metadata_filter_spectral_mse_ranking_and_ec8_check.py</code></summary>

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

#### Verifica preliminare tipo ASCE 7 con 11 registrazioni: 100 % di una componente rispetto al 90 % del RotD100

<details><summary>Output reale di <code>python examples/validation_asce7_screening_eleven_records_single_component_100_percent_check_vs_90_percent_rotd100_rule.py</code></summary>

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

#### Adattamento spettrale in frequenza rispetto alla scalatura uniforme, misurato con la soluzione esatta

<details><summary>Output reale di <code>python examples/matching_frequency_domain_spectral_match_el_centro_to_ec8_vs_uniform_median_scaling_and_independent_spectrum_check.py</code></summary>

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

#### Raggruppamento PCA + k-medie delle registrazioni di catalogo: crostali rispetto a subduzione

<details><summary>Output reale di <code>python examples/selection_clustering_pca_kmeans_catalog_records_by_magnitude_distance_vs30_pga_crustal_vs_subduction.py</code></summary>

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

### 5. Integrazione ed elaborati

#### Servizi funzionali: lettura, spettro, fattore di scala e selezione con errori tipizzati

<details><summary>Output reale di <code>python examples/services_functional_api_parse_record_compute_spectrum_scale_factor_select_records_and_typed_errors.py</code></summary>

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

#### API REST con `TestClient`: percorsi, errori 400/422 e l'endpoint di adattamento spettrale non montato

<details><summary>Output reale di <code>python examples/rest_api_testclient_info_spectrum_scale_select_400_errors_and_unmounted_spectral_match_endpoint.py</code></summary>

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

#### Script OpenSeesPy di un IDA a 1 GDL: 3 registrazioni × 5 fattori, compilato e contato

<details><summary>Output reale di <code>python examples/ida_opensees_script_generator_sdof_three_records_five_scale_factors_text_only_compiled_counted_and_rayleigh_check.py</code></summary>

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

#### Ponte con seismodyn: ingressi dell'IDA e Sa(T1) di riserva rispetto allo spettro diretto

<details><summary>Output reale di <code>python examples/ida_seismodyn_bridge_inputs_dictionary_and_sa_t1_fallback_intensities_vs_direct_response_spectrum.py</code></summary>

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

#### Ponte di dati verso SAP2000: funzione spettrale EC8 e caso di spettro su un modello canonico, senza aprire SAP2000

<details><summary>Output reale di <code>python examples/sap2000_bridge_ec8_spectrum_function_and_response_spectrum_load_case_on_canonical_model_without_sap.py</code></summary>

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

#### Flusso completo: filtro, selezione, scalatura EC8, esportazione, relazione e grafici

<details><summary>Output reale di <code>python examples/end_to_end_filter_select_scale_ec8_validate_export_at2_csv_json_markdown_report_and_plots.py</code></summary>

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

## Verifica

- Spettro di risposta: `tests/test_correcciones_1_3_0.py` confronta `ResponseSpectrum` con la ricorrenza esatta per eccitazione lineare a tratti (Nigam e Jennings, scritta nel test stesso) da 0,01 a 1 s con El Centro (tolleranza 0,5 %; misurato ≤ 0,26 %), verifica Sa(0) = PGA e l'ancoraggio W00021 (S_d(0,444 s) = 3,79 cm all'1 %). `test_golden_el_centro.py` e `test_response_spectrum_numeric.py` ancorano `build_response_spectrum` alla stessa scheda e ai fogli dell'HW1.
- Intensità: PGA della scheda W00010, D5-95 nella banda della letteratura e Arias/CAV limitati da plausibilità fisica (`test_golden_el_centro.py`); Arias di un segnale armonico rispetto alla forma chiusa e scalatura con SF² (`test_golden_fichas_seismic_records.py`).
- Norme: ordinate della EN 1998-1 Tipo 1 terreno B a mano e protocollo di scalatura della W00934 (`test_golden_fichas_seismic_records.py`); fattori di Newmark-Hall, spigoli e continuità; condizione della PGA media della EN 1998-1 §3.2.3.1.2 con un gruppo che cambia solo a_g·S (`test_correcciones_1_3_0.py`).
- Dati che non si inventano: metadati sconosciuti come `None` in RENADIC, ESM, flat-file e cataloghi, Δt obbligatorio, unità sconosciuta rifiutata, Rjb = 0 come dato (`test_renadic_no_inventa_metadatos.py`, `test_b51_from_at2_y_selection_no_inventan_datos.py`, `test_correcciones_1_3_0.py`).
- Ogni correzione della 1.3.0 ha il suo test in `tests/test_correcciones_1_3_0.py`; eseguiti sul codice della 1.2, falliscono tutti tranne quello di un periodo che non cambia (T = 1 s).
- `tests/test_examples.py` esegue i 30 esempi come sottoprocessi su ubuntu e windows × Python 3.11–3.13.

## Limitazioni

- Due motori spettrali con convenzioni diverse: `ResponseSpectrum` (β = 1/6 con sottopassi fino a T/50, Sa = ω²·S_d in g), `services.build_response_spectrum` (β = 1/4 con il Δt della registrazione; Sa totale e PSa in m/s²; con Δt = 0,02 s si discosta fino al 18 % a T = 0,05 s). I moduli di adattamento usano `ResponseSpectrum` dalla 1.4.0.
- `spectral_matching.match_to_target` è un unico fattore uniforme (la mediana dei rapporti), non un adattamento; `matching.spectral_match` modifica lo spettro con un guadagno in frequenza e conserva la fase, senza ondine. L'endpoint `/api/records/spectral-match` non è montato in `create_app()`.
- `ASCE7Validator` è un filtro preliminare (componente singola, 100 % dell'obiettivo, [0,2T1; 2T1]); la norma (ASCE 7-16/7-22 cap. 16, confrontata solo con fonti secondarie) usa la media del RotD100 di 11 coppie al 90 % nel proprio intervallo di periodi.
- `design_spectrum`: il ramo EU/SG è l'elastico Tipo 1 con η = 1 diviso per q (non lo spettro di progetto del §3.2.2.5, che ha un altro ramo breve e il limite β·a_g); quello US usa le tabelle 11.4-1 e 11.4-2 della ASCE 7-16 (fonte secondaria) con `ss_g`, `s1_g` e `TL_s`; senza di essi deduce S_S = 1,5·a_g e S_1 = 0,6·a_g, e in nessun caso applica i minimi di C_s né l'aumento del §11.4.8; quello CO usa dalla 1.4.0 F_a(A_a) e F_v(A_v) delle tabelle A.2.4-3 e A.2.4-4 della NSR-10 e T_L = 2,4·F_v, con A_v = A_a se non si fornisce `av_g`, e applica la rampa T < T_0 anche al periodo fondamentale; quello AU (AS 1170.4) usa dalla 1.3.1 il C_h(T) della Tabella 6.4 per le classi Ae-Ee (`as1170_4_spectral_shape`); fino alla 1.3.0 era una forma propria con un plateau di 3,3·C_h, il 17 % sopra la tabella nella classe Ce. Le espressioni della tabella sono tratte dalla guida di RAM Structural System (fonte secondaria): non sono state confrontate con il testo della norma. L'appendice nazionale di Singapore non è confrontata.
- `cms_spectrum` suppone una mediana ln Sa piatta e una σ unica: lontano da T* il risultato non è uno spettro di scenario e ai periodi lunghi supera lo spettro EC8.
- `EC8Validator` verifica l'intero intervallo [0,2T1; 2T1], lo pubblica in `T_range` e lancia `ValueError` se l'obiettivo non lo copre; rifiuta i gruppi con registrazioni ripetute (non rileva copie tagliate, filtrate o ricampionate); se a_g·S non viene passato, lo ricava dall'obiettivo (Se(0) o estrapolazione lineare dei primi due punti). Il criterio individuale del 50 % è una raccomandazione senza riscontro nell'EC8. `EC8Validator` pubblica i rapporti arrotondati a 4 decimali.
- Correzione della linea di base: `park_otsuka` e `baseline_correction` riducono la deriva della velocità ma non la annullano né correggono lo spostamento; l'attribuzione «Park-Otsuka» non è stata confrontata.
- Metadati dei cataloghi trascritti senza confronto con i flat-file di PEER, RENADIC ed ESM; le registrazioni dell'HW1 e quella di L'Aquila senza percorso sono rumore bianco modulato con la PGA del catalogo. L'intestazione ESM è stata provata con due file AFAD (stesso formato DYNA 1.2), non con uno scaricamento da ESM; un'unità sconosciuta viene rifiutata.
- `integration.seismodyn_bridge` non riesce a chiamare la firma attuale di `seismodyn.services.analysis.run_ida` e restituisce sempre il Sa(T1) di ogni registrazione scalata; non è un IDA. `idagen` scrive solo testo: `timeSeries Path` richiede file di valori senza intestazione, e `gm_dt` è obbligatorio (uno comune o uno per registrazione). Il visualizzatore di `web/` calcola lo spettro di un segnale dimostrativo, non di una registrazione.
- `sap_bridge`: il `Model` canonico non conserva la funzione spettrale né la direzione; il caso modale è richiesto per tipo, non per nome. `_common/csi_types.CSIFrameForce.to_canonical_units` importa un modulo incorporato che non c'è (non raggiungibile dalla API pubblica).
- Due funzioni `cross_correlate` con firme diverse (`cross_correlation`, con ritardo e stesso Δt; `analysis`, coefficiente con ricampionamento). g = 9,81 in alcuni moduli e 9,80665 in altri (differenza dello 0,03 % in Arias). `SeismicRecord.synthetic` è rumore bianco modulato e porta metadati d'esempio (Mw 6,5, Rjb 20 km, vs30 360 m/s).
- Il visualizzatore `streamlit_viewer.py` non è coperto dagli esempi (solo il suo spettro e la lettura, tramite test).

## Norme e riferimenti

- EN 1998-1:2004 §3.2.2.2 (spettro elastico, Tabelle 3.2 e 3.3, confrontate con manuali di programmi che le riportano) e §3.2.3.1.2(4) (tre condizioni di un gruppo di accelerogrammi, confrontate con Lu, Chen e Liang 2015 e Craifaleanu e Borcia 2012); il limite β·a_g del §3.2.2.5 (β = 0,2 raccomandato) confrontato con fonti secondarie; l'espressione di η e il suo limite di 0,55, non confrontati.
- ASCE 7-16/7-22 cap. 16: 11 coppie e media del RotD100 ≥ 90 % dell'obiettivo, confrontato solo con fonti secondarie; §11.4 (forma dello spettro) e tabelle di sito secondo [S. K. Ghosh Associates](https://www.skghoshassociates.com/blog/a-few-things-you-need-to-know-about-the-new-site-coefficients-in-asce-7-16/), e C_s secondo l'[esempio di SkyCiv](https://skyciv.com/docs/tech-notes/loading/asce-7-16-seismic-load-calculation-example/).
- Newmark, N. M. e Hall, W. J. (1982), *Earthquake Spectra and Design*, EERI: fattori α = c + d·ln(ξ %) e costruzione dello spettro, confrontati con una riproduzione didattica in linea (il riferimento in Chopra, *Dynamics of Structures*, §6.9, non confrontato). Ricorrenza esatta per eccitazione lineare a tratti (Nigam e Jennings; Chopra §5.2, riferimento non confrontato), verificata numericamente: tende alla PGA per T → 0 e coincide con il Newmark β = 1/6 con sottopassi entro lo 0,05 % in 0,75–4 s.
- Arias, A. (1970), A measure of earthquake intensity; Trifunac, M. D. e Brady, A. G. (1975), A study on the duration of strong earthquake ground motion, *BSSA* 65(3).
- Baker, J. W. e Jayaram, N. (2008), Correlation of spectral acceleration values from NGA ground motion models, *Earthquake Spectra* 24(1); Baker, J. W. (2011), Conditional mean spectrum, *J. Struct. Eng.* 137(3).
- Mavroeidis, G. P. e Papageorgiou, A. S. (2003), A mathematical representation of near-fault ground motions, *BSSA* 93(3).
- Ancheta, T. et al. (2014), NGA-West2 database, *Earthquake Spectra* 30(3) (formato AT2).
- UPC, Master in Ingegneria Strutturale e delle Costruzioni: schede W00010 (El Centro), W00021 (S_d = 3,79 cm), W00034 (regole di selezione) e W00934 (scalatura del Workshop 2), e i fogli di spettri dell'esercizio HW1.

## Licenza

MIT. Vedi [LICENSE](LICENSE).

---

Parte di **Loadpath**, la raccolta di librerie strutturali open source di [Jesús Murgas](https://github.com/jmurgass99).
