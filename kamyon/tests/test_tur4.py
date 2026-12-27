"""Tur 4: Kuzey'in bes duzeltmesi (kaynak: dal kamyon-ortak, e5172b6, tests/test_sim_ortak.py). Senaryolar bizim yapiya gore yazildi."""
import functools
import json
import math
import numpy as np
import pytest
from tests.test_tur3 import _senaryo


@pytest.fixture
def harita(tmp_path):
    from ortak.harita_kur import GrafHarita
    return GrafHarita(_senaryo(), str(tmp_path))


def _beyin(h, ayar="T4", **k):
    from beyin import ayar as AY
    from beyin.karar import Beyin
    from ortak.bizim import OLCU
    a = AY.replace(getattr(AY, ayar), **k) if k else getattr(AY, ayar)
    return Beyin(h, OLCU, (90.0, 70.0, math.pi / 2), ayar=a, konum_duzelt=False)


def _goz(t, x, y, a, v=0.0):
    from beyin.arayuz import Gozlem
    return Gozlem(t, x, y, a, v, np.zeros((0, 2)))


# ---- a: "kapali" DOGRU yola yazilir (kavsagin icinde dururken ve donusten sonra)
@pytest.mark.parametrize("y_engel", [9.0, 14.0, 30.0])
@pytest.mark.parametrize("donusten_sonra", [False, True])
def test_kapali_yol_dogru_yola_yazilir(harita, y_engel, donusten_sonra):
    """Kamyon 0-1 yolundan gelip (90, 0) kavsaginda kuzeye (1-2 yoluna) donuyor; engel donuste, hemen kavsaktan sonra. Kapanan yol 1-2 olmali, geldigi 0-1 degil."""
    b = _beyin(harita)
    b.sonraki = b._ana_yol((60.0, -1.7, 0.0))
    b._yeni_rota(_goz(0.0, 60.0, -1.7, 0.0))
    b.algi._engel = np.array([(x, y) for x in np.arange(86.6, 93.5, 0.25) for y in np.arange(y_engel, y_engel + 1.1, 0.25)])
    b.algi.H = {(int(q[0] * 4), int(q[1] * 4)): [9, 0, q[0], q[1], 9] for q in b.algi._engel}
    d = np.hypot(*(b.yol.xy - (90.0, y_engel - 9.0)).T)                                  # on tampon engelden ~3 m once: 9 ve 14 m'de kamyonun ortasi kavsaktadir
    b.surucu.i = int(d.argmin())
    if donusten_sonra:
        b.iz = [(60.0 + q, -1.7, 0.0) for q in np.arange(0, 20, 0.25)]
        b.olay.append({"t": 1.0, "olay": "manevra"})
    b.catisma = b._catisma()
    x, y, a = *b.yol.xy[b.surucu.i], b.yol.aci[b.surucu.i]
    b._geri_plan = lambda g: None                                                       # yalniz bildirim sinaniyor
    b._kapali(_goz(20.0, x, y, a), 0.0)
    kapanan = {int(q.split("/")[0]) for q in b.servis.bildirimler[0]["kapanan_yol"]}
    yol = {tuple(sorted(_senaryo()["G"]["edges"][q][:2])) for q in kapanan if q < 10000}
    assert yol == {(1, 2)}


# ---- b: yarim kalan donus durdugu yerden yeniden planlanir
def test_yarim_kalan_manevra_durdugu_yerden_yeniden_planlanir(harita):
    from beyin import yol as Y
    b = _beyin(harita)
    xy = np.c_[np.arange(20.0, 40.0, 0.25), np.full(80, -1.7)]
    P = [(Y.Yol(xy, np.zeros(80), np.zeros(80), np.arange(80) * 0.25), False)]
    H = np.array([(x, y, 0.0) for x in np.arange(38.0, 44.0) for y in (-1.7, 0.0, 1.7)])
    b._manevra_basla(_goz(0.0, 20.0, -1.7, 0.0), P, H)
    b.algi._engel = np.array([(x, y) for x in np.arange(28.5, 29.6, 0.25) for y in np.arange(-3.6, -2.4, 0.25)])      # manevranin yolunu kesen, yanindan gecilebilen cisim
    for i in range(80):
        b._manevra_adim(_goz(0.05 * i, 20.5, -1.7, 0.0))
        if b.man_onarim:
            break
    assert b.durum == "MANEVRA" and b.man_onarim == 1 and b.man_H is H
    assert math.dist(b.man[0][0].xy[0], (20.5, -1.7)) < 0.05
    assert not any(o["olay"] in ("acik_yol_yok", "YOL_YOK") for o in b.olay)


