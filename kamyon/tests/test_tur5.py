"""Tur 5: Kuzey'in yaya denemesinden (yaya_sinavi/RAPOR.md) sonra yapilan alti duzeltme. Tohumlar 0-99; 70000-79999 Kuzey'in finaline ayrildi, burada gecmez."""
import functools
import math
import os
import numpy as np
import pytest
from tests.test_tur3 import _senaryo
from tests.test_tur4 import _beyin, _goz, harita  # noqa: F401  (fixture)


def _tara(engeller, x=0.0, tohum=1):
    """Ortak lidar: kamyon (x, 0, 0) pozunda, duz yolda."""
    from shapely.geometry import box
    import ortak.cekirdek  # noqa: F401  (sim yolunu ekler)
    from sim.dunya import Dunya, Engel
    from sim.lidar import Lidar
    return Lidar(tohum=tohum).tara(Dunya(box(-30, -4, 120, 4), [Engel(box(*k), h, "yatan") for *k, h in engeller]), x, 0.0, 0.0)


# ---- 1: hafif baglanti alcak noktalari verir
@pytest.mark.parametrize("uzak", [4, 6, 8, 10, 12])
@pytest.mark.parametrize("boy", [0.25, 0.30, 0.45])
def test_alcak_cisim_ham_lidardan_gorulur(uzak, boy):
    from ortak.bizim import alcak_noktalar
    x = 5.9 + uzak
    n = 0
    for t in range(6):
        A = alcak_noktalar(_tara([(x, -0.85, x + 0.5, 0.85, boy)], tohum=t))
        n += (np.abs(A[:, 0] - x - 0.25) < 0.6).sum() >= 3 and (np.abs(A[np.abs(A[:, 0] - x - 0.25) < 0.6, 1]) < 1.1).all()
    assert n >= 5


def test_bos_yolda_alcak_nokta_yok():
    from ortak.bizim import alcak_noktalar
    assert sum(len(alcak_noktalar(_tara([], tohum=t))) for t in range(10)) <= 3              # yalniz toz


def test_yuksek_yiginin_ustu_alcak_cisim_sanilmaz():
    """Gelistirmede bulundu (S2_3): 1,5 m'lik uzun yiginin ustundeki noktalar 20 cm'lik alcak cisim gibi cikiyordu."""
    from ortak.bizim import alcak_noktalar
    for t in range(6):
        A = alcak_noktalar(_tara([(10.0, -1.0, 15.0, 3.5, 1.5)], tohum=t))
        ic = (A[:, 0] > 10.4) & (A[:, 0] < 15.2) & (A[:, 1] > -1.0) & (A[:, 1] < 3.5)
        assert ic.sum() <= 1


@pytest.mark.parametrize("yer", [0.0, 12.0, 25.0, 40.0, 55.0])
def test_yokusta_da_alcak_cisim_gorulur_yol_gorulmez(yer):
    """Hakemin dalgali arazisi (en cok %6 yokus): tepe, cukur ve yamac."""
    from types import SimpleNamespace
    from ortak.bizim import alcak_noktalar
    from ortak.cekirdek import engebe
    for k, var in (([], False), ([(13.0, -0.85, 13.5, 0.85, 0.3)], True)):
        P = _tara(k).copy()
        P[:, 2] += engebe(1.4, SimpleNamespace(x=yer, y=yer / 2, a=0.3), P)
        A = alcak_noktalar(P)
        assert ((np.abs(A[:, 0] - 13.25) < 0.7).sum() >= 3) == var and (var or len(A) <= 4)


