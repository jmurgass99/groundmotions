# -*- coding: utf-8 -*-
"""Tests para la generacion de curvas IDA consolidada en GroundMotions."""
from groundmotions.idagen import generate_ida_script
from groundmotions.idagen_schemas import IDAGenIn, SDOFModel


def test_idagen_script_in_seismicrecords():
    inp = IDAGenIn(
        sdof=SDOFModel(mass=1.0, k=39.478, zeta=0.05),
        records=["GM0.AT2", "GM1.AT2", "GM2.AT2"],
        scale_factors=[0.5, 1.0, 1.5, 2.0],
        gm_dt=0.01,
    )
    res = generate_ida_script(inp)
    assert res.script != ""
    assert res.n_records == 3
    assert res.n_scales == 4
    assert res.n_analyses == 12
    assert "import openseespy.opensees as ops" in res.script
