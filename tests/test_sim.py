"""Kamyon simulasyonu (sim/). Internetsiz, CARLA'siz, kisa."""
import networkx as nx
import numpy as np
import pytest
from shapely.geometry import LineString, Polygon, box

from sim import algi, kontrol, kosu, planla, rota, sehir, senaryo
from sim.arac import KAMYON, Arac, kose
from sim.dunya import Dunya, Engel, Hareketli
from sim.lidar import Lidar, LidarAyar
from sim.referans import Alan, yumusat

TEMIZ = LidarAyar(gurultu=0.0, kayip=0.0, toz=0.0)


def _sokak(boy=80.0, w=7.0):
    return LineString([(0, 0), (boy, 0)]).buffer(w / 2, cap_style="round")


def test_arac_donus_yaricapi_ve_fren():
    a = Arac(0, 0, 0, 1.0)
    for _ in range(400):
        a.adim(0.05, 0.0, np.radians(40))
    assert abs(a.donme / a.v) == pytest.approx(KAMYON.maks_egrilik, rel=0.01)
    a = Arac(0, 0, 0, 8.0)
    for _ in range(100):
        a.adim(0.05, -5.0 if a.v > 0 else 0.0, 0.0)
    assert a.v == 0.0 and 6.0 < a.x < 10.0


def test_lidar_yuzey_ve_alcak_engelin_arkasi():
    d = Dunya(_sokak(), [Engel(box(20, -1, 22, 1), 0.6)])
    p = Lidar(TEMIZ).tara(d, 0, 0, 0)
    y = p[p[:, 2] > 0.05]
    assert len(y) and (y[:, 0] > 19.95).all() and (y[:, 0] < 22.05).all()      # sahte nokta yok
    assert (p[:, 2] > -0.01).all() and y[:, 2].max() <= 0.61


def test_lidar_etiket_vermez():
    p = Lidar(TEMIZ).tara(Dunya(_sokak(), [Engel(box(20, -1, 22, 1), 2.0, "enkaz")]), 0, 0, 0)
    assert p.shape[1] == 3 and p.dtype == float


def test_zemin_ayirma_yokusta():
    p = Lidar(TEMIZ).tara(Dunya(_sokak(), [Engel(box(20, -1, 22, 1), 1.5)]), 0, 0, 0)
    q = p.copy(); q[:, 2] += 0.05 * np.maximum(np.hypot(q[:, 0], q[:, 1]) - 6, 0)
    engel, _ = algi.zemin_ayir(q)
    assert (p[engel, 2] > 0.2).all() and engel.sum() > 20


def test_harita_engeli_yerinde_gosterir_ve_giden_silinir():
    L, h = Lidar(TEMIZ), algi.EngelHaritasi()
    dolu, bos = Dunya(_sokak(), [Engel(box(12, -1, 13, 1), 1.0)]), Dunya(_sokak())
    for _ in range(5):
        h.guncelle(L.tara(dolu, 0, 0, 0), 0, 0, 0)
    assert h.uzaklik_oku(np.array([12.1]), np.array([0.0]))[0] < 0.2
    assert h.uzaklik_oku(np.array([10.0]), np.array([0.0]))[0] == pytest.approx(1.95, abs=0.25)
    for _ in range(30):
        h.guncelle(L.tara(bos, 0, 0, 0), 0, 0, 0)
    assert h.uzaklik_oku(np.array([12.1]), np.array([0.0]))[0] > 1.0


@pytest.mark.parametrize("aci", [60, 90, 110])
def test_referans_kamyona_uygun(aci):
    a = np.radians(aci); c = [(0, 0), (50, 0), (50 + 50 * np.cos(a), 50 * np.sin(a))]
    alan = Alan(LineString(c).buffer(3.4).buffer(4).buffer(-4))
    r, b = yumusat(c, alan)
    assert b["egrilik"] <= KAMYON.maks_egrilik and b["kenar"] >= 0


