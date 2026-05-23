# Testing — SeismicRecordsJm

## Suites

- `tests/test_seismic_records.py` — suite original (record, spectra, scaling, selection, validators).
- `tests/test_services.py` — capa funcional `services/`.
- `tests/test_api.py` — endpoint REST FastAPI (`/api/records/*`).
- `tests/test_dynamicsjm_bridge.py` — puente con DynamicsJm (fallback Sa(T1) si no esta instalado).
- `tests/test_exceptions.py` — jerarquia de excepciones y backward-compat.
- `tests/test_property_invariants.py` — invariantes property-based (hypothesis).

## Markers

Definidos en `pyproject.toml`:

| Marker         | Uso                                                      |
| -------------- | -------------------------------------------------------- |
| `unit`         | Tests unitarios rapidos (services, exceptions).          |
| `integration`  | API y bridges entre paquetes.                            |
| `slow`         | Tests con tiempo notable.                                |
| `property`     | Hypothesis (invariantes).                                |
| `dynamicsjm`   | Requieren (o ejercitan el fallback de) DynamicsJm.       |

Ejemplos:

```powershell
# Solo unit
python -m pytest tests/ -m unit

# Excluir slow / property
python -m pytest tests/ -m "not slow and not property"
```

## Cobertura

Gate global del 75 % (`fail_under = 75` en `[tool.coverage.report]`).
Modulos opcionales/IO-pesados estan en `omit` (visualization, export,
database, parsers/esm, parsers/csv_parser, api/*, integration/*).

```powershell
.\scripts\run_coverage.ps1
```

Reporte HTML en `htmlcov/index.html`.

## Hypothesis

Configurado con `max_examples=15` y `deadline=None` por defecto para
mantener la suite < 60 s. Para una ejecucion mas exhaustiva:

```powershell
$env:HYPOTHESIS_PROFILE = "ci"; python -m pytest tests/test_property_invariants.py
```