def test_binali_yokuslu_sokakta_yol_alcak_cisim_sanilmaz():
    """Yokuslu yanlis alarm olcumunde bulundu: sonraki halka duvara carpinca egim hesaba katilmiyordu (240 pozun 92'sinde sahte)."""
    from types import SimpleNamespace
    from ortak.bizim import alcak_noktalar
    from ortak.cekirdek import engebe
    rng, D = np.random.default_rng(1), [(-10, 6, 90, 14, 9.0), (-10, -14, 90, -6, 9.0), (24, -6, 40, 2, 9.0)]
    T, kotu, kor = [_tara(D[:2 + t % 2], tohum=t) for t in range(2)], 0, 0
    C = [_tara(D[:2 + t % 2] + [(13.0, -0.85, 13.5, 0.85, 0.25)], tohum=t) for t in range(2)]
    for i in range(60):
        k = SimpleNamespace(x=rng.uniform(0, 75), y=rng.uniform(0, 75), a=rng.uniform(0, 2 * math.pi))
        for S, cisim in ((T, False), (C, True)):
            P = S[i % 2].copy()
            P[:, 2] += engebe(1.4, k, P)
            A = alcak_noktalar(P)
            var = ((A[:, 2] >= 0.12) & (np.abs(A[:, 1]) < 5)).sum() >= 3
            kotu += var and not cisim
            kor += cisim and ((np.abs(A[:, 0] - 13.25) < 0.7) & (np.abs(A[:, 1]) < 1.1) & (A[:, 2] >= 0.12)).sum() < 3
    assert kotu == 0 and kor == 0


def test_t4_alcak_noktalari_almaz(tmp_path, monkeypatch):
    """T4'un eski sonuclari yeniden uretilebilsin: Gozlem.alcak yalniz ayar acikken dolar."""
    import ortak.bizim as O
    monkeypatch.setattr(O, "KLASOR", str(tmp_path))
    for ayar, var in (("T4", False), ("T5", True)):
        b = O.Bizim(_senaryo(), (10.0, -1.5, 0.0), ayar=ayar)
        gor = []
        b.b.adim = lambda g: gor.append(g.alcak) or __import__("beyin.arayuz", fromlist=["Komut"]).Komut()
        b.gercek = (10.0, -1.5, 0.0)
        b.adim(0.0, 0.05, (10.0, -1.5), 0.0, 0.0, 0.0, _tara([(20.0, -0.8, 20.5, 0.8, 0.25)]))
        assert (gor[0] is not None and len(gor[0]) > 0) == var


# ---- 2: tek kacirmada sayac silinmez
def _algi(h, **k):
    from beyin.algi import Algi
    from ortak.bizim import OLCU
    return Algi(h, OLCU, lidar_ileri=4.4, **k)


def _duvar(x):
    return np.c_[np.full(9, x), np.linspace(-0.8, 0.8, 9)]


def test_son_sekiz_taramanin_besi_yeter(harita):
    for say8, engel in ((False, False), (True, True)):
        A = _algi(harita, say8=say8)
        for gor in (1, 1, 1, 0, 1, 1):                                                      # 6 taramada 5 gorme, arada bir kacirma
            A.guncelle(20.0, -1.7, 0.0, _duvar(16.0) if gor else np.array([[30.0, 9.0]]))
        assert bool(len(A.engel)) == engel


def test_seyrek_gorulen_nokta_engel_olmaz(harita):
    A = _algi(harita, say8=True)
    for i in range(40):
        A.guncelle(20.0, -1.7, 0.0, _duvar(16.0) if i % 3 == 0 else np.array([[30.0, 9.0]]))      # 8'de en cok 3
    assert not len(A.engel)


def _yolda(h, ayar="T5"):
    b = _beyin(h, ayar)
    b.sonraki = b._ana_yol((20.0, -1.7, 0.0))
    b._yeni_rota(_goz(0.0, 20.0, -1.7, 0.0))
    return b


def test_tek_tuk_nokta_karsidan_gelen_arac_sanilmaz(harita):
    """CARLA'da bulundu: geciste bir-iki nokta yuzunden kamyon defalarca durdu. Arac (cok nokta) ilk taramada, seyrek cisim ucuncu taramada suphedir."""
    for P, n, var in ((np.array([[16.0, 3.0]]), 1, False), (np.c_[np.full(5, 16.0), 3.0 + 0.3 * np.arange(5)], 1, True), (np.array([[16.0, 3.0]]), 3, True)):
        A = _algi(harita, say8=True)
        for _ in range(n):
            A.guncelle(20.0, -1.7, 0.0, P)
        assert bool(len(A.suphe)) == var
    A = _algi(harita)                                                    # T4: eskisi gibi
    A.guncelle(20.0, -1.7, 0.0, np.array([[16.0, 3.0]]))
    assert len(A.suphe)


