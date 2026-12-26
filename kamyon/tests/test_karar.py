"""Asama 2-4: karar koruma testleri."""
import ast
import json
import math
import os
import numpy as np
import pytest
from araclar.kosu import kos
from araclar.senaryo import engel_yap, senaryo, yol_araligi
from beyin.algi import Algi, ESIK
from beyin.arac import AracOlcu
from beyin.arayuz import Gozlem
from beyin.haritalar import KOK, yukle
from beyin.karar import Beyin, donus_yasaklari
from beyin.rota import RotaServisi
from sim_hafif.sim import HafifSim

A = AracOlcu()


def duz(h, en_az=60):
    """Izgarada uzun duz bir serit parcasi."""
    return next(p for p in h.parcalar if not p.kavsak and p.uz > en_az and np.ptp(p.aci) < 0.01)


# ---- beyin engelin gercek yerini goremez ----
def test_beyin_simulatoru_ve_senaryoyu_ice_aktarmaz():
    for ad in os.listdir(os.path.join(KOK, "beyin")):
        if not ad.endswith(".py"):
            continue
        for d in ast.walk(ast.parse(open(os.path.join(KOK, "beyin", ad), encoding="utf-8").read())):
            m = [a.name for a in d.names] if isinstance(d, ast.Import) else [d.module or ""] if isinstance(d, ast.ImportFrom) else []
            assert not any(q.split(".")[0] in ("sim_hafif", "sim_carla", "araclar", "sonuclar") for q in m), (ad, m)


def test_gozlemde_yalniz_konum_hiz_ve_lidar_var():
    """Beyne yalniz sensor verisi girer. kenar: lidarin gordugu kaldirim basamaklari (arac ekseninde); yukseklik: noktalarin yerden yuksekligi; alcak: yol duzleminden 4-30 cm yuksek noktalar. Yeni alan eklenince bu test dusmeli."""
    assert set(Gozlem.__dataclass_fields__) == {"t", "x", "y", "aci", "hiz", "lidar", "kenar", "yukseklik", "alcak"}


def test_lidar_kor_olunca_engele_carpar():
    """Beyin engeli baska yoldan bilseydi kor lidarla da dururdu."""
    sn = senaryo("S3", 2)
    h = yukle(sn["harita"])
    sim = HafifSim(A, *sn["A"], engeller=sn["engeller"])
    sim._lidar = lambda: np.zeros((0, 2))
    r = kos(sim, Beyin(h, A, sn["B"]))
    assert r["carpti"] == 1 and r["bildirim"] == 0


# ---- algi ----
def test_engel_bes_ardisik_karede_dogrulanir_sonra_silinir():
    h = yukle("izgara")
    p = duz(h)
    a = Algi(h, A)
    x, y, c = *p.xy[10], p.aci[10]
    P = np.array([(20.0, 0.0), (20.0, 0.3)])
    for i in range(ESIK - 1):
        a.guncelle(x, y, c, P)
        assert len(a.engel) == 0 and len(a.suphe) == 2
    a.guncelle(x, y, c, P)
    assert len(a.engel) == 2 and len(a.suphe) == 0 and len(a.kumeler()) == 1
    for i in range(20):                                            # ayni yonde daha uzagi gorunuyor: engel kalkmis
        a.guncelle(x, y, c, np.array([(35.0, 0.0), (35.0, 0.3), (35.0, 0.6), (35.0, -0.3)]))
    assert not np.any(np.hypot(*(a.engel - (np.array([x, y]) + 20 * np.array([math.cos(c), math.sin(c)]))).T) < 2)


def test_yol_disindaki_nokta_engel_degil():
    h = yukle("izgara")
    p = duz(h)
    a = Algi(h, A)
    for _ in range(10):
        a.guncelle(*p.xy[10], p.aci[10], np.array([(20.0, -6.0)]))  # sagda, kaldirimin otesi
    assert len(a.engel) == 0


