"""API REST con FastAPI sin servidor (`TestClient`): /info, /spectrum, /scale y /select, errores 400/422 y el endpoint de ajuste espectral que no está montado.

`groundmotions.api.app.create_app()` monta cuatro rutas bajo `/api/records`. Se envían:
  * `/spectrum` con los primeros 20 s de El Centro 1940 NS como serie (`kind = "series"`, en g) y se
    compara con `ResponseSpectrum` llamado directamente;
  * `/scale` contra el espectro EC8 Tipo 1 B, a_g = 0,30 g;
  * `/select` con candidatos SINTÉTICOS (ruido blanco con los metadatos enviados); un candidato sin Mw queda
    con Mw desconocido (hasta la 1.2 se le asignaba 6,5);
  * peticiones mal formadas (serie vacía, método desconocido, rango invertido).
`/api/records/spectral-match` existe en `api/endpoints_match.py` pero `create_app()` no lo registra: hay que
llamar a `register_spectral_match_endpoint(app)` (hasta la 1.2, registrado respondía siempre 422) y hace un
escalado uniforme, no un ajuste de forma.
Necesita el extra `api` (fastapi + httpx); sin él el ejemplo lo dice y termina.

Ejecutar:  python examples/rest_api_testclient_info_spectrum_scale_select_400_errors_and_unmounted_spectral_match_endpoint.py
"""
import warnings
from pathlib import Path

import numpy as np

from groundmotions import ResponseSpectrum, SeismicRecord
from groundmotions.spectra_ec8 import EC8SpectrumInput, spectrum_array

DATA = Path(__file__).resolve().parents[1] / "tests" / "data"
G = 9.80665


def main() -> None:
    # Aviso de Starlette sobre el cliente httpx del TestClient: ajeno al paquete.
    warnings.filterwarnings("ignore", message=".*httpx.*")
    try:
        from fastapi.testclient import TestClient

        from groundmotions.api.app import create_app
        from groundmotions.api.endpoints_match import register_spectral_match_endpoint
    except ImportError as exc:
        print(f"Extra 'api' no instalado ({exc}); pip install groundmotions[api]")
        return
    app = create_app()
    c = TestClient(app)
    info = c.get("/api/records/info").json()
    print(f"GET /api/records/info → {info['package']} {info['version']} (OpenAPI: {app.version}); rutas {info['endpoints']}")

    a = (np.load(DATA / "el_centro_accel.npy") / 9.81)[:1001]
    r = c.post("/api/records/spectrum", json={"record": {"kind": "series", "dt": 0.02, "accel_g": a.tolist()},
                                              "T_min": 0.1, "T_max": 2.0, "n_T": 20, "xi": 0.05})
    j = r.json()
    ref = ResponseSpectrum(SeismicRecord(np.arange(a.size) * 0.02, a), np.asarray(j["T"])).Sa
    print(f"POST /spectrum (El Centro 0–20 s) → {r.status_code}: PGA {j['PGA_g']:.4f} g, Sa máx {j['Sa_max_g']:.3f} g "
          f"en T = {j['T_at_Sa_max']:.2f} s; máx |API − ResponseSpectrum| = {np.max(np.abs(np.asarray(j['Sa_g']) - ref)):.1e} g")

    Tt = np.linspace(0.0, 4.0, 81)
    Se = (spectrum_array(Tt, EC8SpectrumInput(ag_g=0.30, soil_class="B")) / G).tolist()
    for metodo in ("uniform", "peak"):
        r = c.post("/api/records/scale", json={"record": {"kind": "series", "dt": 0.02, "accel_g": a.tolist()},
                                               "target_T": Tt.tolist(), "target_Sa": Se, "T_low": 0.152, "T_high": 1.518,
                                               "method": metodo})
        j = r.json()
        print(f"POST /scale ({metodo}) → {r.status_code}: SF = {j['SF']}, recortado {j['SF_clipped']}, en límites {j['within_limits']}")

    cands = [{"Mw": 6.2, "Rjb": 12.0, "vs30": 380.0, "seed": 1, "PGA_g": 0.25},
             {"Mw": 7.8, "Rjb": 30.0, "vs30": 300.0, "seed": 2, "PGA_g": 0.30},
             {"Rjb": 20.0, "seed": 3, "PGA_g": 0.20}]
    r = c.post("/api/records/select", json={"candidates": cands, "target_T": Tt.tolist(), "target_Sa": Se,
                                            "n_select": 3, "Mw_min": 6.0, "Mw_max": 7.5})
    j = r.json()
    print(f"POST /select (Mw 6–7,5) → {r.status_code}: {j['n_candidates']} candidatos, {j['n_after_filter']} tras filtro: "
          + ", ".join(f"SF {d['SF']:.2f} Mw {d['Mw']} Rjb {d['Rjb_km']}" for d in j["selected"]))

    malas = [
        ("serie sin aceleraciones", "/api/records/spectrum", {"record": {"kind": "series", "dt": 0.02}}),
        ("método desconocido", "/api/records/scale", {"record": {"kind": "synthetic"}, "target_T": [0.1, 1.0],
                                                      "target_Sa": [0.5, 0.5], "method": "magic"}),
        ("rango invertido", "/api/records/scale", {"record": {"kind": "synthetic"}, "target_T": [0.1, 1.0],
                                                   "target_Sa": [0.5, 0.5], "T_low": 2.0, "T_high": 1.0}),
        ("n_T fuera de rango", "/api/records/spectrum", {"record": {"kind": "synthetic"}, "n_T": 1}),
    ]
    for nombre, ruta, cuerpo in malas:
        r = c.post(ruta, json=cuerpo)
        det = r.json().get("detail")
        det = det if isinstance(det, str) else f"{len(det)} error(es) de validación"
        print(f"  {nombre}: {r.status_code} — {det}")

    m = {"accelerogram": a.tolist(), "dt_s": 0.02, "periods": [0.2, 0.5, 1.0], "target_Sa": [0.9, 0.9, 0.45]}
    print(f"\nPOST /api/records/spectral-match sin registrar → {c.post('/api/records/spectral-match', json=m).status_code}")
    register_spectral_match_endpoint(app)
    j = TestClient(app).post("/api/records/spectral-match", json=m).json()
    print(f"Tras register_spectral_match_endpoint(app) → factor uniforme {j['scale_factor']:.4f}, error máx. "
          f"{j['max_error'] * 100:.1f} %, converged = {j['converged']} (un solo factor: la forma no cambia)")


if __name__ == "__main__":
    main()