def test_yol_disindaki_eski_hareketli_iz_bekletmez(harita):
    """CARLA'da bulundu: korkuluktaki iz (yolun 0,4 m disinda) geciste 'karsidan gelen' diye bekletiyordu."""
    for y, var in ((4.35, False), (2.0, True)):                          # harita kenari 4,2 m dolayi
        b = _izli(harita, (40.0, y), (0.0, 0.0))
        b.takip.izler[0].oynadi = True
        b.algi.suphe = np.zeros((0, 2))
        b._hareketliler(_goz(0.0, 20.0, -1.7, 0.0, 3.0), None)
        assert bool(len(b.algi.suphe)) == var


def test_dogrulanmamis_nokta_yoldaysa_yavaslar(harita):
    b = _yolda(harita)
    for _ in range(3):
        b.algi.guncelle(20.0, -1.7, 0.0, _duvar(15.0))                                       # govdenin 9 m onunde, henuz engel degil
    assert not len(b.algi.engel)
    v = b._supheli_hiz(_goz(0.3, 20.0, -1.7, 0.0, 7.0))
    assert v is not None and 2.0 <= v < 7.0
    b.algi.H.clear(), b.algi.bit.clear()
    assert b._supheli_hiz(_goz(0.3, 20.0, -1.7, 0.0, 7.0)) is None


# ---- 3: yatan insan olabilir
def _yat(h, x=30.0, y=-1.7, boy=1.7, en=0.5, z=0.3, enine=True):
    """Yatan cisim butun ust yuzuyle birikmis olsun; algi bildigi noktalari verir."""
    A = _algi(h, say8=True, yatan=True)
    a, b = (en, boy) if enine else (boy, en)
    X, Yy = np.meshgrid(np.arange(-a / 2, a / 2 + .01, 0.12), np.arange(-b / 2, b / 2 + .01, 0.12))
    P = np.c_[X.ravel() + x, Yy.ravel() + y]
    for _ in range(8):
        A.guncelle(x - 12.0, y, 0.0, P - (x - 12.0, y), np.full(len(P), z))
    return A


@pytest.mark.parametrize("boy,en,z,insan", [(1.7, 0.5, 0.3, True), (1.2, 0.35, 0.25, True), (1.7, 0.5, 0.45, True), (3.5, 1.0, 0.4, False), (1.7, 0.5, 0.14, False), (1.7, 0.5, 1.2, False)])
def test_insan_boyunda_alcak_cisim(harita, boy, en, z, insan):
    A = _yat(harita, boy=boy, en=en, z=z)
    assert len(A.engel_ham) and bool(A.yatan.nokta) == insan
    assert (len(A.engel) > len(A.engel_ham)) == insan


def test_kosede_iceride_kalan_kaldirim_engel_sayilmaz(harita):
    """CARLA'da bulundu: haritanin yol kenari gercek kaldirimdan 0,8 m icerde; 12 cm'lik kaldirim 'alcak engel' ve 'insan olabilir' olmustu. Ayni yerde 25 cm'lik cisim gorulur."""
    y = next(q for q in np.arange(-3.0, -8.0, -0.05) if harita.disari(np.array([[32.0, q]]))[0] > -0.8)
    for h, var in ((0.13, False), (0.25, True)):
        A = _algi(harita, say8=True, yatan=True)
        X, Yy = np.meshgrid(np.arange(11.5, 12.6, 0.12), np.arange(-0.2, 0.21, 0.1))
        for _ in range(8):
            A.alcak_guncelle(20.0, y, 0.0, np.c_[X.ravel(), Yy.ravel(), np.full(X.size, h)])
            A.guncelle(20.0, y, 0.0, np.zeros((0, 2)))
        assert (len(A.engel_ham) > 0) == var and bool(A.yatan.nokta) == var


