"""scripts/once_mozaik.py testleri: internet, veri seti ve model gerekmez."""
import numpy as np
import pytest

pytest.importorskip("cv2")
from scripts import once_mozaik as o


def sahte_saha(golge_yonu_derece, tohum=0):
    """Gri zemin, kirmizi catilar, her catinin verilen yonunde 8 m uzakta koyu golge."""
    r = np.random.default_rng(tohum)
    g = np.full((o.SAHA, o.SAHA, 3), 150, np.uint8)
    dx = int(round(8 / o.PIKSEL * np.sin(np.radians(golge_yonu_derece))))
    dy = int(round(-8 / o.PIKSEL * np.cos(np.radians(golge_yonu_derece))))
    yer = [(int(y), int(x)) for y in range(40, o.SAHA - 60, 80) for x in range(40, o.SAHA - 60, 80) if r.random() < 0.7]
    for y, x in yer:
        g[y + dy:y + dy + 20, x + dx:x + dx + 20] = 20
    for y, x in yer:
        g[y:y + 20, x:x + 20] = (200, 40, 40)
    return g


@pytest.mark.parametrize("aci", [0, 90, 250, 330])
def test_golge_yonu_bilinen_yonu_bulur(aci):
    dolu = np.ones((o.SAHA, o.SAHA), bool)
    y, alt, ust = o.golge_yonu(sahte_saha(aci), dolu, tekrar=200)
    assert abs(o.fark(y, aci)) < 12
    assert alt <= 0 <= ust


def test_beklenen_yon_tepeden_bakista_gunesin_tersi():
    assert o.beklenen_yon(130.7, 65.1, 0.0, 0.0) == pytest.approx(310.7)


def test_benzerlik_ayni_goruntude_yuksek_baska_sahada_dusuk():
    dolu = np.ones((o.SAHA, o.SAHA), bool)
    a, b = sahte_saha(330, 0), sahte_saha(330, 1)
    assert o.benzerlik(a, (a * 0.7).astype(np.uint8), dolu)[0] > 0.9
    assert o.benzerlik(a, b, dolu)[0] < 0.7


def test_mozaik_karoyu_ada_gore_dogru_yere_koyar():
    pytest.importorskip("rasterio")
    from rasterio.warp import transform
    sol, ust, crs = 316717.5, 4161730.96, "EPSG:32637"
    sat = []
    for ad, x, y in (("train_7", sol + 228, ust - 328), ("train_3", sol + 484, ust - 328)):
        lon, lat = transform(crs, "EPSG:4326", [x], [y])
        sat.append({"bolum": "train", "karo": ad, "merkez_enlem": lat[0], "merkez_boylam": lon[0]})
    renk = {"train_7": 70, "train_3": 30}
    M, dolu = o.mozaik(sat, lambda b, c, ad: np.full((512, 512, 3), renk[ad], np.uint8), sol, ust, crs)
    assert M["pre_image"][656, 456, 0] == 70 and M["pre_image"][656, 968, 0] == 30
    assert dolu.sum() == 2 * 512 * 512
