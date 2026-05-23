"""Tests para clustering de records."""
import pytest
from seismicrecordsjm.clustering import RecordFeatures, cluster_records


def _make_records(n_per_group: int = 5):
    out = []
    # Grupo 1: cercanos, alta PGA
    for i in range(n_per_group):
        out.append(RecordFeatures(name=f"near{i}", pga=0.8 + i * 0.01, pgv=80,
                                  Mw=7.0, Rrup_km=5, Vs30_ms=400, duration_s=15))
    # Grupo 2: lejanos, baja PGA
    for i in range(n_per_group):
        out.append(RecordFeatures(name=f"far{i}", pga=0.1 + i * 0.005, pgv=20,
                                  Mw=6.5, Rrup_km=80, Vs30_ms=600, duration_s=30))
    return out


def test_two_clusters_separated():
    recs = _make_records(5)
    r = cluster_records(recs, k=2, seed=42)
    assert len(r.labels) == 10
    # Los primeros 5 deben compartir label, los siguientes otro
    g1 = set(r.labels[:5])
    g2 = set(r.labels[5:])
    assert len(g1) == 1 and len(g2) == 1
    assert g1 != g2


def test_pca_variance_sum():
    recs = _make_records(5)
    r = cluster_records(recs, k=2, seed=0)
    v1, v2 = r.explained_variance_ratio
    assert 0 <= v1 <= 1
    assert 0 <= v2 <= 1
    assert v1 + v2 <= 1.0001


def test_k1_assigns_all():
    recs = _make_records(3)
    r = cluster_records(recs, k=1)
    assert all(l == 0 for l in r.labels)


def test_invalid_inputs():
    with pytest.raises(ValueError):
        cluster_records([], k=2)
    with pytest.raises(ValueError):
        cluster_records([RecordFeatures("a", 0.1)], k=0)
