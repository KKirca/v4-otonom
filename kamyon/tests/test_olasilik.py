"""Asama 12: olasilikli rota."""
import numpy as np
import pytest
from araclar import dunya as W, uydu_yarisi as U
from beyin.olasilik import Inanc, PI


@pytest.fixture(scope="module")
def d():
    return W.uret(3, *W.ORAN["maras"])


def test_inanc_gercegi_gormez(d):
    """Ayni isaretler, bambaska gercek hasar -> ayni inanc."""
    import dataclasses
    e = dataclasses.replace(d, yikik=~d.yikik, kapali=~d.kapali)
    assert np.array_equal(W.inanc(d).P, W.inanc(e).P)
    a, b = U.servis_yap("c1_beklenen", d), U.servis_yap("c1_beklenen", e)
    A, H, _ = U.cift(d, 3)
    assert a.rota(A, H) == b.rota(A, H)


def test_gorulen_yer_guncellenir(d):
    I = W.inanc(d)
    y = next(y.no for y in I.yer if d.isaret[y.bina] == 2 and y.sinif == "kapat")
    p0, P0 = I.p()[y], I.P[I.b[y]]
    J = I.kopya()
    I.gordu(y, False)                             # acik cikti: yer 0, binanin yikik olma olasiligi duser
    assert I.p()[y] == 0 and I.P[I.b[y]] < P0
    J.gordu(y, True)                              # kapali cikti: bina kesin yikik, binanin obur yerleri riskli
    assert J.p()[y] == 1 and J.P[J.b[y]] == 1 and p0 < 1


def test_yanlis_kapatilan_yol_yeniden_acilir(d):
    """S7'nin yanlis kapattigi yerden gecilince o yer acilir."""
    s = U.servis_yap("b2_s7_yedekli", d)
    y = next(y for y in s.I.yer if y.no in s.sert and not d.kapali[y.no])
    p, i = y.nokta[0]
    s.gecti(p, len(s.h.parcalar[p].s) - 1)
    assert s.I.gor[y.no] == 0
    H = s.hedefler(*s.h.parcalar[p].xy[-1], s.h.parcalar[p].aci[-1])
    assert not any(k == i for k in s.tablo(H)[2].get(p, ()))


def test_inanc_kalibre():
    """Inancin ortalamasi, gercek yikik oranina yakin."""
    D = [W.uret(t, *W.ORAN["islahiye"]) for t in range(30)]
    P, T = np.array([W.inanc(d).P for d in D]), np.array([d.yikik for d in D])
    m = P > 0.5
    assert abs(P[m].mean() - T[m].mean()) < 0.08 and abs(P[~m].mean() - T[~m].mean()) < 0.01


def test_gercegi_bilen_hic_cikmaza_girmez(d):
    A, H, _ = U.cift(d, 3)
    r = U.surus(U.servis_yap("d_gercegi_bilen", d), d.kapali, A, H)
    assert r["vardi"] and r["cikmaz"] == 0