def test_geri_giderken_yeniden_planlanan_yol_ileri_gitmez(harita):
    """Manevradan sonra iz tek noktadir. Kamyon onun gerisine gecip yeniden planlarsa yeni geri yolu eski noktaya DONMEMELI (Kuzey'in kosucusunda kapali_13: kamyon cizgiden koptu, carpti)."""
    from beyin import yol as Y
    b = _beyin(harita)
    b.iz = [(60.0, -1.7, 0.0)]                                                            # manevranin bittigi yer
    b.durum, b.sonraki = "GERI", None
    x = np.arange(60.0, 20.0, -0.25)
    b.yol = Y.Yol(np.c_[x, np.full(len(x), -1.7)], np.zeros(len(x)), np.zeros(len(x)), np.arange(len(x)) * 0.25)
    b.surucu.yol_ver(b.yol, np.full(len(x), 1.5), True)
    for q in np.arange(60.0, 40.0, -0.5):
        b._geri_adim(_goz(60.0 - q, float(q), -1.7, 0.0, -1.5))
    G = b._geri_izi(_goz(21.0, 40.0, -1.7, 0.0, -1.5))
    assert G[0, 0] == 40.0 and (G[:, 0] <= 40.01).all() and (np.diff(G[:, 0]) <= 0.01).all() and G[-1, 0] < 25


# ---- c: 0,2 sn komut gecikmesi (beyin/surus.py). Kod degismedi; yalniz test (OLCUTLER4.md, 2c)
def _gecikmeli_surus(gecikme, k0, lam, v, kayma=0.0, tek=False):
    """Komutu 0,2 sn sonra uygulanan kamyon, sinus virajda. -> (yana sapma rms, en cok, karsi tarafa asma)"""
    from collections import deque
    from beyin import yol as Y
    from beyin.surus import Surucu
    from ortak.bizim import OLCU
    s = np.arange(0, 110, 0.25)
    k = k0 * np.sin(2 * math.pi * s / lam)
    a = np.r_[0, np.cumsum(k[:-1] * 0.25)]
    xy = np.c_[np.r_[0, np.cumsum(np.cos(a[:-1]) * 0.25)], np.r_[0, np.cumsum(np.sin(a[:-1]) * 0.25)]]
    S, Q = Surucu(OLCU, gecikme=gecikme, ileri_bak=2.6, ileri_kat=0.6, gecikme_tek=tek), deque([0.0] * 4)
    S.yol_ver(Y.Yol(xy, a, k, s), np.full(len(s), v))
    x, y, t, d, e = 0.0, kayma, 0.0, 0.0, []
    for i in range(int(90 / v / 0.05)):
        Q.append(S.komut(_goz(i * 0.05, x, y, t, v)).direksiyon)
        d += float(np.clip(Q.popleft() - d, -0.035, 0.035))
        w = v * math.tan(d) / OLCU.dingil * 0.05
        x, y, t = x + v * math.cos(t + w / 2) * 0.05, y + v * math.sin(t + w / 2) * 0.05, t + w
        j = int(np.hypot(*(xy - (x, y)).T).argmin())
        e.append(-(x - xy[j, 0]) * math.sin(a[j]) + (y - xy[j, 1]) * math.cos(a[j]))
    e = np.array(e)
    return float(np.sqrt((e ** 2).mean())), float(np.abs(e).max()), float(-e.min())


@pytest.mark.parametrize("k0,lam,v", [(0.06, 50, 4.0), (0.09, 26, 4.0), (0.12, 40, 3.0), (0.03, 60, 6.9)])
def test_gecikmeyle_virajda_cizgide_kalir(k0, lam, v):
    assert _gecikmeli_surus(0.2, k0, lam, v)[1] < 0.20


