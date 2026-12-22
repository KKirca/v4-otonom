"""Adim 8: Web API testleri (Flask test istemcisi; sahte 6x6 sehir, internetsiz)."""
import pytest

pytest.importorskip("flask")

from web.app import create_app
from tests.conftest import sahte_sehir


def _senaryo(aoi, tarih):
    G, A, B = sahte_sehir()
    path_kenar = list(G.edges(keys=True, data=True))
    # bir kenar kapali, bir kenar gecikmeli, bir kenar belirsiz (rota icin alternatif bol)
    path_kenar[5][3]["closed"] = True
    path_kenar[20][3]["delay"] = 100.0
    path_kenar[40][3]["uncertain"] = True
    G.graph["varsayilan_A"], G.graph["varsayilan_B"] = A, B
    return G, {"aoi": aoi, "tarih": tarih or "bugun", "kenar": len(G.edges), "kapali": 1,
               "gecikmeli": 1, "belirsiz": 1, "fay_kapali": 0, "sivilasma_gecikmeli": 0}


@pytest.fixture
def istemci():
    return create_app(senaryo_fn=_senaryo).test_client()


def test_ana_sayfa_acilir(istemci):
    r = istemci.get("/")
    assert r.status_code == 200 and b"leaflet" in r.data.lower()


def test_senaryo_katmanlari(istemci):
    js = istemci.get("/api/senaryo?aoi=AOI17").get_json()
    siniflar = {f["properties"]["sinif"] for f in js["katmanlar"]["features"]}
    assert siniflar == {"kapali", "gecikmeli", "belirsiz"}
    assert len(js["A"]) == 2 and len(js["kutu"]) == 4


def test_senaryo_eksik_katmanlari_dondurur(sahte_senaryo):
    c = create_app(senaryo_fn=lambda aoi, tarih: sahte_senaryo(aoi, tarih=tarih)).test_client()
    r = c.get("/api/senaryo?aoi=AOI17")
    assert r.status_code == 200
    assert r.get_json()["ozet"]["eksik_katmanlar"] == ["fay", "sivilasma"]  # calisma klasorunde data/ yok


def test_rota_iki_rota_dondurur(istemci):
    G, A, B = sahte_sehir()
    r = istemci.get("/api/rota?aoi=AOI17&a={},{}&b={},{}".format(*A, *B))
    assert r.status_code == 200
    js = r.get_json()
    for ad in ("en_kisa", "en_guvenli"):
        geo = js[ad]["geometri"]
        assert geo["type"] == "LineString" and len(geo["coordinates"]) >= 2
        lon, lat = geo["coordinates"][0]
        assert abs(lat - A[0]) < 0.001 and abs(lon - A[1]) < 0.001  # rota A yakinindan baslar
        assert js[ad]["risk"]["uzunluk_m"] == pytest.approx(1000.0)  # 6x6 izgara: 5+5 blok * 100 m
    assert js["en_guvenli"]["risk"]["belirsiz_kenar"] == 0
    assert "temizleme" not in js


def test_acik_rota_yoksa_temizleme(istemci):
    def kapali(aoi, tarih):
        G, oz = _senaryo(aoi, tarih)
        for *_, d in G.edges(data=True):
            d["closed"] = True
        return G, oz
    c = create_app(senaryo_fn=kapali).test_client()
    G, A, B = sahte_sehir()
    js = c.get("/api/rota?a={},{}&b={},{}".format(*A, *B)).get_json()
    assert js["en_kisa"] is None and js["temizleme"]["kapali_segment"] == 10


@pytest.mark.parametrize("sorgu", ["a=1,2", "a=abc&b=1,2", "a=0,0&b=0,0", "aoi=AOI99&a=1,2&b=1,2"])
def test_hatali_girdi_400(istemci, sorgu):
    r = istemci.get("/api/rota?" + sorgu)
    assert r.status_code == 400 and "hata" in r.get_json()
