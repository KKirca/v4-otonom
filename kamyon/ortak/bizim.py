"""Bizim beynimiz ortak cekirdege baglanir. ortam/ ile calisir."""
import functools
import math
import numpy as np
from scipy.spatial import cKDTree
from beyin.arac import AracOlcu
from beyin.arayuz import Gozlem
from beyin.haritalar import KLASOR, yukle
from beyin.zemin import zemin_ayir
from ortak.cekirdek import ARKA, BOY, DINGIL, DIREKSIYON, EN
from sim_hafif.sim import HALKA, ISIN, HafifSim

LIDAR_ILERI = 4.4                              # ortak lidarin yeri (Kuzey'in LidarAyar.ileri)
OLCU = AracOlcu(BOY, EN, DINGIL, ARKA, DIREKSIYON)


@functools.lru_cache(maxsize=4)
def _harita(anahtar):
    return yukle(anahtar)


def harita(sn):
    if sn["harita"]:
        return _harita(sn["harita"])
    if "_h" not in sn:
        from ortak.harita_kur import GrafHarita
        sn["_h"] = GrafHarita(sn, KLASOR)
    return sn["_h"]


class Kaldirim:
    """Kaldirim noktalari: sim_hafif'teki olculmus model (sapma, %33 gorunmeyen, yarisi yanlis nokta); kenar = ortak yol cokgeninin kenari."""

    def __init__(self, h, tohum):
        self.h, self.krng = h, np.random.default_rng(tohum + 7777)
        self.fark = float(self.krng.uniform(-0.05, 0.25))
        self.dalga = [HafifSim._alan(self) for _ in range(2)]
        self.isin = np.arange(ISIN) * 2 * math.pi / ISIN

    def oku(self, x, y, a, L):
        from sim_hafif.sim import HARITA_SAPMA, KENAR_GOR, KENAR_GURULTU
        kay, r = LIDAR_ILERI, self.krng
        men = np.full(ISIN, 99.0)
        if len(L):
            v = L - (kay, 0)
            men[np.round(np.arctan2(v[:, 1], v[:, 0]) / (2 * math.pi) * ISIN).astype(int) % ISIN] = np.hypot(v[:, 0], v[:, 1])
        c, s = math.cos(a), math.sin(a)
        P = HALKA[:, None, None] * np.c_[np.cos(self.isin), np.sin(self.isin)][None] + (kay, 0)
        W = np.stack([x + P[..., 0] * c - P[..., 1] * s, y + P[..., 0] * s + P[..., 1] * c], -1)
        d = self.h.disari(W)
        yak = np.abs(d) < 1.2
        d = d - self.fark
        d[yak] -= HARITA_SAPMA * HafifSim._alan_deger(self.dalga[0], W[yak])
        k = (d * np.roll(d, -1, 1) < 0) & (men[None] > HALKA[:, None] + 0.3) & (r.random(d.shape) < KENAR_GOR)
        k[k] = HafifSim._alan_deger(self.dalga[1], W[k]) < 0.44
        E = (P + np.roll(P, -1, 1))[k] / 2
        E = E + r.normal(0, KENAR_GURULTU, E.shape)
        n = len(E)
        f, m = r.uniform(0, 2 * math.pi, n), r.uniform(8, 22, n)
        Y = np.c_[m * np.cos(f) + kay, m * np.sin(f)]
        if n:
            Y = Y[self.h.disari(np.c_[x + Y[:, 0] * c - Y[:, 1] * s, y + Y[:, 0] * s + Y[:, 1] * c]) > 0.5]
        return np.vstack([E, Y])