def test_yatan_halkasi_en_az_bir_metre(harita):
    from scipy.spatial import cKDTree
    A = _yat(harita)
    P = np.vstack(A.yatan.nokta)
    d = cKDTree(P).query(A.yatan.halka)[0]
    assert d.max() == pytest.approx(0.8, abs=0.06)      # planlayici halkaya 0,3 m'den cok yaklasmaz: bilinen noktaya 1,1 m, gercekte 0,8 m


def test_yatanin_yanindan_yavas(harita):
    b = _yolda(harita)
    assert b._yatan_hiz(_goz(0.0, 20.0, -1.7, 0.0, 5.0)) is None
    b.algi.yatan.nokta = [np.array([[27.0, 1.0]])]
    assert b._yatan_hiz(_goz(0.0, 20.0, -1.7, 0.0, 5.0)) < 2.6
    b.algi.yatan.nokta = [np.array([[25.0, 1.0]])]
    assert b._yatan_hiz(_goz(0.0, 20.0, -1.7, 0.0, 5.0)) <= 1.5


# ---- 4: son guvenlik izlenen yayayi gorur
def _izli(h, xy, v, ayar="T5"):
    from beyin.hareket import Iz
    b = _yolda(h, ayar)
    z = Iz(1, 0.0, np.array([xy, (xy[0] + 0.3, xy[1])]), 1.7)
    z.tur, z.v = "insan", np.array(v)
    b.takip.izler.append(z)
    return b


def test_kosan_yaya_icin_tam_fren(harita):
    from beyin.arayuz import Komut
    g = _goz(0.0, 20.0, -1.7, 0.0, 6.0)
    for ayar, fren in (("T5", 1.0), ("T4", 0.0)):
        assert _izli(harita, (31.0, -4.5), (0.0, 2.5), ayar)._guvenli(g, Komut(0.0, 0.3, 0.0)).fren == fren
    assert _izli(harita, (31.0, 6.0), (0.0, 2.5))._guvenli(g, Komut(0.0, 0.3, 0.0)).fren == 0.0       # uzaklasan
    assert _izli(harita, (31.0, -5.5), (2.5, 0.0))._guvenli(g, Komut(0.0, 0.3, 0.0)).fren == 0.0      # yanda, yola paralel


def test_kosan_erken_taninir(harita):
    from beyin.hareket import Iz, Takip
    from ortak.bizim import OLCU
    for hizli in (False, True):
        T = Takip(harita, OLCU, hizli=hizli)
        z = None
        for k in range(6):                                       # 0,5 sn, 2,8 m/s
            P = np.array([[30.0, -6 + 0.28 * k], [30.3, -6 + 0.28 * k]])
            z = Iz(1, 0.1 * k, P, 1.7) if z is None else z
            z.koy(0.1 * k, P, 1.7) if k else None
            z.kare += 1
            T._siniflandir(z, 0.1 * k)
        assert (z.tur == "insan" and z.v[1] > 2.0) == hizli


def test_duvar_dibinden_kosan_da_taninir(harita):
    """Insan once 2,9 m'lik duvarla birlesik gorulur, sonra kosar (gelistirmede bulundu: kosan_yetiskin, tohum 6)."""
    from beyin.hareket import Iz, Takip
    from ortak.bizim import OLCU
    T, z = Takip(harita, OLCU, hizli=True), None
    for k in range(20):
        y = -6 + 0.3 * max(0, k - 13)
        P, h = np.array([[30.0, y], [30.3, y]]), 2.9 if k < 10 else 1.7
        z = Iz(1, 0.1 * k, P, h) if z is None else z
        z.koy(0.1 * k, P, h) if k else None
        T._siniflandir(z, 0.1 * k)
    assert z.tur == "insan" and z.v[1] > 2.0