@pytest.mark.parametrize("v", [4.0, 6.9])
def test_gecikmeyle_bir_metre_yandan_salinmadan_cizgiye_doner(v):
    assert _gecikmeli_surus(0.2, 0.0, 30, v, kayma=1.0)[2] < 0.08


def test_gecikme_ongorusu_virajda_sapmayi_kucultur():
    """Tur 4'te bilinen kusurdu (ongoru + egriligin 0,15 sn ileriden okunmasi: ayni gecikme iki kez); Tur 5'te duzeltildi (ayar gecikme_tek)."""
    assert _gecikmeli_surus(0.2, 0.09, 26, 4.0, tek=True)[0] < _gecikmeli_surus(0.0, 0.09, 26, 4.0)[0]


# ---- d: 90 sn kipirdamayan kamyon durur ve bildirir
def test_doksan_saniye_kipirdamayan_kamyon_durur_ve_bildirir(harita, tmp_path):
    f = tmp_path / "b.jsonl"
    b = _beyin(harita)
    b.servis.bildirim_yolu = str(f)
    b._adim_kor = lambda g: __import__("beyin.arayuz", fromlist=["Komut"]).Komut()       # hangi nedenle olursa olsun hep duran kamyon
    b.durum = "SUR"
    for i in range(int(89 / 0.05)):
        b.adim(_goz(i * 0.05, 10.0, -1.7, 0.0))
    assert not b.bitti
    for i in range(int(89 / 0.05), int(92 / 0.05)):
        k = b.adim(_goz(i * 0.05, 10.0, -1.7, 0.0))
    assert b.bitti and b.durum == "TAKILDI" and k.gaz == 0 and k.fren == 1.0
    assert any(o["olay"] == "ilerleyemiyor" for o in b.olay)
    L = [json.loads(q) for q in f.read_text().splitlines()]
    assert len(L) == 1 and L[0]["neden"] == "ilerleyemiyor" and L[0]["kapanan_yol"] == []
    assert not b.servis.bildirimler and not b.servis.kapali                               # hicbir yolu "kapali" yapmaz


def test_hareket_edince_sayac_sifirlanir(harita):
    b = _beyin(harita)
    b._adim_kor = lambda g: __import__("beyin.arayuz", fromlist=["Komut"]).Komut()
    b.durum = "SUR"
    for i in range(int(170 / 0.05)):
        t = i * 0.05
        b.adim(_goz(t, 10.0 + (t > 80), -1.7, 0.0, 0.5 if 80 < t < 81 else 0.0))
    assert not b.bitti


# ---- e: 3,1 m'den dar gecide girilmez
@pytest.mark.parametrize("bosluk,girer", [(2.7, False), (2.9, False), (3.5, True)])
def test_manevra_dar_gecitten_gecmez(harita, bosluk, girer):
    """Kamyon 2,5 m; pay 0,12 ile 2,9 m'ye sigar. Sinir 3,1 m."""
    from ortak.bizim import OLCU
    b = _beyin(harita)
    b.algi._engel = np.array([(x, y) for x in np.arange(45.0, 48.1, 0.2) for y in np.arange(-3.5 + bosluk, 3.7, 0.2)])
    H = np.array([(x, -1.7 + d, 0.0) for x in np.arange(56.0, 62.0) for d in (0.0, 0.8, 1.6)])
    P = b._manevra_ara((32.0, -1.7, 0.0), H)
    assert bool(P) == girer


@pytest.mark.parametrize("bosluk", [2.7, 2.9])
def test_butun_beyin_dar_gecide_girmez_kapali_der(tmp_path, monkeypatch, bosluk):
    import ortak.bizim as O
    from ortak.cekirdek import kos
    from shapely.geometry import box
    monkeypatch.setattr(O, "KLASOR", str(tmp_path))
    sn = _senaryo([(box(45.0, -3.5 + bosluk, 48.0, 4.5), 1.5, "enkaz")])
    iz = []
    r = kos(sn, functools.partial(O.Bizim, ayar="T4"), "yok", 1, kayit=iz, sure=150)
    assert not r["carpti"] and r["bildirim"] >= 1 and max(q[1] for q in iz if q[2] < 10) + 5.9 < 45.0      # on tampon gecide hic girmedi


