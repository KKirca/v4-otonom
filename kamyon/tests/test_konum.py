"""Asama 9: konum duzeltme. Ayrica: yeni ozellikler kapaliyken ilk turun sinav yolculuklari birebir ayni kalmali."""
import csv
import math
import os
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pytest
from beyin.arac import AracOlcu
from beyin.haritalar import KOK, yukle
from beyin.karar import Beyin
from beyin.konum import Konum
from sim_hafif.sim import HafifSim

A = AracOlcu()


def _eski(a):
    from araclar.sinav import tek
    r = tek((a[0], a[1], 1, False))
    return {k: str(r[k]) for k in ("vardi", "carpti", "yol_disi", "sure_sn", "yol_m", "en_yakin_m", "en_cok_tasma_m", "sapma_p95_m", "bitis", "olaylar")}


def test_ilk_tur_sinavlari_birebir_ayni():
    is_ = [("S1", 1000), ("S1", 1001), ("S2", 1000), ("S2", 1001), ("S3", 1000)]
    with ProcessPoolExecutor(5) as h:
        R = list(h.map(_eski, is_))
    for (a, t), r in zip(is_, R):
        e = next(q for q in csv.DictReader(open(os.path.join(KOK, "sonuclar", a + "_hafif.csv"), encoding="utf-8")) if q["tohum"] == str(t))
        assert r == {k: e[k] for k in r}, (a, t)


def _dur(h, dx, dy, tohum=3, n=60):
    p = next(p for p in h.parcalar if not p.kavsak and p.uz > 40)
    i = len(p.xy) // 2
    s, k = HafifSim(A, *p.xy[i], p.aci[i], tohum=tohum, kaldirim=h), Konum(h)
    from dataclasses import replace
    for _ in range(n):
        g = s.gozlem()
        d = k.duzelt(replace(g, x=g.x + dx, y=g.y + dy))
        s.t += 0.05
        s.adim_no += 1
    c, q = math.cos(g.aci), math.sin(g.aci)
    return -(d.x - g.x) * q + (d.y - g.y) * c


@pytest.mark.parametrize("dx,dy", [(0.6, 0.0), (0.0, -0.6), (-0.7, 0.7), (0.0, 0.0)])
def test_yana_kayma_dururken_bulunur(dx, dy):
    assert abs(_dur(yukle("izgara"), dx, dy)) < 0.25


def test_kaldirim_verisi_yoksa_beyin_konuma_dokunmaz():
    h = yukle("izgara")
    p = next(p for p in h.parcalar if not p.kavsak and p.uz > 40)
    s, b = HafifSim(A, *p.xy[5], p.aci[5]), Beyin(h, A, (*p.xy[-5], p.aci[-5]))
    for _ in range(20):
        g = s.gozlem()
        assert g.kenar is None
        s.uygula(b.adim(g))
    assert b.konum.kare == 0 and b.konum.poz is None


def test_konum_gercegi_gormez():
    """Duzeltici yalniz Gozlem alir; simulator ya da hakem ice aktarilmaz."""
    k = open(os.path.join(KOK, "beyin", "konum.py"), encoding="utf-8").read()
    assert "sim_" not in k and "araclar" not in k
