"""Tests for the hardcoded external dataset catalogs (grupo F)."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from groundmotions.catalogs import (
    CatalogEntry,
    PEER_NGA_TOP,
    RENADIC_RECORDS,
    LAQUILA_2009,
    HW1_RECORDS,
    load_peer_at2,
    load_renadic_dat,
    load_laquila,
    load_hw1_record,
)
from groundmotions.record import SeismicRecord


FIX = Path(__file__).parent / "fixtures"


# ---------------------------------------------------------------- PEER
def test_peer_nga_top_has_five_records():
    assert len(PEER_NGA_TOP) == 5
    names = {e.name for e in PEER_NGA_TOP}
    assert any("NORTHR" in n for n in names)
    assert any("LOMAP" in n for n in names)
    assert any("IMPVALL" in n or "ELC" in n for n in names)
    assert any("KOBE" in n for n in names)
    assert any("CHICHI" in n for n in names)


def test_peer_nga_metadata_reasonable():
    for e in PEER_NGA_TOP:
        assert isinstance(e, CatalogEntry)
        assert 5.0 < e.Mw < 9.0
        assert 0.0 < e.Rrup_km < 200.0
        assert 100.0 < e.Vs30_m_s < 1500.0
        assert 0.0 < e.PGA_g < 2.0


def test_load_peer_at2_with_synthetic_fixture():
    rec = load_peer_at2(FIX / "synthetic_peer.at2", entry=PEER_NGA_TOP[0])
    assert isinstance(rec, SeismicRecord)
    assert rec.dt == pytest.approx(0.005)
    assert rec.accel.size == 10
    assert rec.metadata.event == PEER_NGA_TOP[0].event
    assert rec.metadata.Mw == pytest.approx(PEER_NGA_TOP[0].Mw)


def test_load_peer_at2_no_entry_uses_filename():
    rec = load_peer_at2(FIX / "synthetic_peer.at2")
    assert rec.metadata.name == "synthetic_peer"
    assert rec.PGA() > 0.0


# -------------------------------------------------------------- RENADIC
def test_renadic_catalog_has_five_chilean_records():
    assert len(RENADIC_RECORDS) == 5
    countries = {e.country for e in RENADIC_RECORDS}
    assert countries == {"CL"}
    events = " ".join(e.event for e in RENADIC_RECORDS)
    assert "Maule" in events
    assert "Llolleo" in events or "Valparaiso" in events


def test_load_renadic_dat_with_synthetic_fixture():
    rec = load_renadic_dat(
        FIX / "synthetic_renadic.dat",
        entry=RENADIC_RECORDS[0],
        has_time=True,
        component=0,
    )
    assert isinstance(rec, SeismicRecord)
    assert rec.accel.size == 10
    assert rec.dt == pytest.approx(0.010)
    assert rec.metadata.station == RENADIC_RECORDS[0].station
    assert rec.PGA() == pytest.approx(0.08, abs=1e-6)


def test_load_renadic_dat_select_component():
    rec0 = load_renadic_dat(FIX / "synthetic_renadic.dat", component=0)
    rec1 = load_renadic_dat(FIX / "synthetic_renadic.dat", component=1)
    # Component 0 PGA = 0.08, component 1 PGA = 0.04
    assert rec0.PGA() > rec1.PGA()


# --------------------------------------------------------------- L'Aquila
def test_laquila_metadata():
    assert LAQUILA_2009.Mw == pytest.approx(6.3)
    assert LAQUILA_2009.Rrup_km == pytest.approx(4.6)
    assert LAQUILA_2009.faulting == "normal"
    assert LAQUILA_2009.country == "IT"


def test_load_laquila_synthetic_placeholder():
    rec = load_laquila()  # no path → synthetic
    assert isinstance(rec, SeismicRecord)
    assert rec.PGA() == pytest.approx(LAQUILA_2009.PGA_g, rel=1e-6)
    assert rec.metadata.Mw == pytest.approx(6.3)
    assert "synthetic" in rec.metadata.database.lower()


def test_load_laquila_missing_path_raises_instead_of_synthetic():
    """Antes una ruta mal escrita devolvía en silencio el ruido blanco
    sintético con PGA 0,33 g y los metadatos de L'Aquila. Ahora solo
    `path=None` pide el sustituto sintético."""
    with pytest.raises(FileNotFoundError):
        load_laquila(path=Path("does_not_exist.ascii"))


# ------------------------------------------------------------------ HW1
def test_hw1_records_count_and_pga_ordering():
    assert len(HW1_RECORDS) == 3
    pgas = [e.PGA_g for e in HW1_RECORDS]
    assert pgas == sorted(pgas)  # low → high
    assert pgas[0] == pytest.approx(0.20)
    assert pgas[-1] == pytest.approx(0.40)


def test_load_hw1_record_pga_matches_catalog():
    for i, entry in enumerate(HW1_RECORDS):
        rec = load_hw1_record(i)
        assert rec.PGA() == pytest.approx(entry.PGA_g, rel=1e-6)
        assert rec.metadata.name == entry.name


def test_load_hw1_record_invalid_index():
    with pytest.raises(IndexError):
        load_hw1_record(7)
