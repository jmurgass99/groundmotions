# groundmotions

Registros sísmicos para análisis estructural: lectura de formatos PEER AT2, CSV y ESM, corrección de línea base y filtrado, medidas de intensidad (PGA, PGV, Arias, CAV, duración significativa), espectros de respuesta, espectros de diseño por norma (EC8, ASCE 7-22, NSR-10 y otros), selección y escalado de registros con validación EC8 y ASCE 7, espectro medio condicionado, ajuste espectral, pulsos de campo cercano, agrupamiento y correlación cruzada, generación de conjuntos para IDA y exportación.

[![CI](https://github.com/jmurgass99/groundmotions/actions/workflows/ci.yml/badge.svg)](https://github.com/jmurgass99/groundmotions/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Paquete independiente. Dependencias: `numpy`, `scipy`, `pydantic`.

## Instalación

```bash
pip install git+https://github.com/jmurgass99/groundmotions.git
```

Extras: `ui` (visor Streamlit, matplotlib, pandas), `xlsx` (exportación a Excel), `api` (REST), `test`.

## Inicio rápido

### Espectro de diseño por norma

```python
import numpy as np
from groundmotions.spectra_codes import design_spectrum, list_supported_codes

print(list_supported_codes())
spec = design_spectrum("EU", ag_g=0.25, periods=np.linspace(0.05, 4.0, 80), soil_class="C", importance=1.0, R_or_q=1.0)
print(spec["code"], max(spec["Sa_m_per_s2"]))      # EC8 tipo 1, suelo C: Sa máximo en m/s²
```

### Filtrado, selección, escalado y validación EC8

El flujo completo está en `examples/end_to_end_synthetic.py`, que construye registros sintéticos y ejecuta:

```text
RecordFilter(Mw_min, Mw_max, Rjb_min, Rjb_max, vs30_min, vs30_max).matches(record.metadata)
RecordSelector(T_target, Se_target, T_low=0.2*T1, T_high=2.0*T1, n_select=7).select(candidates, auto_scale=True)
EC8Validator(T1, target_T, target_Se).validate(records, SFs)
export.export_batch(records, SFs, carpeta, formats=("csv", "at2", "json"))
```

Los registros reales se leen con `groundmotions.parsers.parse_at2` (PEER NGA), `parse_csv` o `parse_esm`. El visor `streamlit_viewer.py` permite explorar registros y espectros (extra `ui`).

## Módulos

| Módulo | Contenido |
|---|---|
| `record`, `parsers`, `database`, `download_hw1_records` | Registros, lectura de formatos y catálogos |
| `baseline_correction`, `filter`, `signal_processing`, `cross_correlation` | Procesamiento |
| `intensity_measures` | Medidas de intensidad |
| `spectra`, `spectra_codes`, `spectra_ec8` | Espectros de respuesta y de diseño |
| `selection`, `scaling`, `validation`, `conditional_mean_spectrum`, `spectral_matching`, `near_fault_pulses`, `clustering` | Selección, escalado y ajuste |
| `idagen`, `idagen_schemas` | Conjuntos de registros para IDA |
| `export`, `visualization`, `services/`, `api/` | Exportación, gráficos, servicios y REST |
| `sap_bridge`, `integration/` | Envío de espectros a SAP2000 y puente a seismodyn (opcionales) |

## Validación

Tests golden del espectro de El Centro y L'Aquila frente a cálculo de referencia, fichas de EC8 (requisitos obligatorios frente a recomendados), espectros por norma y contratos de "no inventar metadatos" al leer AT2 o catálogos RENADIC.

## Licencia

MIT. Consulta [LICENSE](LICENSE).

---

Parte del toolkit estructural de código abierto **Loadpath**, de [Jesús Murgas](https://github.com/jmurgass99).