@pytest.mark.parametrize("isaret", [1, -1])
def test_izleyici_ileri_ve_geri_yaklasir(isaret):
    x = np.arange(0, 60, 0.5) * isaret
    y = planla.YolParcasi(x, 0 * x, 0 * x, 0 * x, isaret)
    a, s, = Arac(0, 0.8, 0, 2.0 * isaret), 0.0
    for _ in range(400):
        d, s = kontrol.uzamsal((a.x, a.y, a.yon, a.v), y, s, a.direksiyon, isaret)
        a.adim(0.05, 0.0, d)
    assert abs(a.y) < 0.05


def _anlik(engeller):
    alan, L, h = Alan(_sokak(100)), Lidar(tohum=1), algi.EngelHaritasi()
    d = Dunya(_sokak(100), engeller)
    for _ in range(6):
        h.guncelle(L.tara(d, 10, 0, 0), 10, 0, 0)
    r, b = yumusat([(0, 0), (100, 0)], alan); r.kenar = b["kenar_dizi"]
    return r, h, alan


def test_kafes_boslugu_bulur_kapaliyi_bulmaz():
    r, h, alan = _anlik([Engel(box(32, -4.5, 34, 0.0), 1.0)])           # 3,5 m bosluk
    _, serbest, tam = planla.kafes(r, 10, 0, 0, 0, h, alan)
    assert serbest >= tam - 0.6
    r, h, alan = _anlik([Engel(box(32, -4.5, 34, 1.5), 1.0)])           # 2,0 m bosluk
    _, serbest, tam = planla.kafes(r, 10, 0, 0, 0, h, alan)
    assert serbest < 18
    assert planla.hibrit((10, 0, 0), [(45, 0, 0)], h, alan, bolge=38, sinir=8000) is None
    assert 1.5 < planla.en_genis_bosluk(r, 32, h, alan) < 2.3


def _dort_yol():
    G = nx.MultiDiGraph()
    for n, (x, y) in enumerate([(0, 0), (60, 0), (120, 0), (60, 60), (120, 60)]):
        G.add_node(n, x=float(x), y=float(y))
    for u, v in ((0, 1), (1, 2), (1, 3), (3, 4), (4, 2)):
        sehir.kenar_ekle(G, u, v)
    return G


def test_rota_dr_maliyetiyle_ayni_ve_kapali_yoldan_kacar():
    G = _dort_yol()
    assert rota.kamyon_rotasi(G, 0, 2) == ([0, 1, 2], pytest.approx(120))
    assert rota.yolu_kapat(G, 1, 2, 0) == 2
    assert rota.kamyon_rotasi(G, 0, 2)[0] == [0, 1, 3, 4, 2]
    assert rota.kamyon_rotasi(G, 1, 2, gelen=2)[0] == [1, 3, 4, 2]
    rota.yolu_kapat(G, 3, 4, 0)
    assert rota.kamyon_rotasi(G, 0, 2) == (None, None)


def test_rota_donulemeyen_keskin_kose():
    G = nx.MultiDiGraph()
    for n, (x, y) in enumerate([(0, 0), (60, 0), (5, 12)]):
        G.add_node(n, x=float(x), y=float(y))
    sehir.kenar_ekle(G, 0, 1); sehir.kenar_ekle(G, 1, 2)
    assert rota.kamyon_rotasi(G, 0, 2) == (None, None)
    assert rota.kamyon_rotasi(G, 0, 2, maks_donus=180)[0] == [0, 1, 2]


def test_hakem_carpismayi_ve_yoldan_cikmayi_gorur():
    d = Dunya(_sokak(), [Engel(box(20, -1, 21, 1), 1.0), Engel(box(40, -1, 41, 1), 0.1)], [Hareketli([(0, 60, 0), (10, 60, 0)])])
    assert d.carpisma(15, 0, 0, 0) == "enkaz" and d.carpisma(5, 0, 0, 0) is None
    assert d.carpisma(38, 0, 0, 0) is None and d.carpisma(56, 0, 0, 0) == "insan"      # 10 cm moloz engel degil
    assert d.yoldan_cikma(10, 0, 0) == 0 and d.yoldan_cikma(10, 3.0, 0) == pytest.approx(0.55, abs=0.02)


