"""Son olcum (K-17): ayni binalar, ortak alan, piksel boyu, gec/kal kurali, onay kilidi. Model calistirmaz."""
import geopandas as gpd
import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import box

from dr import kayma as Y
from scripts import son_olcum as S

TR = from_origin(300000, 4160000, S.PIKSEL, S.PIKSEL)


def bina(*kutular):
    """kutular: (satir0, sutun0, satir1, sutun1) piksel."""
    g = [box(*(TR * (c0, r1)), *(TR * (c1, r0))) for r0, c0, r1, c1 in kutular]
    return gpd.GeoDataFrame(geometry=g, crs="EPSG:32637")


H = bina((50, 50, 90, 90), (50, 200, 90, 240), (200, 50, 240, 90))
DOLU = np.ones((300, 300), bool)


def test_iki_tarihte_ayni_binalar_sayilir():
    a, b = np.zeros((300, 300), np.float32), np.zeros((300, 300), np.float32)
    a[30:110, 30:110] = 0.9                          # once: 1. bina
    b[30:110, 180:260] = 0.9; b[180:260, 30:110] = 0.9  # enkazli: 2. ve 3. bina
    A, B = S.bina_ortalama(a, DOLU, H, TR), S.bina_ortalama(b, DOLU, H, TR)
    assert S.ortak_say(A, B) == (1, 2, 3)
    assert list(A[0] > 0.5) == [True, False, False] and list(B[0] > 0.5) == [False, True, True]
    with pytest.raises(ValueError):
        S.ortak_say(A, S.bina_ortalama(b, DOLU, H.iloc[:2], TR))


def test_harita_kaydirilinca_bina_kimligi_degismez():
    b = np.zeros((300, 300), np.float32); b[60:140, 210:290] = 0.9  # 2. bina 30 px guneyde, 30 px doguda gorunuyor
    k = S.bina_ortalama(b, DOLU, S.kaydir(H, 30 * S.PIKSEL, 30 * S.PIKSEL), TR)
    assert list(k[0] > 0.5) == [False, True, False]


def test_ortak_alan_disi_sayilmaz():
    p = np.full((300, 300), 0.9, np.float32)
    kap = DOLU.copy(); kap[:, 220:] = False          # 2. binanin yarisi ikinci goruntude yok
    A, B = S.bina_ortalama(p, DOLU, H, TR), S.bina_ortalama(p, kap, H, TR)
    assert S.ortak_say(A, B) == S.ortak_say(B, A) == (2, 2, 2)
    disari = bina((50, 50, 90, 90), (100, 280, 140, 320))  # goruntunun kenarindan tasan bina
    assert list(S.bina_ortalama(p, DOLU, disari, TR)[1]) == [True, False]


def test_kapsama_tek_siyah_piksel_bosluk_degil():
    x = np.full((100, 100, 3), 80, np.uint8); x[5, 5] = 0; x[:, 60:] = 0
    k = S.kapsama(x)
    assert k[5, 5] and k[:, :60].all() and not k[:, 60:].any()


@pytest.mark.parametrize("px", [0.5, 0.3127, 0.25])
def test_piksel_boyu_0305e_getirilir(tmp_path, px):
    n = 200
    x = np.zeros((3, n, n), np.uint8) + 60; x[:, 50:100, 100:150] = 200
    with rasterio.open(tmp_path / "a.tif", "w", driver="GTiff", height=n, width=n, count=3, dtype="uint8",
                       crs="EPSG:32637", transform=from_origin(300000, 4160000, px, px)) as d:
        d.write(x)
    y, tr, kap, _ = S.goruntu_oku(tmp_path / "a.tif")
    assert tr.a == pytest.approx(0.305, abs=0.001) and -tr.e == pytest.approx(0.305, abs=0.001)
    assert y.shape[:2] == kap.shape == (round(n * px / 0.305),) * 2 and kap.all()
    r, c = np.nonzero(y[..., 0] > 130)               # parlak kare metre olarak ayni yerde
    X, Y_ = tr * (c.mean() + 0.5, r.mean() + 0.5)
    assert (X, Y_) == (pytest.approx(300000 + 125 * px, abs=0.35), pytest.approx(4160000 - 75 * px, abs=0.35))


