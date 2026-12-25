"""Cevirme ortalamasi ve AP (scripts/islahiye_hata.py); model calismaz."""
import numpy as np
import pytest

pytest.importorskip("rasterio")
from scripts import islahiye_hata as H


def test_sekiz_yon_her_sonucu_yerine_cevirir():
    x = np.random.default_rng(0).random((8, 8, 3))
    goruldu = []

    def f(y):
        goruldu.append(y.copy())
        return y[..., 0]  # konuma bagli: yanlis geri cevrilirse ortalama bozulur
    assert np.allclose(H.sekiz_yon(f, x), x[..., 0])
    assert len({g.tobytes() for g in goruldu}) == 8


def test_ap():
    y = np.array([True, False, True, False])
    assert H.ap(np.array([.9, .1, .8, .2]), y) == 1
    assert H.ap(np.array([.9, .8, .7, .1]), y) == pytest.approx((1 + 2 / 3) / 2)
