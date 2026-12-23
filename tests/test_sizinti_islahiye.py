"""Islahiye sizinti aramasinin kucuk, internetsiz sinamalari."""
import csv

import numpy as np
import pytest

from scripts import sizinti_islahiye as si


def test_alan_yalniz_islahiye_cekimlerini_alir(tmp_path):
    yol = tmp_path / "tiles.csv"
    yol.write_text("tile,catalog_id,west,south,east,north\n"
                   "a,1040010082698700,36.61,37.02,36.62,37.03\n"
                   "b,1040010083278E00,36.63,37.01,36.64,37.02\n"
                   "c,10300100E19A4400,38.0,38.0,38.1,38.1\n")
    b, g, d, k = si.alan(yol, pay=0)
    assert (b, g, d, k) == pytest.approx((36.61, 37.01, 36.64, 37.03))
    b2, g2, d2, k2 = si.alan(yol, pay=300)
    assert (g - g2) * 111320 == pytest.approx(300) and b2 < b and d2 > d and k2 > k


def test_adaylar_dosya_adini_yazar_ve_uyusan_yeri_secer(tmp_path):
    # iki karo, once/sonra; iki pencere (iki cekim). train_7 dort aramada ayni yeri gosterir, val_2 her aramada baska yeri.
    ham = np.array([[[9, 100, 100], [8, 105, 100]], [[7, 100, 104], [6, 102, 100]],
                    [[9, 0, 0], [9, 900, 0]], [[9, 0, 900], [9, 900, 900]]], float)
    yol = tmp_path / "ham.npz"
    np.savez(yol, ham=ham, cekim=["A", "B"], karo=["train_7", "train_7", "val_2", "val_2"],
             bolum=["train", "train", "validation", "validation"], tur=["pre", "post"] * 2)
    r = si.adaylar(yol)
    assert [(q["path"], q["bolum"], q["puan"], q["uyusan_arama"]) for q in r] == [
        ("train_7.png", "train", 30.0, 4), ("val_2.png", "validation", 9.0, 1)]
    assert abs(r[0]["x"] - 102) < 3


def test_yaz_alt_satirlari_sade(tmp_path):
    yol = tmp_path / "x" / "a.csv"
    si.yaz(str(yol), [{"path": "train_1.png", "puan": 3}])
    assert yol.read_bytes() == b"path,puan\ntrain_1.png,3\n"
    assert next(csv.DictReader(open(yol)))["path"] == "train_1.png"
