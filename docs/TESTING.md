# Testing — GroundMotions

## Suites

- `tests/test_seismic_records.py` — suite original (registro, espectros, escalado, selección, validadores).
- `tests/test_golden_el_centro.py`, `tests/test_response_spectrum_numeric.py` — anclas externas: El Centro 1940 NS
  (fichas W00010 y W00021) y las hojas de espectros del ejercicio HW1.
- `tests/test_golden_fichas_seismic_records.py` — fichas W00934, W00034 y W00027.
- `tests/test_correcciones_1_3_0.py` — una prueba por corrección de la 1.3.0, con su oráculo (solución exacta
  para excitación lineal a trozos, cálculos a mano).
- `tests/test_correcciones_1_4_0.py` — correcciones de la 1.4.0: tablas de NSR-10, rango de los validadores,
  registros repetidos, ficheros truncados e IDA. La prueba con OpenSees se salta si `openseespy` no está instalado;
  el CI la ejecuta en ubuntu con Python 3.12.
- `tests/test_pendientes_1_4_0.py` — tablas y ejemplo publicado de ASCE 7-16, cabeceras reales de PEER y DYNA, copias
  alteradas y ajuste espectral frente a la solución exacta.
- `web/src/__tests__/groundmotionsWeb.test.ts` — Sa e Ia del visor frente a referencias independientes (`npm test`).
- `tests/test_renadic_no_inventa_metadatos.py`, `tests/test_b51_from_at2_y_selection_no_inventan_datos.py`,
  `tests/test_ec8_obligatorio_vs_recomendado.py` — contratos de «no inventar datos» y de criterios obligatorios.
- `tests/test_services.py`, `tests/test_api.py`, `tests/test_seismodyn_bridge.py`, `tests/test_exceptions.py`,
  `tests/test_property_invariants.py` (hypothesis) y el resto, por módulo.
- `tests/test_examples.py` — ejecuta cada script de `examples/` como subproceso (código de salida 0 y salida no vacía).

## Marcadores

Definidos en `pyproject.toml`: `slow`, `integration`, `api`, `property`, `network`.

```bash
python -m pytest -q                       # suite completa (incluye los ejemplos)
python -m pytest -q -m "not integration"  # sin API ni puentes
python -m pytest -q --deselect tests/test_examples.py
```

El CI (`.github/workflows/ci.yml`) instala `.[test,api,ui]` y corre `pytest -q --timeout=120` en ubuntu y
windows con Python 3.11, 3.12 y 3.13. No hay umbral de cobertura configurado.
