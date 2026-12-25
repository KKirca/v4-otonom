"""Adim 2: tarihli OSM indirme (internetsiz; Overpass sahte fonksiyonla taklit edilir)."""
import pytest

import dr.overpass as op


class Cevap:
    def __init__(self, kod, js=None):
        self.status_code, self._js = kod, js

    def json(self):
        return self._js


BOS = {"elements": [], "osm3s": {}}


def test_tarih_ayari_overpass_metni():
    s = op.tarih_ayari("2023-02-05")
    assert '[date:"2023-02-05T00:00:00Z"]' in s and "{timeout}" in s and "{maxsize}" in s
    assert op.tarih_ayari("2023-02-05T00:00:00Z") == s


def test_429_sonra_basari_ustel_bekleme_ve_onbellek(tmp_path):
    sira = [Cevap(429), Cevap(504), Cevap(200, BOS)]
    bekleme, cagri = [], []

    def post(url, data):
        cagri.append(url)
        return sira.pop(0)

    js = op.istek({"data": "q"}, sunucular=["http://s1"], deneme=3, taban=5,
                  onbellek=tmp_path, post=post, uyku=bekleme.append)
    assert js == BOS and bekleme == [5, 10] and len(cagri) == 3
    # ikinci cagri internete gitmez: onbellekten gelir
    js2 = op.istek({"data": "q"}, sunucular=["http://s1"], onbellek=tmp_path,
                   post=lambda *a: pytest.fail("onbellek kullanilmadi"), uyku=bekleme.append)
    assert js2 == BOS


def test_engel_ve_gecmis_verisi_olmayan_sunucu_atlanir(tmp_path):
    cagri = []

    def post(url, data):
        cagri.append(url)
        if "engelli" in url:
            return Cevap(403)
        if "muzesiz" in url:
            return Cevap(200, {"elements": [], "remark": "runtime error: Tried to use museum file"})
        return Cevap(200, BOS)

    js = op.istek({"data": "q2"}, sunucular=["http://engelli", "http://muzesiz", "http://iyi"],
                  onbellek=tmp_path, post=post, uyku=lambda s: pytest.fail("kalici hatada beklenmemeli"))
    assert js == BOS and [u.split("//")[1].split("/")[0] for u in cagri] == ["engelli", "muzesiz", "iyi"]


def test_hepsi_basarisizsa_sinirli_deneme_ve_hata(tmp_path):
    cagri = []
    with pytest.raises(op.OverpassHatasi):
        op.istek({"data": "q3"}, sunucular=["http://a", "http://b"], deneme=3, onbellek=tmp_path,
                 post=lambda u, d: cagri.append(u) or Cevap(504), uyku=lambda s: None)
    assert len(cagri) == 6  # sunucu basina 3 deneme, sonsuz dongu yok


def _mini_osm():
    # 3 kavsak, 2 cift yonlu sokak (Kahramanmaras civari)
    dugum = [(1, 37.5800, 36.9300), (2, 37.5800, 36.9310), (3, 37.5810, 36.9310)]
    el = [{"type": "node", "id": i, "lat": la, "lon": lo} for i, la, lo in dugum]
    el += [{"type": "way", "id": 10, "nodes": [1, 2], "tags": {"highway": "residential"}},
           {"type": "way", "id": 11, "nodes": [2, 3], "tags": {"highway": "residential"}}]
    return {"elements": el, "osm3s": {}}


def test_load_graph_tarihi_sorguya_ekler_ve_ayarlari_geri_alir(monkeypatch):
    import osmnx as ox
    from osmnx import _overpass
    from dr.routing import load_graph
    sorgular = []

    def sahte_istek(data, **kw):
        sorgular.append(data["data"])
        return _mini_osm()

    monkeypatch.setattr(op, "istek", sahte_istek)
    eski_ayar, eski_fn = ox.settings.overpass_settings, _overpass._overpass_request
    G = load_graph(36.9290, 37.5790, 36.9320, 37.5820, tarih="2023-02-05")
    assert sorgular and all('[date:"2023-02-05T00:00:00Z"]' in q for q in sorgular)
    # OSMnx sadelestirmesi ara dugumu (2) siler: 1 ve 3 kalir
    assert len(G.nodes) == 2 and G.graph["osm_tarih"] == "2023-02-05"
    assert ox.settings.overpass_settings == eski_ayar and _overpass._overpass_request is eski_fn


def test_engel_mesaji_200_olsa_da_reddedilir(tmp_path):
    # overpass-api.de engeli HTTP 200 + {"error": ...} doner; bu onbellege yazilmamali.
    engel = {"error": "Your queries are permanently banned from overpass-api.de."}
    js = op.istek({"data": "q4"}, sunucular=["http://engel", "http://iyi"], onbellek=tmp_path,
                  post=lambda u, d: Cevap(200, engel if "engel" in u else BOS), uyku=lambda s: None)
    assert js == BOS


def test_osmnx_eski_onbellegi_once_kullanilir(tmp_path, monkeypatch):
    # Adim 2'den once indirilmis bugunku haritalar (AOI17) yeniden indirilmez.
    import osmnx as ox
    from osmnx import _http
    import requests
    monkeypatch.setattr(ox.settings, "cache_folder", str(tmp_path / "osmnx"))
    data = {"data": "eski-sorgu"}
    url = str(requests.Request("GET", "https://overpass-api.de/api/interpreter", params=data).prepare().url)
    _http._save_to_cache(url, BOS, True)
    js = op.istek(data, onbellek=tmp_path / "yeni", osmnx_onbellegi=True,
                  post=lambda *a: pytest.fail("internete gidildi"), uyku=lambda s: None)
    assert js == BOS


def test_internet_yoksa_beklemeden_hata(tmp_path, monkeypatch):
    import requests

    def post(url, data):
        raise requests.ConnectionError("ag yok")
    kw = dict(sunucular=["http://a", "http://b"], onbellek=tmp_path, post=post)
    uyku = []
    monkeypatch.setattr(op, "internet_var", lambda s: False)
    with pytest.raises(op.OverpassHatasi, match="İnternet yok"):
        op.istek({"data": "q9"}, uyku=uyku.append, **kw)
    assert uyku == []
    monkeypatch.setattr(op, "internet_var", lambda s: True)  # internet var, sunucu cevapsiz: K-4 (3 deneme) aynen
    with pytest.raises(op.OverpassHatasi, match="Hicbir"):
        op.istek({"data": "q9"}, uyku=uyku.append, **kw)
    assert len(uyku) == 4


def test_ayni_anda_iki_harita_birbirinin_tarihini_almaz(monkeypatch):
    """Web sunucusu bolgeleri arka planda hazirlarken sayfa baska harita isteyebilir; OSMnx'in ayari ise geneldir."""
    import time
    from concurrent.futures import ThreadPoolExecutor

    import osmnx as ox
    from osmnx import _overpass
    eski = ox.settings.overpass_settings, _overpass._overpass_request
    monkeypatch.setattr(op, "istek", lambda data, **kw: data["ayar"])

    def indir(tarih):
        with op.overpass_yonlendir(tarih):
            time.sleep(0.01)  # OSMnx sorguyu hazirlarken gecen sure
            ayar = _overpass._overpass_request({"ayar": ox.settings.overpass_settings})
            time.sleep(0.01)
        return tarih, ayar
    with ThreadPoolExecutor(6) as h:
        sonuc = list(h.map(indir, [None, "2023-02-05"] * 6))
    assert all(('[date:' in ayar) == (tarih is not None) for tarih, ayar in sonuc)
    assert (ox.settings.overpass_settings, _overpass._overpass_request) == eski
