"""Tur 3: yol basina kapanma, ortak hakem, manevra, zemin ayirma."""
import math
import numpy as np
import pytest


# ---- A: yol basina kapanma
def test_yol_parcasi_en_cok_100_m():
    from araclar import dunya as W
    Y, no = W.yerler(), W.yol_no()
    assert len(no) == len(Y) and set(no) == set(range(no.max() + 1))
    for k in range(0, no.max() + 1, 7):
        q = np.array([(y.x, y.y) for y in Y if no[y.no] == k])
        assert np.hypot(*(q.max(0) - q.min(0))) < 105


def test_yol_basina_oran_tutuyor():
    """Bina sayisi kac olursa olsun yikigi olan yolun kapanma orani pi; bina basina zarda daha fazlaydi."""
    from araclar import dunya as W
    Y, no = W.yerler(), W.yol_no()
    s, B = np.array([y.sinif == "kapat" for y in Y]), np.array([y.bina for y in Y])
    top, yol, bina = 0, 0, 0
    for t in range(40):
        a, b = W.uret(t, 0.47, 0.65, yol_pi=0.5), W.uret(t, 0.47, 0.65)
        assert (a.yikik == b.yikik).all() and (a.isaret == b.isaret).all()
        V = np.unique(no[a.yikik[B] & s])
        top += len(V)
        yol += len(np.unique(no[a.kapali & s]))
        bina += len(np.unique(no[b.kapali & s]))
        assert np.bincount(no[a.kapali]).max(initial=0) <= 1          # yol basina tek kapanma yeri
        assert not (a.kapali & ~a.yikik[B]).any()
    assert abs(yol / top - 0.5) < 0.03 and bina / top > 0.52


def test_oran_artinca_kapali_yollar_yalniz_artar():
    from araclar import dunya as W
    a, b = (W.uret(3, 0.47, 0.65, yol_pi=q).kapali for q in (0.3, 0.7))
    assert not (a & ~b).any() and b.sum() > a.sum()


def test_yol_inanci_tek_binada_eskisiyle_ayni():
    from beyin.olasilik import PI, Inanc, Yer, YolInanci
    Y = [Yer(0, 0, "kapat", [(0, 5)], 0.0, 0.0, 0.0)]
    for kapali in (False, True):
        A, B = Inanc(Y, [0.4], PI), YolInanci(Y, [0.4], [0], 0.5)
        assert A.p() == pytest.approx(B.p(), abs=1e-6)
        A.gordu(0, kapali); B.gordu(0, kapali)
        assert A.P[0] == pytest.approx(B.P[0], abs=2e-3) and A.p() == pytest.approx(B.p())


def test_yol_inanci_cok_binali_yolda_oran_asilmaz():
    from beyin.olasilik import Yer, YolInanci
    Y = [Yer(i, i, "kapat", [(0, 5 + i)], float(i), 0.0, 0.0) for i in range(4)]
    I = YolInanci(Y, [0.999] * 4, [0] * 4, 0.5)
    assert I.p().sum() == pytest.approx(0.5, abs=1e-3)                # dort yikik da olsa yol %50 kapali
    I.gordu(0, False)
    assert I.p()[0] == 0 and I.p()[1:].sum() == pytest.approx(0.375 / 0.875, abs=0.01)      # 1/4'u elendi
    k = I.kopya()
    k.gordu(1, True)
    assert list(k.p()) == [0, 1, 0, 0] and I.gor[1] == -1


# ---- B: ortak hakem
def _senaryo(engel=()):
    from shapely.geometry import LineString
    a, b, c = LineString([(0, 0), (90, 0)]), LineString([(90, 0), (90, 80)]), LineString([(0, 0), (0, 80), (90, 80)])
    yol = a.union(b).union(c).buffer(3.5).buffer(4).buffer(-4)
    N = {"0": [0.0, 0.0], "1": [90.0, 0.0], "2": [90.0, 80.0], "3": [0.0, 80.0]}
    E = []
    for u, v in ((0, 1), (1, 2), (0, 3), (3, 2)):
        L = LineString([N[str(u)], N[str(v)]])
        E += [[u, v, 7.0, L.wkt], [v, u, 7.0, LineString(L.coords[::-1]).wkt]]
    return {"ad": "T1", "tur": "surus", "harita": None, "yol_wkt": yol.wkt, "yol_alani": yol, "E": list(engel), "hareketli": [], "A": [10.0, -1.5, 0.0], "B": [[90.0, 75.0]], "B_poz": None, "cikmaz": False,
            "kapatan": [], "G": {"nodes": N, "edges": E}, "bas": 0, "hedef": 2, "yol": None}


def test_ortak_kamyon_frenle_geri_gitmez():
    from ortak.cekirdek import Arac
    k = Arac(0, 0, 0)
    for _ in range(60):
        k.adim(1.0, 0.0)
    assert 1.5 < k.v < 4
    x = k.x
    for _ in range(100):
        k.adim(-4.0 if k.v > 0 else 0.0, 0.0)
        assert k.v >= 0
    assert k.v == 0 and k.x > x


