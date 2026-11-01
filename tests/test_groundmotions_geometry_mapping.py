"""Tests para SpectralGridMapping en GroundMotions."""
from groundmotions.geometry_mapping import SemanticSpectralBand, build_spectral_grid_mesh


def test_spectral_grid_mapping_refinement():
    bands = [
        SemanticSpectralBand("SHORT", 0.1, 0.4),
        SemanticSpectralBand("PLATEAU", 0.4, 1.0),
    ]
    nodes_3, map_3, sum_3 = build_spectral_grid_mesh(bands=bands, periods_per_band=3)
    nodes_10, map_10, sum_10 = build_spectral_grid_mesh(bands=bands, periods_per_band=10)

    assert len(nodes_3) == 6
    assert len(nodes_10) == 20
    assert len(map_10.band_to_periods["SHORT"]) == 10
    assert len(map_10.band_to_periods["PLATEAU"]) == 10
    assert sum_10["max_Sa_g"] > 0.1
    assert sum_10["arias_Ia_m_s"] > 0.01