# ---- S2 kurali ----
@pytest.mark.parametrize("bosluk,gecmeli", [(3.6, True), (3.0, False)])
def test_bosluk_kurali(bosluk, gecmeli):
    """Kamyon 2,5 + 2 x 0,4 = 3,3 m. 3,6 m'den gecer, 3,0 m'yi kapali sayar."""
    h = yukle("izgara")
    p = duz(h)
    r, l = yol_araligi(h, *p.xy[40], p.aci[40])
    e = engel_yap(np.random.default_rng(1), *p.xy[40], p.aci[40], r - 0.2, l - bosluk, "konteyner")
    B = Beyin(h, A, (*p.xy[-4], p.aci[-4]), bildirim=False)
    s = kos(HafifSim(A, *p.xy[4], p.aci[4], engeller=[e]), B)
    assert s["carpti"] == 0
    if gecmeli:
        assert s["vardi"] == 1 and any(o["olay"] == "gecis" for o in B.olay)
    else:
        o = next(o for o in B.olay if o["olay"] == "kapali_bildirim_yok")
        assert abs(o["bosluk"] - bosluk) < 0.15 and B.durum == "TAKILDI"


def test_karsidan_gelen_arac_beklenir():
    """Kulup kodunda olmayan kontrol: karsi seride tasmadan once 40 m bosluk."""
    h = yukle("izgara")
    p = duz(h)
    r, l = yol_araligi(h, *p.xy[38], p.aci[38])
    e = engel_yap(np.random.default_rng(1), *p.xy[38], p.aci[38], r - 0.2, l - 3.6, "arac")
    k = h.karsi_serit(*p.xy[38], p.aci[38])
    q = h.parcalar[k[0]]
    govde = np.array([(2.2, 0.9), (-2.2, 0.9), (-2.2, -0.9), (2.2, -0.9)])
    bas, son = q.xy[0], q.xy[-1]
    yon = (son - bas) / np.hypot(*(son - bas))
    # 3 m/s ile art arda uc arac; ilki basta 35 m ileride
    ar = [{"poligon": govde, "yol": (lambda t, g=g: (*(bas + yon * (3.0 * t - g)), math.atan2(yon[1], yon[0])))} for g in (-28, -8, 12)]
    B = Beyin(h, A, (*p.xy[-4], p.aci[-4]))
    s = kos(HafifSim(A, *p.xy[4], p.aci[4], engeller=[e], hareketli=ar), B)
    gec = [o["t"] for o in B.olay if o["olay"] == "gecis"]
    assert s["carpti"] == 0 and s["vardi"] == 1
    assert gec and gec[0] > 12                                     # arac yokken gecis 1. saniyede baslar


# ---- S3 ----
def test_acik_yol_yoksa_durur_eski_yola_devam_etmez():
    """Kulubun MissionStates.cpp'si bu durumda engelleri yok sayip surer. Biz dururuz."""
    sn = senaryo("S3", 2)
    h = yukle(sn["harita"])
    B = Beyin(h, A, sn["B"])
    for p, i in B.hedefler:                                        # B'nin iki yani da kapali
        for j in (i - 6, i + 6):
            B.servis.noktayi_kapat(*h.parcalar[p].xy[j], h.parcalar[p].aci[j])
    r = kos(HafifSim(A, *sn["A"], engeller=sn["engeller"]), B)
    assert B.durum == "YOL_YOK" and r["carpti"] == 0 and r["yol_m"] < 1


def test_yolda_kapaninca_baska_yol_yoksa_durur():
    sn = senaryo("S3", 2)
    h = yukle(sn["harita"])
    B = Beyin(h, A, sn["B"])
    ilk = B.servis.rota
    B.servis.rota = lambda b, hd: None if B.servis.bildirimler else ilk(b, hd)
    r = kos(HafifSim(A, *sn["A"], engeller=sn["engeller"]), B)
    assert B.durum == "YOL_YOK" and r["carpti"] == 0 and r["bildirim"] == 1 and r["vardi"] == 0


