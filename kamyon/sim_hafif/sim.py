"""Hafif simulator: kinematik bisiklet modeli + 2 boyutlu lidar. Simulator kurulumu gerekmez."""
import math
from collections import deque
import numpy as np
from shapely.geometry import Polygon
from shapely.strtree import STRtree
from beyin.arayuz import Gozlem

DT = 0.05
GECIKME = 0.2            # komutun etkili olmasi (sn)
IVME, FREN, SURTUNME = 1.5, 5.0, 0.05
DIREKSIYON_HIZI = math.radians(40)
MENZIL, ISIN, GURULTU = 40.0, 720, 0.03
# kaldirim kenari modeli; sayilar CARLA lidarinda olculdu (KARARLAR.md 13): 9-20 m'de gorulur, kenar haritadakinden ~0,1 m disarida, noktalarin yarisi yanlis
HALKA = 3.0 / np.tan(np.radians(-2 + np.arange(1, 32) * 34 / 31)[np.radians(-2 + np.arange(1, 32) * 34 / 31) > 0.12])
HALKA = HALKA[(HALKA > 7.0) & (HALKA < 20.0)]
KENAR_GOR, KENAR_GURULTU = 0.7, 0.05
HARITA_SAPMA = 0.15          # gercek kaldirimin haritadaki kenardan yer yer sapmasi (std, m; 10-40 m dalga boyu)
KALDIRIM_YOK = 0.33          # yolun bu kadarinda kaldirim hic gorunmez (enkaz, bozuk ya da alcak kaldirim)


