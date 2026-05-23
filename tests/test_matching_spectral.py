"""Tests para seismicrecordsjm.matching.spectral_matching (SR-003)."""
import numpy as np
import pytest

from seismicrecordsjm.matching.spectral_matching import (
    spectral_match,
    SpectralMatchOutput,
    _compute_sa,
)


def _ricker_pulse(dt: float = 0.01, duration: float = 10.0,
                  fp: float = 2.0, amp: float = 0.3) -> np.ndarray:
    """Pulso de Ricker (Mexican hat wavelet) como acelerograma sintetico."""
    t = np.arange(0, duration, dt)
    arg = (np.pi * fp * (t - 1.0 / fp)) ** 2
    return (1.0 - 2.0 * arg) * np.exp(-arg) * amp


def _synthetic_record(dt: float = 0.01, duration: float = 15.0,
                      pga: float = 0.3, seed: int = 99) -> np.ndarray:
    """Ruido gaussiano modulado (envelope tipo Saragoni-Hart)."""
    rng = np.random.default_rng(seed)
    t = np.arange(0, duration, dt)
    env = np.where(t < 2, t / 2.0, np.exp(-(t - 2.0) * 0.15))
    noise = rng.standard_normal(len(t))
    a = noise * env
    a = a * pga / np.max(np.abs(a))
    return a


# ----- Test 1: Matching de pulso contra espectro plano -----------------------

def test_match_pulse_to_flat_spectrum():
    """Matching de un pulso Ricker contra espectro plano -> misfit < 10%."""
    dt = 0.01
    acc = _ricker_pulse(dt=dt, duration=10.0, fp=2.0, amp=0.3)
    periods = np.array([0.3, 0.5, 0.8, 1.0, 1.5, 2.0])
    target_sa = np.full_like(periods, 0.5)  # espectro plano 0.5g

    result = spectral_match(
        acc, dt,
        target_periods=periods,
        target_sa=target_sa,
        damping=0.05,
        max_iter=10,
        tol=0.10,
    )

    assert isinstance(result, SpectralMatchOutput)
    # Misfit final < 10%
    safe_target = np.where(target_sa > 1e-12, target_sa, 1e-12)
    misfits = np.abs(result.achieved_sa - target_sa) / safe_target
    assert np.max(misfits) < 0.10, (
        f"Max misfit {np.max(misfits):.3f} > 0.10. "
        f"achieved_sa={result.achieved_sa}, target_sa={target_sa}"
    )


# ----- Test 2: Preserva duracion y PGA razonable ----------------------------

def test_match_preserves_duration_and_pga():
    """El acelerograma matcheado preserva duracion y PGA razonable."""
    dt = 0.01
    acc = _synthetic_record(dt=dt, duration=15.0, pga=0.3, seed=42)
    n_original = len(acc)
    pga_original = float(np.max(np.abs(acc)))

    periods = np.array([0.3, 0.5, 1.0, 1.5, 2.0])
    target_sa = np.array([0.8, 0.7, 0.5, 0.3, 0.2])

    result = spectral_match(
        acc, dt,
        target_periods=periods,
        target_sa=target_sa,
        damping=0.05,
        max_iter=10,
        tol=0.10,
    )

    # Misma longitud (misma duracion)
    assert len(result.matched_accel) == n_original
    assert result.dt == dt

    # PGA del matcheado dentro de rango razonable (no mas de 5x original)
    pga_matched = float(np.max(np.abs(result.matched_accel)))
    assert pga_matched < pga_original * 5.0, (
        f"PGA matched {pga_matched:.3f} > 5x PGA original {pga_original:.3f}"
    )


# ----- Test 3: Convergencia - misfit decrece con iteraciones -----------------

def test_convergence_misfit_decreases():
    """El misfit decrece (o se mantiene) con iteraciones sucesivas."""
    dt = 0.01
    acc = _synthetic_record(dt=dt, duration=12.0, pga=0.25, seed=77)
    periods = np.array([0.3, 0.5, 1.0, 1.5])
    target_sa = np.array([0.6, 0.5, 0.4, 0.25])

    result = spectral_match(
        acc, dt,
        target_periods=periods,
        target_sa=target_sa,
        damping=0.05,
        max_iter=8,
        tol=0.01,  # tolerancia estricta para forzar varias iteraciones
    )

    assert len(result.misfit_history) >= 2, (
        "Se esperan al menos 2 iteraciones para verificar convergencia"
    )

    # El misfit final debe ser menor que el inicial
    assert result.misfit_history[-1] < result.misfit_history[0], (
        f"Misfit no disminuyo: {result.misfit_history}"
    )


# ----- Test 4: Output contiene campos esperados ------------------------------

def test_output_fields():
    """Verifica que SpectralMatchOutput tenga todos los campos."""
    dt = 0.02
    t = np.arange(0, 5, dt)
    acc = np.sin(2 * np.pi * 1.5 * t) * 0.2

    periods = np.array([0.5, 1.0])
    target_sa = np.array([0.5, 0.3])

    result = spectral_match(acc, dt, periods, target_sa, max_iter=3)

    assert hasattr(result, "matched_accel")
    assert hasattr(result, "achieved_sa")
    assert hasattr(result, "iterations")
    assert hasattr(result, "converged")
    assert hasattr(result, "misfit_history")
    assert hasattr(result, "max_misfit")
    assert result.achieved_sa.shape == periods.shape
    assert result.iterations <= 3
    assert result.max_misfit >= 0
