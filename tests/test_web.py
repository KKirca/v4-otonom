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


def _url(A, B, ek=""):
    return "/api/rota?aoi=AOI17&a={},{}&b={},{}{}".format(*A, *B, ek)


def test_kappa_ayari_rotayi_degistirir():
    """Belirsiz ana yol kisa, temiz yan yol uzun: kappa=0 ana yolda kalir, kappa=3 kacar."""
    def senaryo(aoi, tarih):
        G, oz = _senaryo(aoi, tarih)
        for u, v, d in G.edges(data=True):
            d["closed"] = d["uncertain"] = False
            d["delay"] = 0.0
            d["length"] = 100.0 if max(u, v) <= 5 else 150.0  # en alt sokak kisa
            d["uncertain"] = max(u, v) <= 5
        return G, oz
    from tests.conftest import ADIM, X0, Y0, _latlon
    c = create_app(senaryo_fn=senaryo).test_client()
    A, B = _latlon(X0, Y0), _latlon(X0 + 5 * ADIM, Y0)
    b = {k: c.get(_url(A, B, "&kappa=%s" % k)).get_json()["en_guvenli"]["risk"]["belirsiz_m"] for k in (0, 3)}
    assert b[0] == pytest.approx(500) and b[3] == 0
    assert c.get(_url(A, B)).get_json()["kappa"] == 3.0  # varsayilan K-8


def test_tarih_ayari_senaryoya_ulasir():
    gelen = []
    c = create_app(senaryo_fn=lambda a, t: gelen.append((a, t)) or _senaryo(a, t)).test_client()
    c.get("/api/senaryo?aoi=AOI16&tarih=2023-02-05"); c.get("/api/senaryo?aoi=AOI16&tarih=bugun")
    assert gelen == [("AOI16", "2023-02-05"), ("AOI16", None)]


def test_kavsak_uzakligi_ve_fark_dondurulur(istemci):
    from tests.conftest import X0, Y0, _latlon
    js = istemci.get(_url(_latlon(X0 - 300, Y0 - 400), _latlon(X0 + 500, Y0 + 500))).get_json()
    assert js["kavsak_uzakligi_m"]["a"] == pytest.approx(500, abs=1) and js["kavsak_uzakligi_m"]["b"] < 1
    assert js["fark"]["metin"]


def test_beklenmeyen_hata_json_500_dondurur():
    def patla(aoi, tarih):
        raise OSError("Overpass yok")
    r = create_app(senaryo_fn=patla).test_client().get("/api/senaryo")
    assert r.status_code == 500 and "Sunucu hatası" in r.get_json()["hata"]


def test_bozuk_kappa_turkce_hata(istemci):
    G, A, B = sahte_sehir()
    r = istemci.get(_url(A, B, "&kappa=abc"))
    assert r.status_code == 400 and r.get_json()["hata"] == "kappa sayı olmalı"


def test_model_bolgesi_listede_ve_yol_agi_gelir(istemci):
    js = istemci.get("/api/bolgeler").get_json()
    assert "MARAS_MODEL" in js["bolgeler"] and js["adlar"]["MARAS_MODEL"] == "Kahramanmaraş (model)"
    y = istemci.get("/api/senaryo?aoi=MARAS_MODEL").get_json()["yollar"]
    assert y["type"] == "MultiLineString" and len(y["coordinates"]) == 60  # 6x6 izgara: 60 sokak, cift yonlu bir kez


def test_sayfa_dis_adrese_muhtac_degil(istemci):
    """Sayfanin yukledigi her dosya bu sunucuda; tek dis adres istege bagli OSM altligi. Leaflet resimleri de yerel."""
    import re
    html = istemci.get("/").get_data(as_text=True)
    yuklenen = re.findall(r'<(?:script|link|img|iframe)[^>]*(?:src|href)="([^"]+)"', html)
    assert yuklenen and all(a.startswith("/static/") for a in yuklenen)
    assert re.findall(r"https?://[^/'\"]+", html) == ["https://{s}.tile.openstreetmap.org"]
    for a in yuklenen + ["/static/leaflet/LICENSE"]:
        assert istemci.get(a).status_code == 200, a
    css = istemci.get("/static/leaflet/leaflet.css").get_data(as_text=True)
    resim = {r for r in re.findall(r"url\(([^)]+)\)", css) if not r.startswith("#")}
    assert resim and all(r.startswith("images/") for r in resim)
    for r in resim | {"images/marker-icon-2x.png", "images/marker-shadow.png"}:
        assert istemci.get("/static/leaflet/" + r).status_code == 200, r


def test_on_yukleme_hepsini_bir_kez_hazirlar_ve_hatada_durmaz():
    from dr.overpass import OverpassHatasi
    from web.app import AOI_LISTESI, TARIHLER, create_app
    cagri = []

    def kur(aoi, tarih):
        cagri.append((aoi, tarih))
        if aoi == "AOI16":
            raise OverpassHatasi("İnternet yok")
        return sahte_sehir()[0], {}
    app = create_app(kur)
    app.on_yukle()
    assert len(cagri) == len(set(cagri)) == len(AOI_LISTESI) * len(TARIHLER) and cagri[0] == ("AOI17", None) and cagri[-1][0] == "AOI04"
    c = app.test_client()
    assert c.get("/api/senaryo?aoi=AOI17").status_code == 200 and cagri.count(("AOI17", None)) == 1  # hazir olan yeniden kurulmaz
    r = c.get("/api/senaryo?aoi=AOI16")
    assert r.status_code == 503 and "İnternet yok" in r.get_json()["hata"]