def test_sinav_kurali():
    s = senaryo.kapali(1, "tek")
    r = {"carpisma": None, "yol_disi": 0.0, "bildirimler": [], "vardi": True, "durum": "VARDI"}
    assert not senaryo.degerlendir(s, r)["gecti"]
    u, v = tuple(next(iter(s.kapali)))
    assert senaryo.degerlendir(s, {**r, "bildirimler": [{"u": v, "v": u}]})["gecti"]
    assert not senaryo.degerlendir(s, {**r, "bildirimler": [{"u": v, "v": u}, {"u": -1, "v": -2}]})["gecti"]


@pytest.mark.parametrize("engel,bildirim", [(None, 0), (box(28, -4.5, 30, -0.3), 0), (box(76, -4.5, 78, 4.5), 1)])
def test_uctan_uca_kisa(engel, bildirim):
    """Bos yol, yanindan gecilen enkaz, kapali yol + yeni rota."""
    G = _dort_yol(); alan = sehir.yol_alani(G)
    d = Dunya(alan, [Engel(engel, 1.2)] if engel else [])
    r = kosu.kos(G, d, 0, 2, kosu.bas_poz(G, [0, 1, 2]), yol=[0, 1, 2], sure=250)
    assert r["vardi"], r["olaylar"]
    assert len(r["bildirimler"]) == bildirim and r["yol_disi"] < 0.3
    if bildirim:
        assert {r["bildirimler"][0]["u"], r["bildirimler"][0]["v"]} == {1, 2}
        assert not G[1][2][0].get("closed")            # surucu kendi kopyasinda calisir


def test_surus_kodu_hazir_surucu_kullanmaz():
    import pathlib
    import re
    for p in pathlib.Path(__file__).parent.parent.joinpath("sim").glob("*.py"):
        t = p.read_text()
        assert not re.search(r"^\s*(from|import)\s+(agents|autoware|nav2|rclpy)|set_autopilot|get_trafficmanager|semantic_segmentation|ray_cast_semantic", t, re.M), p


# --- Kahramanmaras ve CARLA'dan sonra eklenen davranislar ------------------------------------------------------------
def test_son_care_yalniz_model_isaretini_acar():
    import networkx as nx

    from sim import rota
    G = nx.MultiDiGraph()
    for i, n in enumerate(("model", "kamyon", "fay")):
        G.add_edge(i, i + 1, length=10.0, closed=True, neden=n)
    assert rota.isaretleri_ac(G, 500.0) == 1
    assert G[0][1][0]["closed"] is False and G[0][1][0]["delay"] == 500.0
    assert G[1][2][0]["closed"] and G[2][3][0]["closed"]
    assert rota.isaretleri_ac(G) == 0


def test_genis_yolda_daha_uzaga_kacis_denenir():
    from shapely.geometry import box

    from sim import planla
    from sim.arac import KAMYON
    from sim.referans import Alan, yumusat
    cizgi = np.array([[0.0, 0.0], [60.0, 0.0]])
    for yari, en_cok in ((3.5, 3.0), (9.0, 6.0)):
        alan = Alan(box(-5, -yari, 65, yari))
        ref, _ = yumusat(cizgi, alan)
        h, _ = planla._yanal_hedefler(ref, np.arange(0, 30, 0.5), alan, KAMYON)
        assert abs(h).max() >= en_cok - 0.01 and (yari > 4 or abs(h).max() <= 3.0 + 1e-6)


def test_iki_lidar_noktasi_kaynagiyla_verilebilir():
    from sim.algi import EngelHaritasi
    p = np.column_stack([np.full(40, 12.0), np.linspace(-1, 1, 40), np.linspace(0.5, 1.5, 40)])
    zemin = np.column_stack([np.linspace(7, 11, 40), np.zeros(40), np.zeros(40)])
    n = np.vstack([p, zemin])
    a, b = EngelHaritasi(), EngelHaritasi()
    a.guncelle(n, 0, 0, 0); b.guncelle((n, np.tile([a.li, 0.0], (len(n), 1))), 0, 0, 0)
    assert np.array_equal(a.L, b.L) and (a.L > 0).any()
