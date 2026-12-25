"""Adim 6 temiz egitim (K-12) testleri: internet ve GPU gerekmez."""
import csv
import inspect
from pathlib import Path

import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("cv2")
pytest.importorskip("segmentation_models_pytorch")
from dr import temiz_model  # noqa: E402
from scripts import train_temiz as t  # noqa: E402
from scripts.train_bright import toplam_kayip  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ALAN = ["tile", "sehir", "rol", "post_var", "hizalama", "res_x"]


def _csv(yol, satirlar):
    with open(yol, "w", newline="") as f:
        w = csv.DictWriter(f, ALAN); w.writeheader()
        for i, (s, r) in enumerate(satirlar):
            w.writerow(dict(tile="t%d" % i, sehir=s, rol=r, post_var="1", hizalama="own", res_x="0.3052"))
    return yol


def test_yalniz_uc_egitim_sehri(tmp_path):
    hepsi = [("Antakya", "egitim"), ("Osmaniye", "egitim"), ("Gaziantep", "egitim"), ("Islahiye", "dogrulama"),
             ("Kahramanmaras", "test"), ("Adiyaman_Malatya", "yok")]
    assert {r["sehir"] for r in t.bright_egitim(_csv(tmp_path / "a.csv", hepsi))} == t.EGITIM_SEHIRLERI
    for kotu in ("Kahramanmaras", "Adiyaman_Malatya", "Islahiye"):  # rolu yanlis yazilsa bile durur
        with pytest.raises(RuntimeError):
            t.bright_egitim(_csv(tmp_path / "b.csv", [(kotu, "egitim")]))


def test_gercek_listede_yasak_yer_yok():
    yol = ROOT / "data/bright/karolar.csv"
    if not yol.exists():
        pytest.skip("BRIGHT listesi yok")
    from dr.bright import sehir
    e = t.bright_egitim(yol)
    assert len(e) == 489 and {r["sehir"] for r in e} == t.EGITIM_SEHIRLERI
    assert {sehir(float(r["west"]), float(r["south"])) for r in e} == t.EGITIM_SEHIRLERI  # etikete degil konuma bak


@pytest.mark.parametrize("ad", ["kate_cd_12.png", "x/EARTHQUAKE-TURKEY_013579_post_disaster.png", "ebd_7.png",
                                "maras/kahramanmaras_1.tif", "adiyaman_2023.tif", "islahiye_3.tif"])
def test_denetle_yasak_adlari_yakalar(ad):
    with pytest.raises(RuntimeError):
        t.denetle([ad])


def test_denetle_xbd_adlarina_izin_verir():
    t.denetle(["palu-tsunami_00000001_post_disaster.png", "turkey-earthquake_00000123"])


def test_kate_ebd_ve_eski_agirlik_kullanilmiyor():
    k = inspect.getsource(t) + inspect.getsource(temiz_model)
    for y in ("kate_yukle(", "ebd_yukle(", "ebd_ids(", "load_from_disk", "--baslangic", "bright_post_seed"):
        assert y not in k
    assert "torch.load" in k and k.count("torch.load(") == 2  # yalniz devam dosyasi ve yukle()
    with pytest.raises(ValueError):
        temiz_model.TemizModel("checkpoints/post_best.pth")


def test_kayip_bina_disinda_sifir():
    e = np.zeros((64, 64), np.uint8); e[20:30, 20:30] = 3; e[45:55, 45:55] = 2
    y, g = t.y_ve_gecerli(e, 3, [2], 0.305)
    assert y.sum() == 100 and g[25, 12] == 1 and g[25, 9] == 0  # 3 m = 10 piksel
    assert g[45:55, 45:55].sum() == 0  # yok sayilan sinif
    Y, G = (torch.from_numpy(a)[None, None].float() for a in (y, g))
    lo = torch.zeros(1, 1, 64, 64)
    lo2 = torch.where(G > 0, lo, torch.full_like(lo, 9.0)).requires_grad_()
    assert torch.isclose(toplam_kayip(lo, Y, G), toplam_kayip(lo2, Y, G))
    toplam_kayip(lo2, Y, G).backward()
    assert lo2.grad[G == 0].abs().max() == 0 and lo2.grad[G > 0].abs().max() > 0


def test_xbd_az_ve_cok_hasarli_yok_sayilir():
    y, g = t.y_ve_gecerli(np.array([[1, 2, 3, 4]], np.uint8), 4, [2, 3], 0.46)
    assert y.tolist() == [[0, 0, 0, 1]] and g.tolist() == [[1, 0, 0, 1]]


class _Havuz:
    def __init__(self, ad, agirlik, enkaz):
        self.ad, self.agirlik, self.n, self.pozitif = ad, agirlik, 4, np.arange(4)
        e = np.ones((700, 700), np.uint8); e[300:340, 300:340] = enkaz
        self.k = (np.full((700, 700, 3), 90, np.uint8), *t.y_ve_gecerli(e, 3, [2], 0.305), 0.4)

    def oku(self, j):
        return self.k


def test_grupta_en_az_uc_enkazli_ve_tekrarlanabilir():
    h = [_Havuz("a", 0.55, 3), _Havuz("b", 0.45, 3)]
    a, b = (list(t.gruplar(h, 1, 2, 3, "cpu", isci=2)) for _ in range(2))
    for p, q in zip(a, b):
        assert p[3] >= 3 and p[0].shape == (8, 3, 512, 512) and torch.equal(p[0], q[0]) and torch.equal(p[1], q[1])


def test_piksel_boyu_koselerden_olculur():
    # 0,5 m piksel; ekvatorda 1 derece boylam 111320 m, enlem 110900 m
    q = [(0, 0), (400, 0), (400, 400), (0, 400), (0, 0)]
    p = [(x * 0.5 / 111320, -y * 0.5 / 110900) for x, y in q]
    wkt = lambda k: "POLYGON ((" + ", ".join("%.9f %.9f" % c for c in k) + "))"
    f = lambda k: {"wkt": wkt(k), "properties": {"uid": "u"}}
    d = {"features": {"lng_lat": [f(p), f(p)], "xy": [f(q), f(q)]}}
    assert t.xbd_piksel([d]) == pytest.approx(0.5, abs=0.002)


def test_kirpma_hedef_piksele_getirir():
    x, y, g, _ = _Havuz("a", 1, 3).k
    a, b = t.kirp(x, y, g, 0.61, np.random.default_rng(0), True)
    assert a.shape == (512, 512, 3) and b.shape == (2, 512, 512) and b[0].any()
    assert b[0].sum() == pytest.approx(1600 * 4, rel=0.1)  # 0,61 -> 0,305 m: alan 4 kat


def test_pencere_secimi_ortadaki_epoch():
    assert t.pencere_sec([0.1, 0.9, 0.1, 0.5, 0.6, 0.5])[0] == 5  # tek tepe degil, uclu ortalama
    assert t.pencere_sec([0.1, 0.2]) == (None, -1.0)


def test_cikti_adi_ve_uzerine_yazmama(tmp_path):
    with pytest.raises(SystemExit):
        t.cikti_denetle(tmp_path / "post_best.pth")
    v = tmp_path / "temiz_seed1.pth"; t.cikti_denetle(v); v.write_bytes(b"x")
    with pytest.raises(SystemExit):
        t.cikti_denetle(v)
