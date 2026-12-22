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
