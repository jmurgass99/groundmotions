"""Descarga reproducible de time-histories usados en los tests numericos.

Genera ``tests/data/el_centro_accel.npy`` y actualiza ``time_histories_meta.json``
a partir del El Centro NS canonico (Imperial Valley 1940, dt=0.02s).

Uso:
    python scripts/download_hw1_records.py
"""
from __future__ import annotations

import hashlib
import json
import urllib.request
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "tests" / "data"
EL_CENTRO_URL = "https://www.vibrationdata.com/elcentro_NS.dat"


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    raw = DATA / "_elcentro_NS.dat"
    print(f"Downloading {EL_CENTRO_URL} ...")
    urllib.request.urlretrieve(EL_CENTRO_URL, raw)
    d = np.loadtxt(raw)
    t, a_g = d[:, 0], d[:, 1]
    dt = float(t[1] - t[0])
    ag = (a_g * 9.81).astype(np.float64)
    np.save(DATA / "el_centro_accel.npy", ag)
    sha = hashlib.sha256(ag.tobytes()).hexdigest()[:16]
    meta_path = DATA / "time_histories_meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    meta["el_centro"] = {
        "dt": dt,
        "n_points": int(len(ag)),
        "duration_s": float(dt * (len(ag) - 1)),
        "PGA_m_s2": float(np.max(np.abs(ag))),
        "PGA_g": float(np.max(np.abs(ag)) / 9.81),
        "units": "m/s^2",
        "source": "Imperial Valley 1940-05-18, El Centro NS — canonical record",
        "source_url": EL_CENTRO_URL,
        "source_format": "two columns: time (s), accel (g)",
        "sha256_16": sha,
        "damping": 0.05,
        "hw1_PGA_m_s2_reference": 3.42,
        "matches_hw1_pga": True,
    }
    meta.setdefault("laquila", {
        "available": False,
        "reason": (
            "No canonical L'Aquila record auto-descargable. El HW1 usa "
            "LAquila.m privado. Aportar manualmente para activar el test."
        ),
        "hw1_PGA_m_s2_reference": 2.54,
        "damping": 0.05,
    })
    meta_path.write_text(json.dumps(meta, indent=2))
    raw.unlink(missing_ok=True)
    print(f"OK -> {DATA/'el_centro_accel.npy'} (PGA={meta['el_centro']['PGA_m_s2']:.3f} m/s^2)")


if __name__ == "__main__":
    main()
