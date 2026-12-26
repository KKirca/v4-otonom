"""Asama 10, 12, 16, 17: yeni ozelliklerin korunmasi (denetimde yakalanmayan bozmalar icin eklendi)."""
import math
import numpy as np
import pytest
from araclar import dunya as W, uydu_yarisi as U
from beyin.algi import Algi
from beyin.arac import AracOlcu
from beyin.arayuz import Gozlem, Komut
from beyin.ayar import TUR1, TUR2, TUR3
from beyin.hareket import Takip
from beyin.haritalar import yukle
from beyin.karar import Beyin
from beyin.olasilik import PI
from sim_hafif.sim import HafifSim

A = AracOlcu()


@pytest.fixture(scope="module")
def yol():
    h = yukle("izgara")
    p = max((p for p in h.parcalar if not p.kavsak), key=lambda p: p.uz)
    b = Beyin(h, A, (*p.xy[-6], p.aci[-6]))
    y = b._ana_yol((*p.xy[10], p.aci[10]))[0]
    return h, p, y


def kisi(x, y, r=0.2, n=6):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.c_[x + r * np.cos(a), y + r * np.sin(a)]


def izle(h, y, f, sure=2.0, yuk=1.7):
    """Kamyon yolun basinda durur; f(t) -> arac eksenindeki (x, y)."""
    t = Takip(h, A)
    for k in range(int(sure * 10)):
        P = kisi(*f(k * 0.1))
        m = t.guncelle(k * 0.1, *y.xy[0], y.aci[0], P, np.full(len(P), yuk))
    return t, m


def test_yuruyen_insan_taninir_ve_onunde_durulur(yol):
    h, _, y = yol
    t, m = izle(h, y, lambda s: (18.0, -4.5 + 1.4 * s))             # sagdan yola giriyor
    assert m.all() and [z.tur for z in t.izler] == ["insan"] and t.izler[0].oynadi
    v, ne, uz = t.sinir(y, 0, 5.0, 2.0)
    assert ne == "insan" and v < 5.5 and 5 < uz < 14


def test_insanla_arada_bosluk_birakilir(yol):
    """Kamyonun yanindan 0,7 m acikta yuruyen insan icin de yavaslanir (istenen pay 1 m)."""
    h, _, y = yol
    yan = -(A.genislik / 2 + 0.7 + 0.2)
    t, _ = izle(h, y, lambda s: (16.0 - 1.2 * s, yan))
    v, ne, _ = t.sinir(y, 0, 3.0, 2.0)
    assert ne == "insan" and v is not None and v < 5.0


def test_direk_ve_duran_sey_insan_diye_bekletmez(yol):
    h, _, y = yol
    r = np.random.default_rng(0)
    t, _ = izle(h, y, lambda s: (15.0 + r.normal(0, 0.05), -(A.genislik / 2 + 0.9) + r.normal(0, 0.05)), yuk=2.6)
    assert all(z.tur is None for z in t.izler)
    t, _ = izle(h, y, lambda s: (15.0 + r.normal(0, 0.05), -(A.genislik / 2 + 0.9) + r.normal(0, 0.05)), yuk=1.6)
    v, ne, _ = t.sinir(y, 0, 3.0, 2.0)
    assert ne is None and v is not None                              # duran insan: beklenmez, yavas gecilir


def test_son_guvenlik_engele_gaz_verdirmez(yol):
    h, _, y = yol
    for ayar, fren in ((TUR2, 1.0), (TUR1, 0.0)):
        b = Beyin(h, A, (*y.xy[-1], y.aci[-1]), ayar=ayar)
        u = np.array([math.cos(y.aci[0]), math.sin(y.aci[0])])
        b.algi._engel = np.array([y.xy[0] + u * (A.on + 0.6)])
        b._adim_kor = lambda g: Komut(0.0, 1.0, 0.0)
        k = b.adim(Gozlem(1.0, *y.xy[0], y.aci[0], 1.5, None))
        assert k.fren == fren


def test_lidar_kesilince_durur(yol):
    h, p, y = yol
    for ayar, durur in ((TUR2, True), (TUR1, False)):
        s, b = HafifSim(A, *p.xy[10], p.aci[10]), Beyin(h, A, (*p.xy[-6], p.aci[-6]), ayar=ayar)
        for _ in range(160):
            g = s.gozlem()
            if g.t > 5:
                g.lidar = None
            s.uygula(b.adim(g))
        assert (abs(s.v) < 0.05) == durur


def test_konum_duzelince_engel_ayni_yone_kayar(yol):
    h, _, _ = yol
    a = Algi(h, A)
    a.H = {(0, 0): [9, 0, 0.1, 0.1, 9]}
    a._engel = np.array([[0.1, 0.1]])
    a.kaydir(np.array([0.5, -0.25]))
    assert np.allclose(a.engel, [[0.6, -0.15]]) and list(a.H) == [(2, -1)]