class HafifSim:
    """engeller: [(N,2) poligon]; hareketli: [{'poligon': (N,2) merkezde, 'yol': f(t)->(x,y,aci)}]"""

    def __init__(self, arac, x, y, aci, engeller=(), hareketli=(), tohum=0, kaldirim=None):
        self.arac, self.x, self.y, self.aci, self.v, self.d, self.t = arac, x, y, aci, 0.0, 0.0, 0.0
        self.rng = np.random.default_rng(tohum + 77)
        self.poli = [Polygon(e) for e in engeller]
        self.agac = STRtree(self.poli) if self.poli else None
        self.engeller = [np.asarray(e, float) for e in engeller]
        self.hareketli = list(hareketli)
        k = [np.hstack([e, np.roll(e, -1, 0)]) for e in self.engeller]
        self.kenar = np.vstack(k) if k else np.zeros((0, 4))
        self.kuyruk = deque([(0.0, 0.0, 1.0, False)] * int(round(GECIKME / DT)))
        self.carpti, self.adim_no, self.en_yakin = False, 0, float("inf")
        self.kaldirim = kaldirim                              # Harita verilirse kaldirim kenari da olculur
        self.krng = np.random.default_rng(tohum + 7777)       # ayri: eski kosular ayni kalsin
        self.kenar_fark = float(self.krng.uniform(-0.05, 0.25))
        self._kose_alan = None
        self.kose = float(self.krng.uniform(-0.7, 1))         # kavsak koselerinin gercek yuvarlakligi (-1: sivri, 0: haritadaki 3 m, 1: 8 m)
        self._dalga = [self._alan() for _ in range(2)]
        self.isin = np.arange(ISIN) * 2 * math.pi / ISIN

    def _hareketli(self):
        for h in self.hareketli:
            x, y, a = h["yol"](self.t)
            c, s = math.cos(a), math.sin(a)
            yield np.array([x, y]) + np.asarray(h["poligon"]) @ np.array([[c, s], [-s, c]])

    def _lidar(self):
        # lidar tavanin ortasinda, donus arka dingil eksenine cevrilir
        kay = (self.arac.on - self.arac.arka) / 2
        o = np.array([self.x + kay * math.cos(self.aci), self.y + kay * math.sin(self.aci)])
        K = [self.kenar] + [np.hstack([e, np.roll(e, -1, 0)]) for e in self._hareketli()]
        K = np.vstack(K)
        if len(K):
            u = K[:, 2:] - K[:, :2]
            w = o - K[:, :2]
            q = np.clip((w * u).sum(1) / np.maximum((u * u).sum(1), 1e-9), 0, 1)
            K = K[np.hypot(*(w - u * q[:, None]).T) < MENZIL]
        if not len(K):
            return np.zeros((0, 2))
        a = self.isin + self.aci
        D = np.c_[np.cos(a), np.sin(a)]                       # (R,2)
        A, U = K[:, :2] - o, K[:, 2:] - K[:, :2]              # (M,2)
        pay = D[:, :1] * U[:, 1] - D[:, 1:] * U[:, 0]         # (R,M)
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (A[:, 0] * U[:, 1] - A[:, 1] * U[:, 0]) / pay
            r = (A[:, 0] * D[:, 1:] - A[:, 1] * D[:, :1]) / pay
        t = np.where((np.abs(pay) > 1e-12) & (t > 0) & (r >= 0) & (r <= 1), t, np.inf).min(1)
        ok = t < MENZIL
        m = t[ok] + self.rng.normal(0, GURULTU, ok.sum())
        return np.c_[m * np.cos(self.isin[ok]) + kay, m * np.sin(self.isin[ok])]

    def _alan(self, n=12):
        """Yere bagli duzgun rastgele alan (std 1): kosinus toplami."""
        a, l = self.krng.uniform(0, 2 * math.pi, n), self.krng.uniform(10, 40, n)
        return 2 * math.pi / l * np.cos(a), 2 * math.pi / l * np.sin(a), self.krng.uniform(0, 2 * math.pi, n)

    @staticmethod
    def _alan_deger(A, W):
        return np.cos(W[..., :1] * A[0] + W[..., 1:] * A[1] + A[2]).sum(-1) * math.sqrt(2 / len(A[0]))

    def _kaldirim(self, L):
        """Lidar halkalarinin gercek yol kenarini kestigi noktalar (engel arkasi gorunmez) + yanlis noktalar. Arac ekseninde."""
        kay, r = (self.arac.on - self.arac.arka) / 2, self.krng
        men = np.full(ISIN, 99.0)
        if len(L):
            v = L - (kay, 0)
            men[np.round(np.arctan2(v[:, 1], v[:, 0]) / (2 * math.pi) * ISIN).astype(int) % ISIN] = np.hypot(v[:, 0], v[:, 1])
        c, s = math.cos(self.aci), math.sin(self.aci)
        P = HALKA[:, None, None] * np.c_[np.cos(self.isin), np.sin(self.isin)][None] + (kay, 0)
        W = np.stack([self.x + P[..., 0] * c - P[..., 1] * s, self.y + P[..., 0] * s + P[..., 1] * c], -1)
        if self._kose_alan is None:                           # gercek kaldirim: iki yuvarlatmanin karisimi
            K = self.kaldirim
            K.disari_ust(W[0, :1]), K.disari_alt(W[0, :1])
            k = abs(self.kose)
            self._kose_alan = ((1 - k) * K.sdf + k * (K._ust if self.kose > 0 else K._alt)[0],)
        d = self.kaldirim.disari(W, alan=self._kose_alan)
        yak = np.abs(d) < 1.2                                 # sapma alani yalniz kenar yakininda hesaplanir (hiz)
        d = d - self.kenar_fark
        d[yak] -= HARITA_SAPMA * self._alan_deger(self._dalga[0], W[yak])
        kes = (d * np.roll(d, -1, 1) < 0) & (men[None] > HALKA[:, None] + 0.3) & (r.random(d.shape) < KENAR_GOR)
        kes[kes] = self._alan_deger(self._dalga[1], W[kes]) < 0.44       # normal dagilimin %67'si
        E = (P + np.roll(P, -1, 1))[kes] / 2
        E = E + r.normal(0, KENAR_GURULTU, E.shape)
        n = len(E)
        a, m = r.uniform(0, 2 * math.pi, n), r.uniform(8, 22, n)
        Y = np.c_[m * np.cos(a) + kay, m * np.sin(a)]
        if n:
            Y = Y[self.kaldirim.disari(np.c_[self.x + Y[:, 0] * c - Y[:, 1] * s, self.y + Y[:, 0] * s + Y[:, 1] * c]) > 0.5]
        return np.vstack([E, Y])

    def gozlem(self):
        L = self._lidar() if self.adim_no % 2 == 0 else None
        return Gozlem(self.t, self.x, self.y, self.aci, self.v, L, self._kaldirim(L) if L is not None and self.kaldirim is not None else None)

    def uygula(self, k):
        self.kuyruk.append((k.direksiyon, float(np.clip(k.gaz, 0, 1)), float(np.clip(k.fren, 0, 1)), k.geri))
        d, gaz, fren, geri = self.kuyruk.popleft()
        d = float(np.clip(d, -self.arac.direksiyon, self.arac.direksiyon))
        self.d += float(np.clip(d - self.d, -DIREKSIYON_HIZI * DT, DIREKSIYON_HIZI * DT))
        yon = -1.0 if geri else 1.0
        if yon * self.v < -0.05:                             # ters vites hareket halinde: once fren
            gaz, fren = 0.0, max(fren, 0.5)
        v = self.v + yon * gaz * IVME * DT
        b = (fren * FREN + SURTUNME * abs(v)) * DT
        self.v = math.copysign(max(0.0, abs(v) - b), v)
        w = self.v * math.tan(self.d) / self.arac.dingil
        am = self.aci + w * DT / 2
        self.x += self.v * math.cos(am) * DT
        self.y += self.v * math.sin(am) * DT
        self.aci += w * DT
        self.t += DT
        self.adim_no += 1
        g = Polygon(self.arac.kose(self.x, self.y, self.aci))
        if self.agac is not None:
            for i in self.agac.query(g.buffer(5.0)):
                u = g.distance(self.poli[i])
                self.en_yakin = min(self.en_yakin, u)
                if u <= 0:
                    self.carpti = True
        for e in self._hareketli():
            if g.intersects(Polygon(e)):
                self.carpti = True

    def kapat(self):
        pass