@pytest.mark.parametrize("once,enkazli,sonuc", [(10, 20, True), (11, 20, False), (0, 10, True), (0, 9, False), (0, 0, False), (5, 10, True)])
def test_maras_kurali(once, enkazli, sonuc):
    assert S.maras_gecer(once, enkazli) is sonuc


@pytest.mark.parametrize("isaretli,gorunen,sonuc", [(20, 1000, True), (21, 1000, False), (0, 1000, True), (1, 50, True), (1, 49, False),
                                                    (22, 1124, True), (23, 1124, False), (0, 0, False)])
def test_adiyaman_yuzde_iki_siniri(isaretli, gorunen, sonuc):
    assert S.adiyaman_gecer(isaretli, gorunen) is sonuc


def test_tohum_ve_adim_kurali():
    iyi = ((10, 20), (20, 1000))
    assert S.tohum_gecer(*iyi)
    assert not S.tohum_gecer((11, 20), (20, 1000)) and not S.tohum_gecer((10, 20), (21, 1000))
    kotu = ((10, 20), (21, 1000))
    assert S.adim6_biter([iyi] * 3) and not S.adim6_biter([iyi, iyi, kotu]) and not S.adim6_biter([iyi] * 2)


def test_yalniz_maras_cifti_karara_girer_ve_adiyaman_tek_goruntuyle_sayilir():
    assert [c[2:4] for c in S.CIFTLER if c[4]] == [("maras_2022-07-26", "maras_2023-02-11")]
    a = (np.array([0.9, 0.9, 0.5, 0.1]), np.array([True, False, True, True]))
    assert S.tek_say(a) == (1, 3)  # esik ustu ama tamami gorunmeyen bina sayilmaz; 0,5 esigi gecmez


@pytest.mark.parametrize("ek", [[], ["--onay", "K-16"], ["--onay", "evet"]])
def test_onaysiz_calismaz(monkeypatch, ek):
    def yasak(*a, **k):
        raise AssertionError("onaysiz goruntu ya da model acildi")
    for ad in ("son", "model_yukle", "goruntu_oku", "harita"):
        monkeypatch.setattr(S, ad, yasak)
    with pytest.raises(SystemExit, match="REDDEDILDI"):
        S.main(["son"] + ek)


def test_onayla_calisir_ve_ikinci_kez_calismaz(monkeypatch, tmp_path):
    monkeypatch.setattr(S, "ROOT", tmp_path); monkeypatch.setattr(S, "son", lambda: "sonuc\n")
    S.main(["son", "--onay", "K-17"])
    assert (tmp_path / "logs/son_olcum.md").read_text() == "sonuc\n"
    with pytest.raises(SystemExit, match="zaten"):
        S.main(["son", "--onay", "K-17"])


def test_kayma_bilinen_degeri_isaretiyle_bulur():
    r = np.random.default_rng(0)
    m = np.zeros((600, 600), bool)
    for _ in range(25):
        a, b = r.integers(60, 500, 2); m[a:a + r.integers(20, 50), b:b + r.integers(20, 50)] = True
    g = np.where(np.roll(m, (12, -20), (0, 1)), 170, 90) + r.normal(0, 8, m.shape)
    x = np.repeat(np.clip(g, 1, 255).astype(np.uint8)[..., None], 3, 2)
    dy, dx, _ = Y.tepe(Y.puan_yuzeyi(x, m, S.PIKSEL)[0], S.PIKSEL)
    assert (dy, dx) == (pytest.approx(12 * S.PIKSEL, abs=0.35), pytest.approx(-20 * S.PIKSEL, abs=0.35))