def alcak(y, x0, derin, yuk, n=7):
    return np.array([(x, v, yuk) for x in np.arange(x0, x0 + derin, 0.15) for v in np.linspace(-0.4, 0.4, n)])


def test_alcak_enkaz_gorulur_kaldirim_sayilmaz(yol):
    h, p, y = yol
    a = Algi(h, A)
    r = [q for _ in range(5) for q in a.alcak_guncelle(*y.xy[0], y.aci[0], alcak(y, A.on + 8, 0.2, 0.16))]
    assert r and abs(r[0][2] - 0.16) < 0.01 and len(a.engel)
    a = Algi(h, A)                                                    # 10 cm: ustunden gecilir
    assert not [q for _ in range(5) for q in a.alcak_guncelle(*y.xy[0], y.aci[0], alcak(y, A.on + 8, 0.2, 0.10))]
    # T kavsak: karsi kaldirim. Konum 0,8 m yanlisken kaldirim 'yolun icinde' gorunur; arkasi da yuksek oldugu icin engel sayilmaz
    q = p.xy[len(p.xy) // 2]
    ac = p.aci[len(p.xy) // 2] - math.pi / 2                          # yola dik bak
    n = np.array([math.cos(ac), math.sin(ac)])
    d = next(z for z in np.arange(0, 12, 0.05) if h.disari_alt((q + z * n)[None])[0] > -0.7)
    a = Algi(h, A)
    x, yy = q + n * (d - A.on - 6)
    assert not [z for _ in range(5) for z in a.alcak_guncelle(x, yy, ac, alcak(y, A.on + 6, 2.5, 0.13))]
    assert [z for _ in range(5) for z in a.alcak_guncelle(x, yy, ac, alcak(y, A.on + 6, 0.2, 0.2))]      # ayni yerde ince parca: engel


def test_yeni_rota_yontemi_uyduyu_gercekten_kullanir():
    """Katsayi 0 olsaydi c1, uydusuz yontemle ayni rotayi verirdi."""
    fark = 0
    for t in range(12):
        d = W.uret(t, *W.ORAN["maras"])
        a, H, _ = U.cift(d, t)
        fark += U.servis_yap("c1_beklenen", d).rota(a, H)["parcalar"] != U.servis_yap("a_uydu_yok", d).rota(a, H)["parcalar"]
    assert fark >= 3


def test_dunyada_kapanma_orani_olculenle_ayni():
    k = {"kapat": [0, 0], "belirsiz": [0, 0]}
    for t in range(60):
        d = W.uret(t, *W.ORAN["maras"])
        for y in W.yerler():
            if d.yikik[y.bina]:
                k[y.sinif][0] += d.kapali[y.no]
                k[y.sinif][1] += 1
    assert abs(k["kapat"][0] / k["kapat"][1] - 0.50) < 0.03 and abs(k["belirsiz"][0] / k["belirsiz"][1] - 0.09) < 0.03 and PI == {"kapat": 0.50, "belirsiz": 0.09}


def test_tur3_ayni_yolculugu_bozmaz():
    """Hareketli takibi acikken duran engelli yolculuk yine tamamlanir."""
    from araclar.kosu import kos
    from araclar.senaryo import senaryo
    sn = senaryo("S2", 1)
    h = yukle(sn["harita"])
    r = kos(HafifSim(A, *sn["A"], engeller=sn["engeller"], tohum=1), Beyin(h, A, sn["B"], ayar=TUR3))
    assert r["vardi"] and not r["carpti"]


def test_insanin_ayagi_alcak_enkaz_sayilmaz(yol):
    """Yuruyen insan: govdesi lidarda, ayaklari 'alcak' noktalarda. Yol kapali denmemeli, alcak engel yazilmamali."""
    from beyin.ayar import TUR4
    h, p, y = yol
    for suz in (True, False):
        b = Beyin(h, A, (*p.xy[-6], p.aci[-6]), ayar=TUR4)
        if not suz:
            b._alcak_suz = lambda g: g.alcak                         # suzgec olmasaydi: ayak engel olurdu
        for k in range(60):
            x, yan = 16.0, -4.0 + 0.7 * k * 0.1
            P = kisi(x, yan)
            ayak = np.array([(x + i, yan + j, yk) for i in (-0.1, 0.1) for j in (-0.1, 0, 0.1) for yk in (0.08, 0.2)])
            b.adim(Gozlem(k * 0.1, *p.xy[10], p.aci[10], 0.0, P, None, np.full(len(P), 1.7), ayak))
        o = [q["olay"] for q in b.olay]
        assert ("alcak_engel" in o) == (not suz) and [z.tur for z in b.takip.izler] == ["insan"]
        assert not suz or ("kapali_bildirildi" not in o and not b.algi.alcak)
