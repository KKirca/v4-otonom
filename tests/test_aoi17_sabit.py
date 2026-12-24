"""AOI17 sonucu degismez: hasarsiz 4270 m, R=25 icin 4522 m (gercek veri, onbellekteki yol agi, internetsiz).
EMSR verisi ya da onbellek yoksa atlanir."""
import glob
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


class _Internet(Exception):
    pass


@pytest.fixture
def kok(monkeypatch):
    monkeypatch.chdir(ROOT)
    if not glob.glob("data/emsr648/*AOI17*") or not os.path.isdir("cache"):
        pytest.skip("EMSR648 AOI17 verisi ya da harita onbellegi yok")

    def yok(*a, **k):
        raise _Internet()
    monkeypatch.setattr("dr.overpass.requests.post", yok)


def test_aoi17_4270_ve_4522(kok):
    from dr.aoi import emsr_uygula, hasar_bloklari, kutu_ve_noktalar, rota_ozeti
    from dr.belirsiz import iki_rota
    from dr.routing import load_graph
    from dr.senaryo import senaryo_kur
    kutu, A, B = kutu_ve_noktalar("AOI17")
    try:
        G = load_graph(*kutu)
    except _Internet:
        pytest.skip("AOI17 yol agi onbellekte yok")
    assert rota_ozeti(G, A, B)[:2] == ("ACIK", 4270)
    emsr_uygula(G, hasar_bloklari("AOI17", G.graph["crs"]), R=25.0)
    assert rota_ozeti(G, A, B)[:2] == ("ACIK", 4522)
    S, ozet = senaryo_kur("AOI17")  # web'in kullandigi yol: model katmani EMSR sahasinda kendiliginden eklenmez
    assert not ozet["model"] and round(iki_rota(S, A, B)["en_kisa"][1]["uzunluk_m"]) == 4522
