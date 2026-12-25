from pathlib import Path

import numpy as np
import pytest

from dr import teshis as T

ROOT = Path(__file__).resolve().parents[1]


def test_karo_sayimlari_esik_ve_kapsama():
    p = np.array([[0.05, 0.5, 0.51, 0.97]])
    etiket = np.array([[3, 3, 0, 1]], np.uint8)
    kap = np.array([[True, True, True, False]])
    s, t = T.karo_sayimlari(p, etiket, kap, esikler=np.array([0.1, 0.5]))
    assert t.tolist() == [1, 0, 0, 2]          # kapsanmayan saglam piksel sayilmaz
    assert s[3].tolist() == [1, 0]             # 0,5 esiginde "p > esik": 0,5 dahil degil
    assert s[0].tolist() == [1, 1]


def test_piksel_puan_hasarli_sayilmaz_maskeli_bina_disini_atar():
    sayim = np.zeros((4, 1), int); toplam = np.array([100, 50, 30, 10])
    sayim[3, 0] = 5; sayim[0, 0] = 20; sayim[1, 0] = 5; sayim[2, 0] = 30
    d, p, r = T.piksel_puan(sayim, toplam)
    assert p[0] == pytest.approx(5 / 30) and r[0] == pytest.approx(0.5)
    assert d[0] == pytest.approx(10 / (10 + 25 + 5))
    dm, pm, _ = T.piksel_puan(sayim, toplam, maskeli=True)
    assert pm[0] == pytest.approx(0.5) and dm[0] > d[0]


def test_binalar_cogunluk_kapsama_ve_bina_puani():
    etiket = np.zeros((6, 8), np.uint8)
    etiket[0:2, 0:2] = 3; etiket[0, 0] = 1          # bina 1: 3 enkaz + 1 saglam -> enkaz
    etiket[4:6, 0:3] = 1                            # bina 2: saglam
    etiket[0:2, 5:8] = 2                            # bina 3: hasarli
    p = np.zeros((6, 8)); p[0:2, 0:2] = 0.9; p[4:6, 0:3] = 0.6
    kap = np.ones((6, 8), bool); kap[4:6, 0:2] = False  # bina 2'nin 2/3'u kapsanmiyor
    b = T.binalar(p, etiket, kap)
    sinif = sorted(b[:, 0].tolist())
    assert sinif == [1, 2, 3]
    bina2 = b[b[:, 0] == 1][0]
    assert bina2[2] == pytest.approx(1 / 3) and bina2[1] == pytest.approx(0.6)
    yeterli = b[b[:, 2] >= T.BINA_KAPSAMA]
    o = T.bina_puan(yeterli, esikler=np.array([0.5]))
    assert o["tp"][0] == 1 and o["fp"][0] == 0 and o["hasarli_enkaz"][0] == 0


@pytest.mark.skipif(not (ROOT / "data/bright/karolar.csv").exists(), reason="karolar.csv yok")
def test_islahiye_listesi_egitimdeki_dogrulama_listesiyle_ayni():
    torch = pytest.importorskip("torch")  # noqa: F841
    from scripts.train_bright import bright_listeleri
    _, dogr = bright_listeleri(ROOT / "data/bright/karolar.csv")
    isl = T.islahiye_satirlari(ROOT / "data/bright/karolar.csv")
    assert [r["tile"] for r in isl] == [r["tile"] for r in dogr]
    assert len(isl) == 125