def test_bildirim_dosyasi_ve_yeni_rota(tmp_path):
    sn = senaryo("S3", 2)
    h = yukle(sn["harita"])
    B = Beyin(h, A, sn["B"], bildirim_yolu=str(tmp_path / "b.jsonl"))
    r = kos(HafifSim(A, *sn["A"], engeller=sn["engeller"]), B)
    b = json.loads(open(tmp_path / "b.jsonl").readline())
    assert {"zaman_sn", "enlem_boylam", "kapanan_yol", "kalan_bosluk_m", "kare"} <= set(b)
    assert math.dist((b["x"], b["y"]), sn["engel_yeri"][:2]) < 5 and b["kare"] >= ESIK and len(b["kapanan_yol"]) == 2
    assert 37.4 < b["enlem_boylam"][0] < 37.6 and abs(b["kalan_bosluk_m"] - sn["bosluk"]) < 0.4
    assert r["vardi"] == 1
    son = B.rotalar[-1]
    assert np.hypot(*(son - np.array(sn["engel_yeri"][:2])).T).min() > 8


def test_kapali_parcanin_oncesi_kullanilabilir():
    h = yukle("izgara")
    s = RotaServisi(h, yasak=donus_yasaklari(h, A))
    p = duz(h)
    s.noktayi_kapat(*p.xy[40], p.aci[40])
    assert s.rota((p.no, 5), [(p.no, 35)])["uz"] == pytest.approx(30, abs=1)
    r = s.rota((p.no, 5), [(p.no, 60)])
    assert r is None                                               # ayni seritte gecemez, geri donmeden baska yol yok
    assert s.rota((p.no, 45), [(p.no, 60)]) is not None


def test_ayni_tohum_ayni_senaryo():
    a, b = senaryo("S2", 7), senaryo("S2", 7)
    assert a["A"] == b["A"] and np.array_equal(a["engeller"][0], b["engeller"][0])


# ---- olculerin kendisi (denetimde yakalanmayan bozmalar) ----
def test_kurallarin_sayilari_degismedi():
    """PLAN.md'deki sayilar. Degisirse sinav baska bir seyi olcer."""
    import araclar.kosu as K
    import beyin.karar as C
    assert (ESIK, C.YAN_PAY, C.KARSI_BOSLUK, K.YOL_DISI_SINIR) == (5, 0.4, 40.0, 0.5)
    assert C.DISARI_SINIR < K.YOL_DISI_SINIR and abs(C.V_MAX * 3.6 - 25) < 1e-9 and abs(C.V_GEC * 3.6 - 10) < 1e-9


@pytest.mark.parametrize("kay,dis", [(0.35, 0), (0.65, 1)])
def test_hakem_yoldan_tasmayi_yakalar(kay, dis):
    """Kor bir surucu duz yolda sag kenardan kay metre tasarak gider."""
    from beyin.arayuz import Komut
    h = yukle("izgara")
    p = duz(h)
    r, _ = yol_araligi(h, *p.xy[8], p.aci[8])
    n = np.array([-math.sin(p.aci[8]), math.cos(p.aci[8])])
    x, y = p.xy[8] + n * (r + A.genislik / 2 - kay)
    B = Beyin(h, A, (*p.xy[-4], p.aci[-4]))
    B.adim = lambda g: Komut(0.0, 0.5, 0.0) if g.t < 4 else Komut()
    s = kos(HafifSim(A, x, y, p.aci[8]), B, sure_sinir=6)
    assert s["yol_disi"] == dis and abs(s["en_cok_tasma_m"] - kay) < 0.2


def test_donus_yasaklari_onbelleksiz_ayni(tmp_path):
    """Diskteki onbellek hatayi gizlemesin: bastan hesaplanan liste, kayitli olanla ayni olmali."""
    from beyin.karar import donus_yasaklari
    h = yukle("izgara")
    assert donus_yasaklari(h, A, klasor=str(tmp_path)) == donus_yasaklari(h, A)
