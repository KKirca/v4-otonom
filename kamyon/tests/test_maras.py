"""Asama 6-7: uydu verisi serit haritasina dogru oturuyor mu? (Simulator gerekmez.)"""
import csv
import json
import math
import os
import numpy as np
import pytest
from araclar import maras as M, zincir as Z
from beyin.haritalar import KOK, osm_kaynagi, yukle
from tests.kosul import CEVIRICI, ISARET


@CEVIRICI
def test_harita_deprem_oncesi_dosyadan():
    """Ilk uretimde yanlis tarihli harita secilmisti (262 yol). Dogrusu rota kodunun 2023-02-05 dosyasi (286 yol)."""
    from beyin.haritalar import donusturucu
    ox = donusturucu()
    s, w, n, e = ox.kutu_yap(37.58, 36.93, 500)
    el = json.load(open(osm_kaynagi("maras")))["elements"]
    N = {x["id"]: x for x in el if x["type"] == "node"}
    ic = lambda i: i in N and s <= N[i]["lat"] <= n and w <= N[i]["lon"] <= e
    assert sum(x["type"] == "way" and x["tags"].get("highway") in ox.YOLLAR and any(map(ic, x["nodes"])) for x in el) == 286


@ISARET
def test_bina_sayilari_ve_kapali_yol_eslesmesi():
    B = M.binalar()
    assert len(B) == 85 and sum(b[1] == "kapat" for b in B) == 69
    oz = M.uydu_bilgisi()[3]
    assert oz["eslesen_nokta_orani"] > 0.95
    assert oz["karsiligi_olan_m"] / oz["kapali_yol_m"] > 0.95


@ISARET
def test_kapali_yollar_yikik_binaya_yakin():
    from shapely.geometry import Point
    h, k = yukle("maras"), M.uydu_bilgisi()[0]
    Y = [p for p, s, _ in M.binalar() if s == "kapat"]
    d = [min(min(q.distance(Point(z)) for q in Y) for z in h.parcalar[p].xy[i]) for p, i in k.items()]
    assert np.median(d) < 15 and np.mean(np.array(d) < 25) > 0.9


@ISARET
def test_enkaz_binadan_en_cok_9_4_m():
    from shapely.geometry import Point
    Y = [p for p, s, _ in M.binalar() if s == "kapat"]
    for e in M.enkaz():
        for z in e:
            assert min(q.distance(Point(z)) for q in Y) <= 9.4 + 0.2


@ISARET
def test_uydu_rotasi_kapali_yoldan_gecmez():
    A, B, yol, _, Y, _ = Z.ab()
    assert len(Y) == 5
    assert Z.yol_sinifi_m(yol.xy)[1] == 0


def test_enlem_boylam_geri_donusumu():
    h = yukle("maras")
    la, lo = h.enlem_boylam(0.0, 0.0)
    assert abs(la - 37.58) < 1e-6 and abs(lo - 36.93) < 1e-6
    assert np.allclose(M.metre([lo, la])[0], 0, atol=1e-3)
