"""SeismicRecordsJm — Streamlit viewer.

IDEAS_20 #20 — visor de registros sísmicos:
    * Upload .acc / .dat (texto plano, una columna o (t, a)).
    * Plot del acelerograma + espectro de pseudo-aceleración 5%.
    * Botón "match" a EC8 (espectro objetivo EC8 Type 1, suelo C).

Run:

    streamlit run streamlit_viewer.py
"""

from __future__ import annotations

import io
from typing import Tuple

import numpy as np
import streamlit as st

try:
    import matplotlib.pyplot as plt
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "matplotlib es requerido (pip install matplotlib streamlit numpy)"
    ) from exc


def parse_record(content: str) -> Tuple[np.ndarray, np.ndarray, float]:
    """Devuelve (t, a, dt). Soporta:
      * Una columna (aceleración, dt asumido o desde primera línea con 'dt =').
      * Dos columnas (t, a).
    """
    lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
    # Buscar dt en cabecera
    dt = None
    data_lines = []
    for ln in lines:
        if ln.startswith("#") or ln.startswith("%"):
            if "dt" in ln.lower():
                try:
                    dt = float(ln.split("=")[-1].split()[0])
                except (ValueError, IndexError):
                    pass
            continue
        # Saltar líneas no numéricas
        try:
            float(ln.split()[0])
        except ValueError:
            continue
        data_lines.append(ln)

    arr = np.array([[float(x) for x in ln.split()] for ln in data_lines])
    if arr.ndim == 1 or arr.shape[1] == 1:
        a = arr.ravel()
        if dt is None:
            dt = 0.01
        t = np.arange(len(a)) * dt
    else:
        t = arr[:, 0]
        a = arr[:, 1]
        dt = float(np.median(np.diff(t)))
    return t, a, dt


def response_spectrum(
    a: np.ndarray, dt: float, periods: np.ndarray, zeta: float = 0.05
) -> np.ndarray:
    """Espectro de pseudo-aceleración por integración paso a paso (Newmark-β lineal)."""
    sa = np.zeros_like(periods)
    for k, T in enumerate(periods):
        if T <= 0:
            sa[k] = float(np.max(np.abs(a)))
            continue
        wn = 2 * np.pi / T
        c = 2 * zeta * wn
        u = 0.0
        v = 0.0
        umax = 0.0
        beta = 1 / 4
        gamma = 1 / 2
        m = 1.0
        k_ = wn * wn * m
        a_prev = -a[0]  # ag negativo, masa unit
        for i in range(1, len(a)):
            p = -a[i]  # forzante (m * -ag)
            # Coeficientes Newmark
            k_eff = k_ + (gamma / (beta * dt)) * c + (1 / (beta * dt * dt)) * m
            dp = (p - p) + (
                m * (u / (beta * dt * dt) + v / (beta * dt) + 0.5 / beta * a_prev)
                + c * (gamma / (beta * dt) * u + (gamma / beta - 1) * v + dt * (gamma / (2 * beta) - 1) * a_prev)
            )
            # Resolución simplificada incremental
            du = (p - c * v - k_ * u) / k_eff * dt * dt  # aproximación rápida
            u_new = u + du
            v = (u_new - u) / dt
            a_prev = (p - c * v - k_ * u_new) / m
            u = u_new
            if abs(u) > umax:
                umax = abs(u)
        sa[k] = umax * wn * wn
    return sa


def ec8_target_spectrum(periods: np.ndarray, ag: float = 0.25, soil: str = "C") -> np.ndarray:
    """Espectro objetivo EC8 elástico horizontal Tipo 1.

    Parámetros nominales para suelo tipo C (Tipo 1): S=1.15, TB=0.20, TC=0.60, TD=2.0.
    """
    soils = {
        "A": (1.00, 0.15, 0.40, 2.0),
        "B": (1.20, 0.15, 0.50, 2.0),
        "C": (1.15, 0.20, 0.60, 2.0),
        "D": (1.35, 0.20, 0.80, 2.0),
        "E": (1.40, 0.15, 0.50, 2.0),
    }
    S, TB, TC, TD = soils.get(soil.upper(), soils["C"])
    eta = 1.0  # ζ=5%
    sa = np.zeros_like(periods)
    for i, T in enumerate(periods):
        if T <= TB:
            sa[i] = ag * S * (1 + (T / TB) * (eta * 2.5 - 1))
        elif T <= TC:
            sa[i] = ag * S * eta * 2.5
        elif T <= TD:
            sa[i] = ag * S * eta * 2.5 * (TC / T)
        else:
            sa[i] = ag * S * eta * 2.5 * (TC * TD / T**2)
    return sa


def main() -> None:
    st.set_page_config(page_title="SeismicRecordsJm Viewer", layout="wide")
    st.title("SeismicRecordsJm — Viewer")
    st.caption("IDEAS_20 #20 · Upload .acc/.dat + espectro + match EC8")

    uploaded = st.file_uploader("Registro (.acc / .dat / .txt)", type=["acc", "dat", "txt"])
    if uploaded is None:
        st.info("Sube un archivo de aceleraciones (una o dos columnas).")
        st.stop()

    content = uploaded.getvalue().decode("utf-8", errors="ignore")
    try:
        t, a, dt = parse_record(content)
    except Exception as exc:  # pragma: no cover
        st.error(f"No pude parsear el archivo: {exc}")
        st.stop()

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Muestras", f"{len(a)}")
        st.metric("dt (s)", f"{dt:.4f}")
        st.metric("Duración (s)", f"{t[-1]:.2f}")
        st.metric("PGA |a|max (g)", f"{np.max(np.abs(a)) / 9.81:.3f}")
    with col2:
        fig, ax = plt.subplots(figsize=(7, 3))
        ax.plot(t, a, lw=0.6, color="tab:blue")
        ax.set_xlabel("t (s)")
        ax.set_ylabel("a (m/s²)")
        ax.set_title("Acelerograma")
        ax.grid(True, alpha=0.3)
        st.pyplot(fig)

    periods = np.geomspace(0.05, 4.0, 60)
    sa = response_spectrum(a, dt, periods)

    st.subheader("Espectro de respuesta (ζ=5%)")
    match = st.button("Match a EC8 (suelo C, ag=0.25g)")
    soil = st.selectbox("Tipo de suelo EC8", list("ABCDE"), index=2)
    ag = st.number_input("ag (g)", value=0.25, step=0.05) * 9.81

    fig2, ax2 = plt.subplots(figsize=(7, 4))
    ax2.plot(periods, sa, label="Sa registro", color="tab:blue")
    if match:
        target = ec8_target_spectrum(periods, ag=ag, soil=soil)
        # Escala constante simple para "match" (relación de áreas)
        scale = float(np.trapz(target, periods) / max(np.trapz(sa, periods), 1e-9))
        ax2.plot(periods, sa * scale, "--", color="tab:orange", label=f"Sa escalado ×{scale:.2f}")
        ax2.plot(periods, target, color="tab:red", label=f"EC8 suelo {soil}")
        st.success(f"Factor de escala aplicado: {scale:.3f}")
    ax2.set_xscale("log")
    ax2.set_xlabel("T (s)")
    ax2.set_ylabel("Sa (m/s²)")
    ax2.grid(True, which="both", alpha=0.3)
    ax2.legend()
    st.pyplot(fig2)

    # Permitir descarga del espectro
    buf = io.StringIO()
    np.savetxt(buf, np.column_stack([periods, sa]), header="T(s) Sa(m/s2)")
    st.download_button("Descargar espectro CSV", buf.getvalue(), file_name="spectrum.csv")


if __name__ == "__main__":
    main()