def test_cevrilen_harita_yolun_icinde_ve_u_donusu_yok(tmp_path):
    from ortak.harita_kur import GrafHarita
    h = GrafHarita(_senaryo(), str(tmp_path))
    for p in h.parcalar:
        assert h.disari(p.xy).max() < 0.5
        for q in p.sonra:
            assert math.dist(p.xy[-1], h.parcalar[q].xy[0]) < 0.6
    assert sum(not p.kavsak for p in h.parcalar) == 8 and sum(p.kavsak for p in h.parcalar) == 8


def test_bizim_beyin_ortak_hakemde_varir(tmp_path, monkeypatch):
    import functools
    import ortak.bizim as O
    from ortak.cekirdek import kos
    monkeypatch.setattr(O, "KLASOR", str(tmp_path))
    r = kos(_senaryo(), functools.partial(O.Bizim, ayar="TUR4"), "gezen", 3)
    assert r["vardi"] and not r["carpti"] and r["teker_disi"] < 0.3 and not r["bildirim"]


# ---- C: birlestirme parcalari
def test_parcalar_varsayilanda_kapali():
    from beyin.ayar import TUR1, TUR2, TUR4
    for a in (TUR1, TUR2, TUR4):
        assert not (a.manevra or a.uzamsal or a.zemin_isin or a.don_hesap or a.kapali_bekle)


def test_manevra_dar_kavsakta_geri_donusu_bulur(tmp_path):
    from beyin import manevra as M
    from ortak.bizim import OLCU
    from ortak.harita_kur import GrafHarita
    from shapely.geometry import LineString
    sn = _senaryo()
    sn["yol_alani"] = sn["yol_alani"].union(LineString([(90, 0), (90, -40)]).union(LineString([(90, 0), (130, 0)])).buffer(3.5)).buffer(4).buffer(-4)      # dort yol agzi
    sn["yol_wkt"] = sn["yol_alani"].wkt
    h = GrafHarita(sn, str(tmp_path))
    yer = M.Yer(h, OLCU, np.zeros((0, 2)), 90.0, 6.0, govde_izin=0.6)
    H = np.array([(x, -1.5 + d, 0.0) for x in np.arange(96.0, 116.0) for d in (0, 0.8, 1.6)])     # kavsagi gecmis kamyon: geri gelip doguya don
    P = M.ara((88.5, -3.0, -math.pi / 2), H, yer, sinir=20000, yanal_tol=0.6, yon_tol=math.radians(12))
    assert P and any(g for _, g in P) and any(not g for _, g in P)
    son = None
    for p, _ in P:
        if son is not None:
            assert math.dist(son, p.xy[0]) < 0.05                    # parcalar kesintisiz
        son = p.xy[-1]
        assert yer.uygun(p.xy[:, 0], p.xy[:, 1], p.aci)[1].max() < 0.1


def test_manevra_engelin_icinden_gecmez(tmp_path):
    from beyin import manevra as M
    from ortak.bizim import OLCU
    from ortak.harita_kur import GrafHarita
    h = GrafHarita(_senaryo(), str(tmp_path))
    E = np.array([(45.0, y) for y in np.arange(-4, 4.1, 0.2)])
    yer = M.Yer(h, OLCU, E, 30.0, -1.5)
    assert M.ara((30.0, -1.5, 0.0), np.array([(x, y, 0.0) for x in np.arange(53.0, 58.0) for y in (-1.5, 0.0, 1.5)]), yer, sinir=4000) is None


def test_zemin_ayirma_yokusta_yolu_engel_sanmaz():
    from beyin.zemin import zemin_ayir
    r, a = np.meshgrid(np.arange(3.0, 35.0, 0.4), np.radians(np.arange(0.25, 360, 0.5)))
    z = 0.06 * np.maximum(r - 6, 0)
    p = np.c_[(r * np.cos(a)).ravel(), (r * np.sin(a)).ravel(), z.ravel()]
    assert (p[:, 2] > 0.3).mean() > 0.4 and zemin_ayir(p).mean() < 0.001
    duvar = np.array([(20.0, y, 0.06 * 14 + q) for y in np.arange(-2, 2, 0.1) for q in (0.5, 1.0)])
    assert zemin_ayir(np.vstack([p, duvar]))[-len(duvar):].mean() > 0.95


def test_gecici_engelde_beklemek_yanlis_kapaliyi_onler(tmp_path, monkeypatch):
    import functools
    import ortak.bizim as O
    from ortak.cekirdek import kos
    monkeypatch.setattr(O, "KLASOR", str(tmp_path))
    sn = _senaryo()
    sn["hareketli"] = [{"izler": [[0, 50.0, 0.0], [9, 50.0, 0.0], [13, 50.0, 6.0]], "r": 1.1, "yukseklik": 1.5, "tur": "arac", "tetik": 20.0}]
    r = kos(sn, functools.partial(O.Bizim, ayar="C5"), "yok", 1)
    assert r["vardi"] and not r["yanlis_kapali"] and not r["carpti"]
