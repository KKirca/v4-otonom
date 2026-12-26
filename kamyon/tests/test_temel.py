"""Asama 1: harita, karsi serit, arac modeli, lidar, carpma."""
import math
import numpy as np
import pytest
from beyin import yol as Y
from beyin.arac import AracOlcu
from beyin.arayuz import Komut
from beyin.haritalar import KLASOR, yukle
from sim_hafif.sim import HafifSim, GURULTU
from tests.kosul import CEVIRICI

A = AracOlcu()
KARE = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1.0)])


@CEVIRICI
@pytest.mark.parametrize("ad", ["turkoglu", "maras"])
def test_harita_hizasi(ad):
    from beyin.haritalar import GERCEK, donusturucu, osm_kaynagi
    ox = donusturucu()
    la, lo, yari = GERCEK[ad]
    h = yukle(ad)
    p = osm_kaynagi(ad)
    r = ox.osm_yaz(p, KLASOR + "/test_%s.osm" % ad, ox.kutu_yap(la, lo, yari))
    med, p95 = ox.hiza_olc(h.xodr, r, la, lo)
    assert med <= 2.0 and p95 <= 2.5


def test_karsi_serit_izgarada_her_yerde():
    h = yukle("izgara")
    for p in h.parcalar:
        if p.kavsak:
            continue
        i = len(p.xy) // 2
        k = h.karsi_serit(*p.xy[i], p.aci[i])
        assert k is not None
        q = h.parcalar[k[0]]
        assert math.cos(q.aci[k[1]] - p.aci[i]) < -0.95
        assert 2.5 < math.dist(q.xy[k[1]], p.xy[i]) < 4.5


def test_karsi_serit_turkoglu_orani_ve_tek_yonde_yok():
    h = yukle("turkoglu")
    var = [h.karsi_serit(*p.xy[i], p.aci[i]) is not None for p in h.parcalar if not p.kavsak for i in range(0, len(p.xy), 3)]
    assert 0.7 < np.mean(var) < 1.0


def test_donus_yaricapi_ve_direksiyon_siniri():
    s = HafifSim(A, 0, 0, 0)
    iz = []
    for i in range(1200):
        s.uygula(Komut(math.radians(80), 0.4 if s.v < 2 else 0.0, 0.0))       # 80 derece istenir, 35'te kesilir
        iz.append((s.x, s.y))
    iz = np.array(iz[600:])
    r = np.ptp(iz[:, 0]) / 2
    assert r == pytest.approx(A.dingil / math.tan(A.direksiyon), rel=0.02)     # 6,43 m


def test_komut_gecikmesi():
    s = HafifSim(A, 0, 0, 0)
    for i in range(4):
        s.uygula(Komut(0, 1, 0))
        assert s.v == 0
    s.uygula(Komut(0, 1, 0))
    assert s.v > 0


def test_lidar_mesafesi():
    s = HafifSim(A, 0, 0, 0, engeller=[KARE + (20, 0)], tohum=1)
    P = s.gozlem().lidar
    on = P[np.abs(P[:, 1]) < 0.5]
    assert abs(on[:, 0].mean() - 19.0) < 0.05 and on[:, 0].std() < 3 * GURULTU
    assert P[:, 0].min() > 18.5                                                # arka yuzu gormez
    s2 = HafifSim(A, 0, 0, 0, engeller=[KARE + (60, 0)])
    assert len(s2.gozlem().lidar) == 0                                         # 40 m menzil disi


def test_carpma_algisi():
    s = HafifSim(A, 0, 0, 0, engeller=[KARE + (12, 0)])
    for _ in range(400):
        s.uygula(Komut(0, 1, 0))
        if s.carpti:
            break
    assert s.carpti and s.x + A.on == pytest.approx(11.0, abs=0.4)
    s = HafifSim(A, 0, 0, 0, engeller=[KARE + (12, 2.6)])                      # 35 cm yanindan gecer
    for _ in range(400):
        s.uygula(Komut(0, 1, 0))
    assert not s.carpti and s.en_yakin == pytest.approx(0.35, abs=0.01)


def test_duz_yolda_sapmadan_gider():
    from araclar.kosu import kos
    from beyin.karar import Beyin
    h = yukle("izgara")
    p = max((p for p in h.parcalar if not p.kavsak), key=lambda p: p.uz if np.ptp(p.aci) < 0.01 else 0)
    a, b = 3, len(p.xy) - 4
    B = Beyin(h, A, (*p.xy[b], p.aci[b]))
    r = kos(HafifSim(A, *p.xy[a], p.aci[a]), B)
    assert r["vardi"] and r["sapma_p95_m"] < 0.15 and r["en_cok_tasma_m"] < 0


def test_yol_yuzeyi_isareti():
    h = yukle("izgara")
    p = next(p for p in h.parcalar if not p.kavsak)
    i = len(p.xy) // 2
    n = np.array([-math.sin(p.aci[i]), math.cos(p.aci[i])])
    assert h.disari(p.xy[i]) < -1 and h.disari(p.xy[i] - 4 * n) > 1.5          # sagda kaldirim, solda karsi serit
    assert h.disari(p.xy[i] + 3.3 * n) < 0


def test_u_donusu_surulemez_sayilir():
    from beyin.karar import donus_yasaklari
    h = yukle("izgara")
    y = donus_yasaklari(h, A)
    for no in y:
        assert h.parcalar[no].kavsak
    for p in h.parcalar:
        if p.kavsak and p.once and p.sonra:
            don = math.remainder(h.parcalar[p.sonra[0]].aci[0] - h.parcalar[p.once[0]].aci[-1], 2 * math.pi)
            if abs(don) > math.radians(170) and p.uz < 12:
                assert p.no in y


def test_dikdortgen_uzakligi():
    d, _, _ = Y.dikdortgen_uzaklik(np.array([A.on + 1, 0.0, -A.arka - 3]), np.array([0.0, A.genislik / 2 + 0.5, A.genislik / 2 + 4]), A)
    assert np.allclose(d, [1, 0.5, 5])
