"""Gece kesif betiklerinin kucuk, internetsiz sinamalari (kare kesme, sizinti eslestirme, toplu olcum, cizim)."""
import csv

import numpy as np
import pytest

from conftest import sahte_sehir
from scripts import kontrol_sahasi, sizinti_yogun, toplu_olcum, veri_ciz


def test_birlestir_yalniz_bos_pikseli_doldurur():
    a, b = np.zeros((3, 2, 2), "uint8"), np.full((3, 2, 2), 9, "uint8")
    a[:, 0, 0] = (5, 0, 0)                      # tek bandi dolu piksel bos sayilmaz
    c = kontrol_sahasi.birlestir([a, b])
    assert tuple(c[:, 0, 0]) == (5, 0, 0) and (c[:, 1, 1] == 9).all()
    assert a[0, 1, 1] == 0                      # girdi degismez
    assert kontrol_sahasi.bos_oran(a) == 0.75 and kontrol_sahasi.bos_oran(c) == 0


def test_izgara_sapmasi():
    x0, y0 = sizinti_yogun.IZGARA_X, sizinti_yogun.IZGARA_Y
    assert sizinti_yogun.izgara_sapmasi(x0 + 256 * 1000, y0 + 256 * 16000) == pytest.approx(0, abs=1e-6)
    assert sizinti_yogun.izgara_sapmasi(x0 + 256 - 5, y0 + 3) == pytest.approx(5)
    assert sizinti_yogun.izgara_sapmasi(x0, y0 + 128) == pytest.approx(128)


def test_ortusme():
    f = sizinti_yogun.ortusme
    assert f(0, 0, 0, 0) == 1
    assert f(500, 0, 0, 0) == pytest.approx(0.5)      # karonun yarisi disarida
    assert f(500, 500, 0, 0) == pytest.approx(0.25)
    assert f(700, 0, 0, 0) == 0


def test_puanla_uyusan_aramalari_toplar():
    P = sizinti_yogun.PIKSEL
    yakin = [(10.0, 100.0, 100.0), (8.0, 100.0 + 10 / P, 100.0)]          # 10 m ara: ayni yer
    puan, oy, x, y = sizinti_yogun.puanla(yakin + [(12.0, 9000.0, 9000.0), (3.0, 100.0, 100.0)])
    assert (puan, oy) == (18.0, 2)                                       # tek guclu tepe ve zayif oy (z<4) kazanmaz
    assert 100 < x < 100 + 10 / P and y == 100
    assert sizinti_yogun.puanla([(3.0, 1.0, 1.0)])[:2] == (0.0, 0)


def test_olc_acik_ve_kapali_yol():
    G, _, _ = sahte_sehir()
    assert toplu_olcum.olc(G, 0, 1)[0] == pytest.approx(100)
    for u, v in ((0, 1), (0, 6)):
        G[u][v][0]["closed"] = True
    assert toplu_olcum.olc(G, 0, 1) is None


def test_ciftler_ayni_tohumda_ayni():
    G, _, _ = sahte_sehir()
    a = toplu_olcum.ciftler(G, 20)
    assert a == toplu_olcum.ciftler(G, 20) and all(s != t for s, t in a)


def test_yarim_kalan_cift_atilir(tmp_path):
    yol, D = tmp_path / "x.csv", toplu_olcum.DURUMLAR
    with open(yol, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(toplu_olcum.ALAN)
        for i, durumlar in ((0, D), (1, D[:3])):
            w.writerows([i, d, 1, 2, 1, 10, 0, 0, 0, 0] for d in durumlar)
    assert toplu_olcum.biten_ciftler(str(yol)) == {0}
    assert len(open(yol).readlines()) == 1 + len(D)
    assert toplu_olcum.biten_ciftler(str(tmp_path / "yok.csv")) == set()


def test_noktalar_sec_uzak_noktalar():
    x, y = np.arange(20) * 100.0, np.zeros(20)
    ix = veri_ciz.noktalar_sec(x, y, n=5, ara=500)
    s = np.sort(x[ix])
    assert 1 <= len(ix) <= 5 and (np.diff(s) >= 500).all()


def test_kumeler_her_kaynagi_bir_kez_sayar():
    z = np.array([10.0, 9.0, 8.0, 20.0, 3.0])
    x, y = np.array([0.0, 5.0, 10.0, 900.0, 0.0]), np.zeros(5)
    k = np.array(["a", "a", "b", "a", "c"])                 # "a" ayni yerde iki kez (komsu pencereler), "c" zayif
    en = sizinti_yogun.kumeler(z, x, y, k)
    assert en[0][:2] == (20.0, 1) and en[1][:2] == (18.0, 2)
