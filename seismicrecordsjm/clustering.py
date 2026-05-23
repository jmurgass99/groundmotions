"""
Clustering simple de records (idea #19).

Pure-numpy PCA + k-means para agrupar registros sísmicos por similitud
de features (PGA, PGV, PGD, Mw, Rrup, Vs30, duración).

Reduce a 2 PCs y aplica k-means. No requiere scikit-learn.

Multi-code: agnóstico al código (features puramente numéricas).
"""
from dataclasses import dataclass
from typing import List, Tuple
import numpy as np


@dataclass(frozen=True)
class RecordFeatures:
    name: str
    pga: float
    pgv: float = 0.0
    pgd: float = 0.0
    Mw: float = 0.0
    Rrup_km: float = 0.0
    Vs30_ms: float = 0.0
    duration_s: float = 0.0


@dataclass(frozen=True)
class ClusterResult:
    labels: List[int]
    centers_PC: np.ndarray   # k x 2 (PCA space)
    explained_variance_ratio: Tuple[float, float]
    pcs: np.ndarray          # n x 2


def _pca_2d(X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    X0 = X - X.mean(axis=0, keepdims=True)
    # Estandariza
    s = X0.std(axis=0, keepdims=True)
    s[s == 0] = 1.0
    Xs = X0 / s
    cov = np.cov(Xs.T)
    eigvals, eigvecs = np.linalg.eigh(cov)
    order = np.argsort(eigvals)[::-1]
    eigvals = eigvals[order]
    eigvecs = eigvecs[:, order]
    pcs = Xs @ eigvecs[:, :2]
    total = eigvals.sum()
    if total <= 0:
        ratio = (0.0, 0.0)
    else:
        ratio = (float(eigvals[0] / total), float(eigvals[1] / total))
    return pcs, np.array(ratio)


def _kmeans(X: np.ndarray, k: int, n_iter: int = 50, seed: int = 0):
    rng = np.random.default_rng(seed)
    n = X.shape[0]
    idx = rng.choice(n, size=min(k, n), replace=False)
    centers = X[idx].copy()
    labels = np.zeros(n, dtype=int)
    for _ in range(n_iter):
        d = np.linalg.norm(X[:, None, :] - centers[None, :, :], axis=2)
        new_labels = d.argmin(axis=1)
        if np.array_equal(new_labels, labels):
            break
        labels = new_labels
        for i in range(k):
            mask = labels == i
            if mask.any():
                centers[i] = X[mask].mean(axis=0)
    return labels, centers


def cluster_records(records: List[RecordFeatures], k: int = 3, seed: int = 0) -> ClusterResult:
    if len(records) == 0:
        raise ValueError("se requiere al menos un record")
    if k < 1:
        raise ValueError("k >= 1")
    feats = np.array([[r.pga, r.pgv, r.pgd, r.Mw, r.Rrup_km, r.Vs30_ms, r.duration_s]
                      for r in records], dtype=float)
    pcs, var_ratio = _pca_2d(feats)
    labels, centers = _kmeans(pcs, k=min(k, len(records)), seed=seed)
    return ClusterResult(
        labels=labels.tolist(),
        centers_PC=centers,
        explained_variance_ratio=(float(var_ratio[0]), float(var_ratio[1])),
        pcs=pcs,
    )
