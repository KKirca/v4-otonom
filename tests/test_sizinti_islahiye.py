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


def test_ebd_izgara_sapmasi_pafta_kosesinden_sayar():
    from scripts import sizinti_ebd as se
    L = se.KARO_M
    kx, ky = se.PAFTA_X + 5000 * 57, se.PAFTA_Y + 5000 * 820
    assert se.izgara_sapmasi(kx + 3.5 * L, ky - 7.5 * L) == pytest.approx(0, abs=1e-6)
    assert se.izgara_sapmasi(kx + 3.5 * L + 6, ky - 7.5 * L) == pytest.approx(6)
    # komsu paftanin ortusen seridi: onceki paftanin 20. karosu da gecerli
    assert se.izgara_sapmasi(kx + 5000 + (19.5 * L - 5000), ky - 0.5 * L) == pytest.approx(0, abs=1e-6)
    assert se.izgara_sapmasi(kx + 4 * L, ky - 7.5 * L) == pytest.approx(L / 2)


def test_ebd_karosu_bright_karosuna_degiyor_mu():
    from scripts import sizinti_ebd as se
    bright = [(0, 0, 360, 360)]
    assert se.degiyor(180, 180, bright) and se.degiyor(360 + 100, 180, bright)
    assert not se.degiyor(360 + 130, 180, bright)


def test_ebd_karolari_yalniz_resimleri_okur(tmp_path):
    import io
    import zipfile
    from PIL import Image
    from scripts import sizinti_ebd as se
    b = io.BytesIO()
    Image.new("RGB", (4, 4), (1, 2, 3)).save(b, "PNG")
    with zipfile.ZipFile(tmp_path / "e.zip", "w") as z:
        for ad in ("images/E_1_pre_disaster.png", "images/E_1_post_disaster.png", "masks/E_1_post_disaster.png"):
            z.writestr("E/" + ad, b.getvalue())
    r = se.ebd_karolari(tmp_path / "e.zip")
    assert [k[:3] for k in r] == [("ebd", "E_1", "post"), ("ebd", "E_1", "pre")] and r[0][3].shape == (4, 4, 3)
    assert len(se.ebd_karolari(tmp_path / "e.zip", turler=("post",))) == 1