def test_korkulukta_kayan_iz_insan_sanilmaz(harita):
    """CARLA'da bulundu: yol kenarindaki 85 cm'lik korkulukta iz kamyonla birlikte kayiyor. Yola dogru donen ise insandir."""
    from beyin.hareket import Iz, Takip
    from ortak.bizim import OLCU
    kenar = float(-np.interp(0, *zip(*sorted((float(harita.disari(np.array([[30.0, y]]))[0]), y) for y in np.arange(-8, -1, 0.1)))))
    for yola, insan in ((False, False), (True, True)):
        T, z = Takip(harita, OLCU, hizli=True), None
        for k in range(14):
            P = np.array([[30.0 + (0 if yola else 0.4 * k), -kenar - 0.9 + (0.2 * k if yola else 0.0)]])
            P = np.vstack([P, P + (0.3, 0.0)])
            z = Iz(1, 0.1 * k, P, 0.85) if z is None else z
            z.koy(0.1 * k, P, 0.85) if k else None
            T._siniflandir(z, 0.1 * k)
        assert (z.har >= 3) == insan


# ---- 5: gorusu kapatan yuksek enkaz
def test_yuksek_enkazin_yanindan_yavas(harita):
    from beyin.karar import V_GEC
    for h, yavas in ((1.8, True), (0.9, False)):
        b = _yolda(harita)
        P = np.c_[np.repeat(12.0 + np.arange(4) * 0.3, 6), np.tile(3.2 + np.arange(6) * 0.3, 4)]
        for _ in range(8):
            b.algi.guncelle(20.0, -1.7, 0.0, P, np.full(len(P), h))
        v = b._gorus_hiz(_goz(0.0, 20.0, -1.7, 0.0, 7.0))
        assert (v is not None and V_GEC <= v < 5.0) == yavas


# ---- her parca ayri anahtarla acilir
PARCA = ("alcak_hafif", "say8", "yatan", "guvenli_yaya", "kapali_gorus", "gecikme_tek")


def test_t4_te_hepsi_kapali_t5_te_hepsi_acik():
    from dataclasses import fields
    from beyin import ayar as AY
    assert not any(getattr(AY.T4, p) for p in PARCA) and all(getattr(AY.T5, p) for p in PARCA)
    assert {f.name for f in fields(AY.T4) if getattr(AY.T4, f.name) != getattr(AY.T5, f.name)} == set(PARCA)


@pytest.mark.parametrize("parca", PARCA)
def test_parca_tek_basina_calisir(harita, parca):
    b = _beyin(harita, "T4", **{parca: True})
    P = np.c_[np.repeat(12.0 + np.arange(4) * 0.3, 6), np.tile(2.6 + np.arange(6) * 0.3, 4)]
    for i in range(24):
        g = _goz(i * 0.05, 20.0, -1.7, 0.0, 5.0)
        g.lidar, g.yukseklik, g.alcak = (P, np.full(len(P), 1.8), np.array([[15.0, 0.1 * k, 0.25] for k in range(8)])) if i % 2 == 0 else (None, None, None)
        k = b.adim(g)
    assert k is not None and b.durum in ("SUR", "GEC", "BAK")
    assert (len(b.algi.perde()) > 0) == (parca == "kapali_gorus" or parca == "yatan")


def test_son_guvenlik_duran_cisme_kendisi_fren_yapmaz(harita):
    """CARLA'da bulundu: kosede kaldirimdaki 1 m'lik cisim 'duran insan' sayilip gereksiz fren yaptiriyordu. Duran insan icin Takip.sinir hizi sifira indirir."""
    from beyin.arayuz import Komut
    b = _izli(harita, (31.0, -1.7), (0.0, 0.0))
    assert b._guvenli(_goz(0.0, 20.0, -1.7, 0.0, 6.0), Komut(0.0, 0.3, 0.0)).fren == 0.0
    b.takip.izler[0].kare = 9
    v, ne, uz = b.takip.sinir(b.yol, b.surucu.i, 6.0, 0.0)
    assert ne and v < 4.0 and uz < 6.0