def duzlestir(p, engel=None):
    """3 boyutlu tarama -> yarim derecede bir en yakin engel noktasi ve o yondeki seyin tepesi (sim_carla/sim.py _oku ile ayni kural).
    engel: verilmezse 0,3-3,0 m arasi noktalar; verilirse hazir maske (yokusta zemin ayirma, Ayar.zemin_isin)."""
    m = (p[:, 2] > 0.3) & (p[:, 2] < 3.0) if engel is None else engel
    m &= ~((p[:, 0] > -ARKA - 0.15) & (p[:, 0] < BOY - ARKA + 0.15) & (np.abs(p[:, 1]) < EN / 2 + 0.15))
    p = p[m]
    if len(p) > 1:                             # toz: 0,6 m icinde baska donusu olmayan nokta cisim degildir (duvar ve moloz birden cok halkaya carpar)
        p = p[cKDTree(p).query(p, k=2)[0][:, 1] < 0.6]
    if not len(p):
        return np.zeros((0, 2)), np.zeros(0)
    v = p[:, :2] - (LIDAR_ILERI, 0.0)
    r, b = np.hypot(v[:, 0], v[:, 1]), np.round(np.degrees(np.arctan2(v[:, 1], v[:, 0])) * 2).astype(int) % 720
    i = np.lexsort((r, b))
    L, r, b, z = p[i, :2], r[i], b[i], p[i, 2]
    ilk = np.r_[True, np.diff(b) != 0]
    g = np.cumsum(ilk) - 1
    yakin = r < r[ilk][g] + 0.7
    yuk = np.zeros(g[-1] + 1)
    np.maximum.at(yuk, g[yakin], z[yakin])
    return L[ilk], yuk


class Bizim:
    def __init__(self, sn, poz, ayar="TUR4", kaldirim=True, tohum=0):
        from beyin import ayar as AY
        from beyin.algi import Algi
        from beyin.karar import Beyin
        h = harita(sn)
        self.ayar = getattr(AY, ayar) if isinstance(ayar, str) else ayar
        if sn["B_poz"]:
            hedef = tuple(sn["B_poz"])
        else:                                    # hedef kavsaga giren kollarin sonu
            q = h.giren[sn["hedef"]][0][1]
            hedef = (float(q.xy[-1][0]), float(q.xy[-1][1]), float(q.aci[-1]))
        self.b = Beyin(h, OLCU, hedef, algi=Algi(h, OLCU, lidar_ileri=LIDAR_ILERI), ayar=self.ayar)
        if not sn["B_poz"]:
            self.b.hedefler = [(q.no, len(q.xy) - 1) for _, q in h.giren[sn["hedef"]]]
        self.k = Kaldirim(h, tohum) if kaldirim else None
        self.gps, self.h, self.tohum = np.array(poz[:2]), h, tohum
        self.gercek = None                       # kaldirim algilayicisi icin (cekirdek verir; beyne GITMEZ)

    def adim(self, t, dt, gnss, hiz, donme, yon, lidar):
        b = self.b
        if gnss is not None:
            self.gps = np.array(gnss)
        else:                                    # iki olcum arasinda hizla ilerlet
            self.gps = self.gps + hiz * dt * np.array([math.cos(yon), math.sin(yon)])
        L = yuk = E = None
        if lidar is not None:
            L, yuk = duzlestir(lidar, zemin_ayir(lidar) if self.ayar.zemin_isin else None)
            if self.k is not None:
                E = self.k.oku(*self.gercek, L)
        k = b.adim(Gozlem(t, float(self.gps[0]), float(self.gps[1]), yon, hiz, L, E, yuk))
        y = -1.0 if k.geri else 1.0
        if y * hiz < -0.05:                      # ters vites: once dur
            return (-math.copysign(max(k.fren, 0.5) * 5.0, hiz), k.direksiyon)
        if k.fren > 0 and k.gaz <= 0:
            return (-math.copysign(k.fren * 5.0, hiz) if abs(hiz) > 0.02 else 0.0, k.direksiyon)
        return y * k.gaz * 1.5, k.direksiyon

    @property
    def durum(self):
        return {"BITTI": "VARDI", "YOL_YOK": "YOL_YOK", "TAKILDI": "DURDU"}.get(self.b.durum)

    @property
    def bildirim(self):
        return [(q["x"], q["y"]) for q in self.b.servis.bildirimler]

    @property
    def manevra(self):
        return sum(o["olay"] == "manevra" for o in self.b.olay)

    def ozet(self):
        return self.b.durum

    def olay_metni(self):
        return (" ".join("%s@%.0f" % (o["olay"], o["t"]) for o in self.b.olay) + (" manevra_hesap=%.0fsn" % self.b.man_hesap if self.b.man_hesap else ""))[-400:]
