"""Temiz egitim olcutu: secim yalniz secim sahnesine bakar; eski rapordaki 0,334 yeniden uretilir."""
from pathlib import Path

import numpy as np
import pytest

from dr import teshis as T
from scripts import temiz_olc as t

ROOT = Path(__file__).resolve().parents[1]


def test_secim_diger_sahnelere_bakmaz():
    E = len(T.ESIKLER); sahne = np.array(["a", "b", "c"])
    s = np.zeros((4, 3, 4, E), int); top = np.tile([900, 0, 0, 100], (3, 1))
    s[1, :, 3, 4] = 50                 # ms_0 her sahnede orta
    s[2, 0, 3, 7] = 100                # ms_3 yalniz a'da kusursuz
    o = (s, top, np.zeros((0, 4)), np.zeros((4, 0)), np.zeros(0, int))
    k = t.sahne_disi(o, sahne, [1, 2, 3])
    assert (k[0]["v"], k[0]["dice"]) == ("ms_3", 0.0)  # a'da secilen, b ve c'de olculur
    assert k[1]["v"] == k[2]["v"] == "ms_0" and k[1]["dice"] == pytest.approx(2 * 100 / 300)


@pytest.mark.skipif(not (ROOT / "outputs/bina_maske/olcum.npz").exists() or not (t.DIS / "data/interim/tile_to_maxar_post_adim6.csv").exists(),
                    reason="Islahiye olcumu yok")
def test_eski_rapordaki_post_best_0334():
    d = np.load(ROOT / "outputs/bina_maske/olcum.npz")
    k = t.sahne_disi(t.yukle_olcum("post_best"), d["sahne"], [1, 2, 3])
    assert np.mean([x["dice"] for x in k]) == pytest.approx(0.334, abs=0.0006)
    assert sorted(round(x["dice"], 3) for x in k) == [0.312, 0.335, 0.355]
