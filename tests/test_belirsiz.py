"""Adim 7: "Emin degilim" katmani ve iki rota (internetsiz, sahte 6x6 sehir)."""
import numpy as np
import osmnx as ox
from rasterio.transform import from_origin

from dr.belirsiz import (belirsiz_isaretle, belirsiz_poligonlar, guvenli_graf, iki_rota,
                         kalibrasyon, rota_riski)
from dr.routing import edge_cost, shortest_route
from tests.conftest import CRS, X0, Y0, sahte_sehir


def _rotanin_ortasina_leke(G, A, B):
    path, L = shortest_route(G, A, B)
    u, v = path[len(path) // 2], path[len(path) // 2 + 1]
    e = ox.graph_to_gdfs(G, nodes=False)
    return e.loc[(u, v, 0), "geometry"].interpolate(0.5, normalized=True).buffer(5), path, L


def test_isaretleme_maliyeti_degistirmez():
    G, A, B = sahte_sehir()
    leke, path, L = _rotanin_ortasina_leke(G, A, B)
    once = {(u, v): edge_cost(u, v, G[u][v]) for u, v in G.edges()}
    n = belirsiz_isaretle(G, [leke], R=10)
    assert n >= 2  # iki yon
    assert {(u, v): edge_cost(u, v, G[u][v]) for u, v in G.edges()} == once
    assert shortest_route(G, A, B)[1] == L


def test_iki_rota_en_guvenli_belirsizden_kacar():
    G, A, B = sahte_sehir()
    leke, _, L = _rotanin_ortasina_leke(G, A, B)
    belirsiz_isaretle(G, [leke], R=10)
    r = iki_rota(G, A, B, kappa=3.0)
    (p1, k1), (p2, k2) = r["en_kisa"], r["en_guvenli"]
    assert k1["uzunluk_m"] == L and k1["belirsiz_kenar"] >= 1
    assert k2["belirsiz_kenar"] == 0 and k2["uzunluk_m"] >= k1["uzunluk_m"]
    # izgarada esit uzunlukta alternatif var: guvenli rota uzamadan kacabilir
    assert k2["uzunluk_m"] == L


def test_guvenli_graf_orijinali_bozmaz():
    G, A, B = sahte_sehir()
    leke, _, _ = _rotanin_ortasina_leke(G, A, B)
    belirsiz_isaretle(G, [leke], R=10)
    H = guvenli_graf(G, kappa=3.0)
    assert all(d.get("delay", 0) == 0 for *_, d in G.edges(data=True))
    assert any(d.get("delay", 0) == 3.0 * d["length"] for *_, d in H.edges(data=True) if d.get("uncertain"))


def test_tum_alternatifler_belirsizse_en_guvenli_yine_de_rota_verir():
    G, A, B = sahte_sehir()
    for *_, d in G.edges(data=True):
        d["uncertain"] = True
    r = iki_rota(G, A, B, kappa=10.0)
    assert r["en_guvenli"][0] is not None
    assert r["en_guvenli"][1]["uzunluk_m"] == r["en_kisa"][1]["uzunluk_m"]


def test_kapali_rota_yoksa_ikisi_de_none():
    G, A, B = sahte_sehir()
    for *_, d in G.edges(data=True):
        d["closed"] = True
    r = iki_rota(G, A, B)
    assert r["en_kisa"] == (None, None) and r["en_guvenli"] == (None, None)


def test_olasilik_bandi_poligonlari():
    prob = np.zeros((100, 100))
    prob[10:30, 10:30] = 0.3   # belirsiz bant
    prob[60:80, 60:80] = 0.9   # kesin tespit: belirsiz degil
    T = from_origin(X0, Y0 + 100, 1.0, 1.0)  # 1 m piksel, UTM
    polys = belirsiz_poligonlar(prob, T, CRS, CRS, alt=0.2, ust=0.5)
    assert len(polys) == 1 and abs(polys[0].area - 400) < 1e-6


def test_kalibrasyon_kutulari():
    p = np.array([0.01, 0.1, 0.3, 0.3, 0.6, 0.9])
    y = np.array([0, 0, 1, 0, 1, 1], bool)
    k = {(lo, hi): (n, r) for lo, hi, n, r in kalibrasyon(p, y)}
    assert k[(0.2, 0.5)] == (2, 0.5) and k[(0.8, 1.0)] == (1, 1.0)


def test_rota_riski_olculeri():
    G, A, B = sahte_sehir()
    p, L = shortest_route(G, A, B)
    u, v = p[0], p[1]
    for d in G[u][v].values():
        d["uncertain"] = True
    k = rota_riski(G, p)
    assert k["uzunluk_m"] == L and k["belirsiz_kenar"] == 1 and k["belirsiz_m"] == 100.0


def test_rastgele_ciftler_yol_yokken_cokmez():
    from dr.belirsiz import rastgele_ciftler
    G, _, _ = sahte_sehir()
    for u, v, d in G.edges(data=True):  # 2. ve 3. sutun arasi kapali: sehir ikiye bolunur
        if {u % 6, v % 6} == {2, 3}:
            d["closed"] = True
    c, yok = rastgele_ciftler(G, n=60)
    assert yok > 0 and len(c) == 60 - yok > 0
    for *_, d in G.edges(data=True):
        d["closed"] = True
    assert rastgele_ciftler(G, n=10) == ([], 10)


def _risk(u, b):
    return {"uzunluk_m": u, "belirsiz_m": b}


def test_rota_farki_metni_yonu_dogru_soyler():
    from dr.belirsiz import rota_farki
    f = rota_farki(_risk(4200, 300), _risk(3704, 0))  # gece raporundaki "-496 m daha uzun" durumu
    assert f["uzunluk_m"] == -496 and "496 m daha kısa" in f["metin"] and "-" not in f["metin"] and "uzun," not in f["metin"]
    f = rota_farki(_risk(2650, 919), _risk(3644, 0))
    assert "994 m daha uzun" in f["metin"] and "919 m daha az belirsiz" in f["metin"]
    assert rota_farki(_risk(10, 0), _risk(10, 0))["metin"] == "İki rota aynı."
    assert rota_farki(None, _risk(1, 1)) is None


def test_run_belirsiz_komut_satiri_farki_yazar(monkeypatch, tmp_path, capsys):
    """Gercek betik, sahte sehirle: yol olmayan ciftler var, cokmez ve A-B farkini yazar."""
    import runpy
    import sys

    import geopandas as gpd
    from shapely.geometry import Point
    from dr import aoi, routing
    G, A, B = sahte_sehir()
    G.add_node(99, x=X0 - 5000, y=Y0)  # hicbir yere bagli olmayan kavsak
    blok = gpd.GeoDataFrame({"damage_gra": ["Possibly damaged"]}, geometry=[Point(X0 + 250, Y0).buffer(5)], crs=CRS)
    monkeypatch.setattr(aoi, "kutu_ve_noktalar", lambda *a: ((0, 0, 1, 1), A, B))
    monkeypatch.setattr(aoi, "hasar_bloklari", lambda *a: blok)
    monkeypatch.setattr(routing, "load_graph", lambda *a, **k: G)
    monkeypatch.setattr(sys, "argv", ["run_belirsiz", "SAHTE"])
    monkeypatch.chdir(tmp_path)
    runpy.run_module("scripts.run_belirsiz", run_name="__main__")
    out = capsys.readouterr().out
    assert "3.0,fark," in out and ("İki rota" in out or "Güvenli rota" in out)
