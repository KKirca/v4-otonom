"""Adim 6 (K-10): BRIGHT sehir kurali, etiket eslemesi, grup Dice kaybi ve Kahramanmaras dislama testleri."""
import csv
from pathlib import Path

import numpy as np
import pytest

from dr.bright import etiket_ve_gecerli, rol, sehir

torch = pytest.importorskip("torch")
from scripts.train_bright import bright_listeleri, dice_kaybi_grup, toplam_kayip  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def test_sehir_kurali_ornek_noktalar():
    assert sehir(36.92, 37.57) == "Kahramanmaras" and rol(36.92, 37.57) == "test"
    assert sehir(36.62, 37.02) == "Islahiye" and rol(36.62, 37.02) == "dogrulama"
    assert sehir(36.16, 36.20) == "Antakya" and rol(36.16, 36.20) == "egitim"
    assert sehir(36.25, 37.07) == "Osmaniye" and rol(36.25, 37.07) == "egitim"
    assert sehir(37.35, 37.11) == "Gaziantep" and rol(37.35, 37.11) == "egitim"
    assert sehir(38.27, 37.76) == "Adiyaman_Malatya" and rol(38.27, 37.76) == "yok"


def test_etiket_eslemesi():
    y, g = etiket_ve_gecerli(np.array([[0, 1, 2, 3]]))
    assert y.tolist() == [[0, 0, 0, 1]]
    assert g.tolist() == [[1, 1, 0, 1]]  # hasarli (2) kayipta yok sayilir


def _grup(n=8, enkazli=1, boy=64, alan=200):
    """n karoluk grup; ilk `enkazli` karoda `alan` pikselllik enkaz."""
    y = torch.zeros(n, 1, boy, boy)
    for i in range(enkazli):
        y.view(n, -1)[i, :alan] = 1
    return y


def test_19a_bos_cevap_iyi_modelden_pahali():
    # 8 karodan 1'inde enkaz: "hicbir sey bulma" cevabi iyi modelden daha cok ceza almali.
    y = _grup()
    g = torch.ones_like(y)
    hic = torch.full_like(y, -10.0)
    iyi = torch.where(y > 0, torch.tensor(8.0), torch.tensor(-8.0))
    assert dice_kaybi_grup(hic, y, g) > 0.99
    assert dice_kaybi_grup(iyi, y, g) < 0.1
    assert toplam_kayip(hic, y, g) > toplam_kayip(iyi, y, g)


def test_19a_eski_formul_bos_cevabi_odullendiriyordu():
    # Belge amacli: karo basina Dice ortalamasi bos karolarda "hicbir sey" cevabina tam puan verir (K-10 gerekcesi).
    from scripts.train_ebd import dice_kaybi
    y = _grup()
    hic = torch.full_like(y, -10.0)
    yumusak_iyi = torch.where(y > 0, torch.tensor(4.0), torch.tensor(-2.0))
    assert dice_kaybi(hic, y) < dice_kaybi(yumusak_iyi, y)


def test_gecersiz_pikseller_kaybi_etkilemez():
    y = _grup()
    g = torch.ones_like(y)
    g[1:, :, :8, :] = 0  # enkazsiz karolarin bir seridi gecersiz
    lo = torch.where(y > 0, torch.tensor(4.0), torch.tensor(-4.0))
    lo2 = lo.clone()
    lo2[g == 0] = 10.0  # gecersiz yerde ne tahmin edilirse edilsin
    assert torch.allclose(toplam_kayip(lo, y, g), toplam_kayip(lo2, y, g))


def _yaz(p, satirlar):
    alanlar = ["tile", "sehir", "rol", "post_var", "hizalama"]
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=alanlar)
        w.writeheader()
        w.writerows(satirlar)


def test_19b_kahramanmaras_egitimde_yok_sahte_tablo(tmp_path):
    p = tmp_path / "karolar.csv"
    _yaz(p, [
        {"tile": "a", "sehir": "Antakya", "rol": "egitim", "post_var": "1", "hizalama": "own"},
        {"tile": "k", "sehir": "Kahramanmaras", "rol": "test", "post_var": "1", "hizalama": "own"},
        {"tile": "i", "sehir": "Islahiye", "rol": "dogrulama", "post_var": "1", "hizalama": "neighbours"},
        {"tile": "r", "sehir": "Osmaniye", "rol": "egitim", "post_var": "1", "hizalama": "rejected"},
    ])
    egitim, dogrulama = bright_listeleri(p)
    assert [r["tile"] for r in egitim] == ["a"]
    assert [r["tile"] for r in dogrulama] == ["i"]


def test_19b_kahramanmaras_egitimde_yok_gercek_tablo():
    p = ROOT / "data/bright/karolar.csv"
    if not p.exists():
        pytest.skip("data/bright/karolar.csv yok (scripts.bright_hazirla calismamis)")
    egitim, dogrulama = bright_listeleri(p)
    assert egitim and dogrulama
    for r in egitim + dogrulama:
        assert r["sehir"] != "Kahramanmaras"
        assert not (36.85 <= float(r["west"]) <= 37.00 and 37.50 <= float(r["south"]) <= 37.65)
    assert {r["sehir"] for r in dogrulama} == {"Islahiye"}


def test_karo_olcegi_yalniz_yuzde10_ustu():
    from scripts.train_bright import karo_olcegi
    assert karo_olcegi(0.30517578125) == 1.0  # Antakya, Osmaniye, Islahiye
    assert karo_olcegi(0.3127) == 1.0  # Kahramanmaras (%2,5)
    assert abs(karo_olcegi(0.35) - 0.35 / 0.30517578125) < 1e-9  # Gaziantep (%14,7)
