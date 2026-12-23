"""K-15: yol uzunlugu tek sayim."""
from pathlib import Path

import networkx as nx
import pytest

from dr.aoi import yol_km

ROOT = Path(__file__).resolve().parents[1]


def _graf():
    G = nx.MultiDiGraph()
    G.add_edge(1, 2, osmid=10, length=1000.0, liq=0.2)
    G.add_edge(2, 1, osmid=10, length=1000.0, liq=0.2)  # ayni yol, ters yon
    G.add_edge(2, 3, osmid=11, length=500.0, liq=0.0)   # tek yon
    G.add_edge(1, 2, osmid=12, length=1500.0, liq=0.0)  # ayni kavsaklar, baska yol
    G.add_edge(3, 4, osmid=[14, 13], length=250.0)      # birlesik kenar, kimlik sirasi farkli
    G.add_edge(4, 3, osmid=[13, 14], length=250.0)
    return G


def test_cift_yonlu_yol_bir_kez_sayilir():
    assert yol_km(_graf()) == pytest.approx(3.25)


def test_kosullu_toplam_da_tek_sayim():
    assert yol_km(_graf(), lambda d: d.get("liq", 0) > 0.1) == pytest.approx(1.0)


@pytest.mark.parametrize("ad,adet", [("graf_karsilastir", 1), ("run_sivilasma", 2)])
def test_betikler_tek_sayimi_kullanir(ad, adet):
    k = (ROOT / "scripts" / (ad + ".py")).read_text()
    assert k.count("yol_km(G") == adet and "for *_, d in G0.edges" not in k and "for _, _, d in G.edges" not in k
