"""
Spectral matching — metodo iterativo inspirado en Hancock et al. (2006).

Ajusta iterativamente un acelerograma para que su espectro de respuesta
coincida con un espectro objetivo.  Usa escalado en el dominio de la
frecuencia con suavizado (frequency-domain scaling) como alternativa
simplificada al ajuste por wavelets, combinado con el framework iterativo
de Hancock.

Algoritmo
---------
Para cada iteracion:
  1. Calcular Sa(T) del registro actual via Newmark-beta.
  2. Calcular ratio target_Sa / Sa_actual para cada periodo T.
  3. Interpolar los ratios al dominio de frecuencia (f = 1/T).
  4. Aplicar el ratio como ganancia suavizada al espectro FFT.
  5. Reconstruir el acelerograma via IFFT.
  6. Repetir hasta |Sa - Sa_target| < tolerancia o max_iter.

References
----------
Hancock, J., Watson-Lamprey, J., Abrahamson, N.A., Bommer, J.J.,
Markatis, A., McCoy, E., Mendis, R. (2006). An improved method of
matching response spectra of recorded earthquake ground motion using
wavelets. Journal of Earthquake Engineering, 10(sup001), 67-89.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class SpectralMatchOutput:
    """Resultado del spectral matching."""
    matched_accel: np.ndarray     # acelerograma matcheado [g]
    dt: float                     # paso de tiempo [s]
    achieved_sa: np.ndarray       # Sa logrado en cada periodo [g]
    target_sa: np.ndarray         # Sa objetivo [g]
    periods: np.ndarray           # periodos [s]
    iterations: int               # iteraciones realizadas
    converged: bool               # si convergio dentro de tolerancia
    misfit_history: list[float] = field(default_factory=list)
    max_misfit: float = 0.0       # misfit maximo final


# ---- Newmark-beta SDOF solver -----------------------------------------------

def _sdof_response(ag: np.ndarray, dt: float, T: float,
                   zeta: float) -> tuple[np.ndarray, int]:
    """Respuesta de desplazamiento de un SDOF via Newmark-beta.

    Returns
    -------
    u : np.ndarray  historia de desplazamiento relativo
    idx_max : int   indice del maximo absoluto (t_max)
    """
    if T <= 0:
        return np.zeros_like(ag), 0

    omega = 2.0 * np.pi / T
    k = omega ** 2
    c = 2.0 * zeta * omega
    gamma = 0.5
    beta = 0.25

    n = len(ag)
    u = np.zeros(n)
    v = np.zeros(n)
    a = np.zeros(n)
    a[0] = -ag[0]

    a1 = 1.0 / (beta * dt ** 2)
    a4 = gamma / (beta * dt)
    K_hat = k + a1 + a4 * c

    for i in range(n - 1):
        F = -ag[i + 1]
        f_hat = (F
                 + (a1 * u[i] + (1.0 / (beta * dt)) * v[i]
                    + (1.0 / (2.0 * beta) - 1.0) * a[i])
                 + c * (a4 * u[i] + (gamma / beta - 1.0) * v[i]
                        + dt * (gamma / (2.0 * beta) - 1.0) * a[i]))
        u[i + 1] = f_hat / K_hat
        v[i + 1] = (a4 * (u[i + 1] - u[i])
                     - (gamma / beta - 1.0) * v[i]
                     - dt * (gamma / (2.0 * beta) - 1.0) * a[i])
        a[i + 1] = (a1 * (u[i + 1] - u[i])
                     - (1.0 / (beta * dt)) * v[i]
                     - (1.0 / (2.0 * beta) - 1.0) * a[i])

    idx_max = int(np.argmax(np.abs(u)))
    return u, idx_max


def _compute_sa(ag: np.ndarray, dt: float, periods: np.ndarray,
                zeta: float) -> np.ndarray:
    """Calcula pseudo-aceleracion espectral Sa [g] para cada periodo.

    Returns
    -------
    sa : np.ndarray  Sa [g] para cada periodo (mismas unidades que ag)
    """
    sa = np.zeros(len(periods))
    for j, T in enumerate(periods):
        if T <= 0:
            sa[j] = float(np.max(np.abs(ag)))
            continue
        omega = 2.0 * np.pi / T
        u, _ = _sdof_response(ag, dt, T, zeta)
        sa[j] = float(np.max(np.abs(u)) * omega ** 2)
    return sa


# ---- Frequency-domain scaling -----------------------------------------------

def _build_freq_gain(freqs: np.ndarray, target_periods: np.ndarray,
                     ratios: np.ndarray, relaxation: float) -> np.ndarray:
    """Construye la funcion de ganancia en el dominio de la frecuencia.

    Interpola log(ratio) desde las frecuencias de los periodos target
    al vector completo de frecuencias FFT, con suavizado.
    Fuera del rango de periodos target, la ganancia es 1.0 (sin cambio).

    Parameters
    ----------
    freqs : np.ndarray  frecuencias positivas del FFT [Hz]
    target_periods : np.ndarray  periodos target [s]
    ratios : np.ndarray  target_Sa / actual_Sa para cada periodo
    relaxation : float  factor de relajacion (0 < r <= 1)

    Returns
    -------
    gain : np.ndarray  ganancia para cada frecuencia (mismo tamano que freqs)
    """
    # Frecuencias correspondientes a los periodos target (ordenar ascendente)
    f_target = 1.0 / target_periods
    sort_idx = np.argsort(f_target)
    f_sorted = f_target[sort_idx]
    r_sorted = ratios[sort_idx]

    # Aplicar relajacion: ratio_efectivo = 1 + relaxation * (ratio - 1)
    r_relaxed = 1.0 + relaxation * (r_sorted - 1.0)

    # Interpolar en log-freq, log-ratio para suavidad
    log_f_sorted = np.log(np.maximum(f_sorted, 1e-12))
    log_r_relaxed = np.log(np.maximum(r_relaxed, 1e-6))

    # Para frecuencias fuera del rango, ganancia = 1.0 (log = 0)
    log_freqs = np.log(np.maximum(freqs, 1e-12))
    log_gain = np.interp(log_freqs, log_f_sorted, log_r_relaxed,
                         left=0.0, right=0.0)
    gain = np.exp(log_gain)
    return gain


def _apply_freq_scaling(acc: np.ndarray, dt: float,
                        target_periods: np.ndarray,
                        ratios: np.ndarray,
                        relaxation: float) -> np.ndarray:
    """Aplica escalado en frecuencia al acelerograma.

    Parameters
    ----------
    acc : np.ndarray  acelerograma [g]
    dt : float  paso de tiempo [s]
    target_periods : np.ndarray  periodos target [s]
    ratios : np.ndarray  target_Sa / actual_Sa para cada periodo
    relaxation : float  factor de relajacion

    Returns
    -------
    acc_scaled : np.ndarray  acelerograma escalado (misma longitud)
    """
    n = len(acc)
    # FFT
    spectrum = np.fft.rfft(acc)
    freqs = np.fft.rfftfreq(n, d=dt)

    # Construir ganancia
    gain = _build_freq_gain(freqs, target_periods, ratios, relaxation)

    # Aplicar ganancia
    spectrum_scaled = spectrum * gain

    # IFFT
    acc_scaled = np.fft.irfft(spectrum_scaled, n=n)
    return acc_scaled


# ---- Spectral match principal -----------------------------------------------

def spectral_match(
    acc: np.ndarray,
    dt: float,
    target_periods: np.ndarray,
    target_sa: np.ndarray,
    damping: float = 0.05,
    max_iter: int = 10,
    tol: float = 0.05,
) -> SpectralMatchOutput:
    """Ajusta un acelerograma para que su espectro matchee un target.

    Metodo iterativo de escalado en frecuencia con suavizado,
    inspirado en Hancock et al. (2006).

    Parameters
    ----------
    acc : np.ndarray
        Acelerograma original [g].
    dt : float
        Paso de tiempo [s].
    target_periods : np.ndarray
        Periodos del espectro objetivo [s].
    target_sa : np.ndarray
        Aceleraciones espectrales objetivo [g].
    damping : float
        Razon de amortiguamiento (default 0.05).
    max_iter : int
        Maximo de iteraciones (default 10).
    tol : float
        Tolerancia relativa maxima (default 0.05 = 5%).

    Returns
    -------
    SpectralMatchOutput
        Resultado con el acelerograma matcheado y metricas de convergencia.
    """
    acc = np.asarray(acc, dtype=float).copy()
    target_periods = np.asarray(target_periods, dtype=float)
    target_sa = np.asarray(target_sa, dtype=float)
    n = len(acc)

    misfit_history: list[float] = []
    converged = False

    for iteration in range(max_iter):
        # 1. Calcular Sa actual
        sa_current = _compute_sa(acc, dt, target_periods, damping)

        # 2. Calcular misfit
        safe_target = np.where(target_sa > 1e-12, target_sa, 1e-12)
        misfits = np.abs(sa_current - target_sa) / safe_target
        max_misfit = float(np.max(misfits))
        misfit_history.append(max_misfit)

        if max_misfit < tol:
            converged = True
            break

        # 3. Calcular ratios de ajuste
        safe_current = np.where(sa_current > 1e-12, sa_current, 1e-12)
        ratios = target_sa / safe_current

        # 4. Aplicar escalado en frecuencia con relajacion
        # Relajacion adaptativa: mas agresiva en iteraciones posteriores
        relaxation = min(0.7 + 0.05 * iteration, 0.95)
        acc = _apply_freq_scaling(acc, dt, target_periods, ratios, relaxation)

    # Sa final
    sa_final = _compute_sa(acc, dt, target_periods, damping)
    safe_target = np.where(target_sa > 1e-12, target_sa, 1e-12)
    final_misfit = float(np.max(np.abs(sa_final - target_sa) / safe_target))
    if not converged and final_misfit < tol:
        converged = True

    return SpectralMatchOutput(
        matched_accel=acc,
        dt=dt,
        achieved_sa=sa_final,
        target_sa=target_sa,
        periods=target_periods,
        iterations=len(misfit_history),
        converged=converged,
        misfit_history=misfit_history,
        max_misfit=final_misfit,
    )


__all__ = ["spectral_match", "SpectralMatchOutput"]
