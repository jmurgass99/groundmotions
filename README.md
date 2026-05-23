# SeismicRecordsJm — Selección y Escalado de Registros Sísmicos

[![CI](https://github.com/jmurgass99/seismicrecordsjm/actions/workflows/ci.yml/badge.svg)](https://github.com/jmurgass99/seismicrecordsjm/actions/workflows/ci.yml)
[![Coverage](https://img.shields.io/badge/coverage-83.7%25-brightgreen?style=flat)](https://github.com/jmurgass99/seismicrecordsjm)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-Proprietary-red)]()

## Streamlit Viewer (IDEAS_20 #20)

Visor rápido para registros `.acc` / `.dat`:

```bash
pip install streamlit matplotlib numpy
streamlit run streamlit_viewer.py
```

Funcionalidades:
- Upload de archivo (una o dos columnas).
- Plot del acelerograma + espectro de pseudo-aceleración 5%.
- Botón "match" a espectro objetivo EC8 (suelo A–E, ag configurable).
- Descarga del espectro en CSV.

Verificación visual **pendiente** — el viewer no se levantó en esta sesión.

---

## Objetivo
Librería Python para la selección, escalado y validación de registros sísmicos (acelerogramas) para análisis dinámico no lineal time-history (THNLA). Implementa los criterios de **EC8 §3.2.3.1**, **ASCE 7-22 §16.2** y **NSR-10 §A.5** para garantizar compatibilidad normativa.

Este proyecto automatiza el proceso más tedioso y propenso a errores del análisis avanzado: elegir y escalar los acelerogramas correctos. Conecta directamente con `DynamicsJm` para ejecutar THNLA e IDA.

---

## ¿Qué va a hacer?

### 1. Acceso a Bases de Datos de Registros
- **PEER NGA-West2** — Base de datos principal mundial (California, global)
- **ESM (Engineering Strong-Motion database)** — Base europea (muy relevante para EC8)
- **CESMD** — Centro de datos sísmicos de California
- Cache local: descargar una vez, reutilizar sin conexión
- Formato de lectura: AT2 (PEER), CSV, ASCII columnar

### 2. Filtrado Sismológico
- Por magnitud (Mw): rango de magnitudes compatible con el escenario
- Por distancia epicentral (Rjb, Rrup): near-field / far-field
- Por mecanismo de falla: strike-slip, reverse, normal, oblique
- Por velocidad de sitio (vs,30): compatible con el tipo de suelo
- Por duración significativa (D5-95): para garantizar contenido energético suficiente

### 3. Escalado Espectral
- **Factor de escala uniforme (SF):** `SF = ag_target / PGA_record`
- **Spectral matching en banda [0.2T₁, 2T₁]:** ajuste para que la media de los espectros escalados sea ≥ 0.9·Se(T) en todo el rango
- **Optimización del SF** para minimizar el error cuadrático medio contra el espectro objetivo
- Límites recomendados: 0.5 ≤ SF ≤ 4.0 (para evitar distorsión del contenido frecuencial)

### 4. Validación Normativa

**EC8 §3.2.3.1:**
```
- Mínimo 3 registros → usar máximos de respuesta
- Mínimo 7 registros → usar medias de respuesta
- Media de espectros ≥ 0.9·Se(T) en [0.2T₁, 2T₁]
- Ningún espectro individual < 0.5·Se(T) en ese rango (recomendación)
```

**ASCE 7-22 §16.2:**
```
- Mínimo 11 registros (pares de componentes horizontales)
- Media ≥ espectro MCER en [0.2T₁, 2T₁]
- Cada componente debe incluir su par ortogonal
```

**NSR-10 §A.5:**
```
- Mínimo 3 registros → envolvente de máximos
- Mínimo 7 registros → media
- Escalado al espectro de diseño
```

### 5. Exportación
- CSV con columnas [time, acceleration] listo para Newmark
- Formato AT2 para importar en SAP2000/ETABS
- JSON con metadata del registro (Mw, R, vs30, estación, evento)
- Reporte de selección: tabla resumen + gráfico de espectros vs target

---

## Estructura de Módulos Planificada

```
seismicrecordsjm/
├── __init__.py
├── database.py             # Interfaz con PEER NGA-West2, ESM, CESMD
├── parsers/
│   ├── at2.py              # Parser de formato AT2 (PEER)
│   ├── csv_parser.py       # Parser genérico CSV/ASCII
│   └── esm.py              # Parser de formato ESM europeo
├── record.py               # Clase SeismicRecord (time, accel, metadata)
├── filter.py               # Filtros sismológicos (Mw, R, vs30, mecanismo)
├── spectra.py              # Cálculo de espectro de respuesta de cada registro
├── scaling.py              # Factor de escala uniforme + spectral matching
├── selection.py            # Selección automática de N registros óptimos
├── validation.py           # Verificación contra criterios EC8/ASCE/NSR
├── export.py               # CSV, AT2, JSON para SAP/ETABS/DynamicsJm
├── visualization.py        # Gráficos: espectros individuales vs target, time-histories
└── tests/
    ├── test_parsers.py
    ├── test_scaling.py
    ├── test_ec8_validation.py
    └── test_asce_validation.py
```

---

## Fuentes de Información

### Normativa
| Código | Sección | Contenido |
|--------|---------|-----------|
| **EC8 EN 1998-1** | §3.2.3.1 | Requisitos de selección y escalado para análisis time-history |
| **ASCE 7-22** | §16.2 | Ground motion selection and modification |
| **NSR-10** | §A.5 | Análisis dinámico no lineal |
| **FEMA P-695** | Cap. 6 | Methodology for earthquake record selection (para IDA) |

### Bases de Datos Públicas
| Base de datos | URL | Formato |
|---------------|-----|---------|
| **PEER NGA-West2** | `https://ngawest2.berkeley.edu/` | AT2 + flatfile CSV |
| **ESM** | `https://esm-db.eu/` | ASCII + metadata CSV |
| **CESMD** | `https://strongmotioncenter.org/` | V1/V2 formato COSMOS |

### Documentación del Máster UPC (ya analizada)
- `05_EVALUACION_NO_LINEAL.md` — Criterios de selección EC8 documentados paso a paso
- `2. Newmark method-20260210/` — Scripts MATLAB que calculan espectros de respuesta (El Centro, L'Aquila)
- `WS2_2025-2026.pdf` — Workshop de THNLA con registros reales
- `records WS2.zip` — Registros sísmicos del workshop (pueden ser los primeros registros del cache local)

### Integración con el Ecosistema

| Proyecto | Conexión |
|----------|----------|
| **DynamicsJm** | `seismology/spectra.py` ya calcula espectros EC8. `SeismicRecordsJm` alimenta el solver Newmark con registros reales seleccionados y escalados. |
| **DynamicsJm** | `pbee/fragility.py` + `pbee/loss.py` necesitan múltiples registros para IDA → EAL. `SeismicRecordsJm` selecciona los 7-11 registros automáticamente. |
| **DynamicsJmPro (Web)** | Futuro: selector web de registros sísmicos con mapa interactivo de estaciones. |
| **FastSAP** | Exportación en formato AT2 para importar directamente como Time-History Function en SAP2000/ETABS. |

---

## Criterio de Éxito
- [ ] Parsear correctamente un archivo AT2 del PEER NGA-West2
- [ ] Filtrar registros por Mw ∈ [6.0, 7.5], Rjb ∈ [10, 50 km], vs30 ∈ [180, 360]
- [ ] Escalar 7 registros para que su media espectral ≥ 0.9·Se(T) en [0.2T₁, 2T₁]
- [ ] Validar automáticamente el set contra criterios EC8
- [ ] Exportar los registros escalados en CSV y AT2
- [ ] Gráfico de espectros individuales + media vs espectro objetivo EC8
- [ ] Suite de tests con ≥20 casos

## Ecosystem

This project is part of the **jmurgass99 structural engineering ecosystem**:

- [fastsap](https://github.com/jmurgass99/fastsap) - orquestador SAP2000/ETABS
- [dynamicsjmpro](https://github.com/jmurgass99/dynamicsjmpro) - SaaS frontend + backend
- [dynamicsjm](https://github.com/jmurgass99/dynamicsjm) - motor dinamico
- [foundationdesignjm](https://github.com/jmurgass99/foundationdesignjm) - cimentaciones
- [windloadjm](https://github.com/jmurgass99/windloadjm) - cargas de viento
- [seismicrecordsjm](https://github.com/jmurgass99/seismicrecordsjm) - records sismicos
- [slopestabilityjm](https://github.com/jmurgass99/slopestabilityjm) - estabilidad de taludes
- [steelconnectionjm](https://github.com/jmurgass99/steelconnectionjm) - conexiones de acero
- [steeloptimizerjm](https://github.com/jmurgass99/steeloptimizerjm) - optimizacion GA
- [coldformedjm](https://github.com/jmurgass99/coldformedjm) - acero conformado en frio
- [fatiguejm](https://github.com/jmurgass99/fatiguejm) - analisis de fatiga
- [firesteeljm](https://github.com/jmurgass99/firesteeljm) - analisis termico al fuego
- [dxfstructuraljm](https://github.com/jmurgass99/dxfstructuraljm) - generacion DXF