# ---- son care kurali yok: her yol kapaliysa kamyon durur, isareti gormezden gelmez
def test_son_care_kurali_kapali(harita):
    b = _beyin(harita)
    for p in harita.parcalar:
        if not p.kavsak:
            b.servis.kapali[p.no] = [len(p.xy) // 2]                                       # uydu butun yollari kapatmis
    once = {p: list(i) for p, i in b.servis.kapali.items()}
    for i in range(40):
        b.adim(_goz(i * 0.05, 10.0, -1.7, 0.0))
    assert b.durum == "YOL_YOK" and b.servis.kapali == once


def test_hakem_dar_gecisi_sayar():
    """Kapali sayilan siranin icinden gecen kamyon 'dar_girdi' olarak yazilir."""
    from shapely.geometry import box
    from ortak.cekirdek import kos

    class Duz:
        durum, bildirim, manevra, gercek = None, [], 0, None

        def adim(self, t, dt, gnss, hiz, donme, yon, lidar):
            if t > 14:
                self.durum = "YOL_YOK"
            return (1.0 if hiz < 4 else 0.0) if t < 13 else -3.0 if hiz > 0 else 0.0, 0.0

        def ozet(self):
            return ""

        def olay_metni(self):
            return ""
    E = [(box(30, 0.2, 32, 4.5), 1.5, "enkaz"), (box(30, -4.5, 32, -2.9), 1.5, "enkaz")]      # 3,1 m delik
    for kapatan, dar in ((E, 1), ([], 0)):
        sn = _senaryo(E)
        sn["kapatan"] = [e[0].wkt for e in kapatan]
        r = kos(sn, lambda s, p: Duz(), "yok", 1)
        assert not r["carpti"] and r["yol_m"] > 30 and r["dar_girdi"] == dar


# ---- son sinavda bulunan hata: yaya icin durulurken fren 2 m/s2 ile sinirliydi (E60016-insan, carpma)
def test_yaya_icin_durulurken_tam_fren():
    from beyin import yol as Y
    from beyin.surus import Surucu
    from ortak.bizim import OLCU
    xy = np.c_[np.arange(0, 60, 0.25), np.zeros(240)]
    S = Surucu(OLCU, acil_fren=True)
    S.yol_ver(Y.Yol(xy, np.zeros(240), np.zeros(240), np.arange(240) * 0.25), np.full(240, 6.9))
    S.v_ek = 0.0
    assert S.komut(_goz(0.0, 5.0, 0.0, 0.0, 6.0)).fren == 1.0
    S.v_ek = None
    assert S.komut(_goz(0.05, 5.0, 0.0, 0.0, 6.0), 0.0).fren < 0.6                         # duran engelde rahat fren ayni kalir


@pytest.mark.parametrize("hiz_y,tetik", [(1.4, 21.0), (1.0, 18.0), (1.6, 17.0)])
def test_yola_cikan_yayaya_carpmaz(tmp_path, monkeypatch, hiz_y, tetik):
    import ortak.bizim as O
    from ortak.cekirdek import kos
    monkeypatch.setattr(O, "KLASOR", str(tmp_path))
    sn = _senaryo()
    sn["hareketli"] = [{"izler": [[0, 62.0, 4.1], [8.6 / hiz_y, 62.0, -4.5]], "r": 0.35, "yukseklik": 1.7, "tur": "insan", "tetik": tetik}]
    r = kos(sn, functools.partial(O.Bizim, ayar="T4"), "beyaz", 2, sure=60)
    assert not r["carpti"] and not r["bildirim"]


@pytest.mark.parametrize("hata", ["beyaz", "gezen"])
def test_son_sinavda_yayaya_carpilan_senaryo(hata):
    """E60016-insan: ilk son sinavda yeni surum iki konum hatasinda da carpti."""
    import os
    import ortak.bizim as O
    from ortak.cekirdek import KOK, kos, yukle
    sn = yukle(os.path.join(KOK, "senaryolar_ortak", "tur4_kuzey", "E60016-insan.json.gz"))
    r = kos(sn, functools.partial(O.Bizim, ayar="T4", tohum=60016), hata, 60016, sure=60)
    assert not r["carpti"] and r["yol_m"] > 200
