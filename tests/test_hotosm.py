"""HOTOSM karo hazirligi testleri (internetsiz)."""
import numpy as np
import pandas as pd
import pytest

pytest.importorskip("cv2")
from rasterio.transform import from_origin
from shapely.geometry import box

from scripts import hotosm_hazirla as h
from scripts.hotosm_sec import aydinlat, bulut, sec


def test_etiket_enkaz_bilinmiyor_ve_uzak_zemin():
    tr = from_origin(0, 100, 1, 1)
    e, b = h.etiketle([box(10, 80, 20, 90)], [box(60, 40, 70, 50)], tr, boy=100)
    assert e[15, 15] == 1 and e[55, 65] == 255 and b[55, 65] == 1  # isaretsiz bina bilinmiyor
    assert e[15, 25] == 255 and e[15, 28] == 255 and e[15, 32] == 0  # 10 m icinde bilinmiyor, disinda zemin
    assert not b[15, 15]


def test_yalniz_izinli_uc_sehir():
    assert set(h.SEHIRLER) == {"Nurdagi", "Kirikhan", "Elbistan"}
    yasak = {"Kahramanmaras": (36.93, 37.58), "Islahiye": (36.63, 37.02), "Adiyaman": (38.27, 37.76), "Malatya": (38.31, 38.35)}
    for x, y in yasak.values():
        assert not any(w <= x <= e and s <= y <= n for w, s, e, n in h.SEHIRLER.values())


def test_kayma_bilinen_kaymayi_bulur():
    m = np.zeros((256, 256), np.uint8); m[100:130, 90:140] = 1; m[180:200, 30:60] = 1
    dy, dx, z, _ = h.kayma(m, np.roll(m, (5, -8), (0, 1)) * 100.0, ara=20)
    assert (dy, dx) == (5, -8) and z > 2  # genis sekillerde tepe yayvan


def test_sec_egik_ve_guvenilmez_cekimi_atar():
    s = dict(dolu=1.0, bina_dy=5, bina_dx=16, bina_z=6.0)
    d = pd.DataFrame([dict(karo="n_1_1_A", catalog_id="A", aci=21, **s), dict(karo="n_1_2_A", catalog_id="A", aci=21, **s),
                      dict(karo="n_1_3_A", catalog_id="A", aci=21, **{**s, "bina_dx": -20}),
                      dict(karo="n_1_4_A", catalog_id="A", aci=21, **{**s, "bina_z": 2.0}),
                      dict(karo="n_1_1_B", catalog_id="B", aci=30.2, **s), dict(karo="n_1_1_C", catalog_id="C", aci=6, **s)])
    assert set(sec(d)[1].karo) == {"n_1_1_C", "n_1_2_A"}


def test_bulut_genis_alani_isaretler_catiyi_isaretlemez():
    x = np.random.default_rng(0).integers(20, 90, (600, 600, 3)).astype(np.uint8)
    x[50:90, 50:90] = 230; x[300:600, 300:600] = 200
    b = bulut(x)
    assert b[450, 450] and not b[70, 70]


def test_aydinlat_yalniz_acar():
    x = np.full((10, 10, 3), 100, np.uint8)
    assert aydinlat(x, np.ones((10, 10), bool))[0].max() == pytest.approx(235, abs=1)
    assert aydinlat(np.full((10, 10, 3), 250, np.uint8), np.ones((10, 10), bool))[1] == 1.0
