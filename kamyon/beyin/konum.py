"""Konum duzeltme: lidarda gorulen kaldirim kenari haritadaki yol kenarina oturtulur, GPS hatasi kestirilir.

Yol izi hiz + yonden hesaplanir (odometri): kisa surede puruzsuzdur, uzun surede kayar. GPS kaymaz ama hatalidir. Kaldirim ikisini de duzeltir.
Durum: (dx, dy, da, b)  dx,dy: odometri konumuna eklenecek kayma (m); da: aci duzeltmesi; b: gercek kenarin haritadaki kenardan sabit farki.
Son 7 saniyenin kenar noktalari birlikte kullanilir. Once kaba arama (yanlis eslesmeye dusmesin), sonra saglam Gauss-Newton.
Kavsak kosesinde kaldirimin yuvarlakligi haritada yazmaz: gercek kenar sivri kose ile 8 m yuvarlatma arasinda bir yerdedir; arada kalan nokta cekmez.
Duz yolda yalniz yana kayma olculebilir; boyuna kayma kavsak koseleri gorulunce duzelir. O zamana kadar son kestirim tutulur.
Yalniz Gozlem'i kullanir: gercek konumu bilmez.
"""
import math
from dataclasses import replace
import numpy as np

PENCERE = 7.0                  # sn
ARA = 0.35                     # iki kestirim arasi (sn)
S_KENAR = 0.15                 # kenar noktasinin beklenen sapmasi (m)
KESIK = 0.45                   # bundan uzak nokta "kenar degil" sayilir (m)
S_GPS = 1.0                    # GPS'e guven (m)
S_ACI, S_B = math.radians(1.0), 0.15
S_ADIM = np.array([0.15, 0.15, math.radians(0.15), 0.02])     # iki kestirim arasi beklenen degisim
ETKIN = 80.0                   # noktalar bagimsiz degil: en cok bu kadar nokta agirliginda
B0 = 0.08
HAZIR_KARE = 10                # yola cikmadan once dururken toplanan tarama
YAN_HIZ, ACI_HIZ = 1.0, math.radians(1.0)                     # duzeltmenin en cok degisme hizi (/sn)


def _don(V, a):
    c, s = math.cos(a), math.sin(a)
    return np.c_[V[:, 0] * c - V[:, 1] * s, V[:, 0] * s + V[:, 1] * c]


class Konum:
    def __init__(self, harita, menzil=2.0, kayma=(0.0, 0.0), kose_ogren=False):
        """kayma: donuste arka dingilin yana hizi = w * (kayma[0] + kayma[1] * v); arac basina bir kez olculur (kalibrasyon)"""
        self.h, self.kayma, self.a0 = harita, kayma, None
        self.k = 0.2                     # kose yuvarlakligi (yalniz kose_ogren)
        if kose_ogren:
            self._kestir = self._kestir2
        self.d = np.array([0.0, 0.0, 0.0, B0])
        self.cikti = np.zeros(3)         # uygulanan duzeltme (odometriye gore); self.d'ye yavasca yaklasir
        self.o, self.v0 = None, 0.0      # odometri konumu
        self.K, self.tm = [], 0.0        # (hareketli sure, kenar noktalari odometri ekseninde); dururken pencere ilerlemez
        self.kare, self.son, self.son_t, self.poz = 0, -9.0, None, None
        u = np.arange(-menzil, menzil + 0.01, 0.2)
        self.ag0 = np.array([(a, b) for a in u for b in u])
        self.ag = self.ag0[np.hypot(*self.ag0.T) < 1.3]

    @property
    def hazir(self):
        return self.kare >= HAZIR_KARE

    def _kose_deger(self, P, turev=False):
        """Uc yuvarlatmanin uzaklik alanlari: sivri, 3 m, 8 m."""
        return self.h.disari_alt(P, turev), self.h.disari(P, turev), self.h.disari_ust(P, turev)

    def _kestir2(self, ag, gps):
        """_kestir gibi, ama besinci durum k: kose yuvarlakligi (-1 sivri, 0: 3 m, 1: 8 m). Bir sehirde koseler benzer; yol boyunca ogrenilir."""
        V = np.vstack([q[1] for q in self.K]) - self.o
        if len(V) > 700:
            V = V[np.linspace(0, len(V) - 1, 700).astype(int)]
        if len(V) < 12:
            return
        fark = gps - self.o
        on0, s_on = np.r_[fark, 0.0, B0, 0.2], np.array([S_GPS, S_GPS, S_ACI, S_B, 0.6])
        d, once = np.r_[self.d, self.k], np.r_[self.d, self.k]
        A, P = d[:2] + ag, self.o + _don(V[::max(1, len(V) // 220)], d[2])
        agk = min(1.0, ETKIN / len(P)) / S_KENAR ** 2
        a, s, u = self._kose_deger(P[None] + A[:, None])
        c0 = 0.5 * ((A - fark) ** 2).sum(1) / S_GPS ** 2 + 0.5 * (ag ** 2).sum(1) / 0.5 ** 2
        en = None
        for k in np.unique(np.clip([d[4] - 0.6, d[4] - 0.3, d[4], d[4] + 0.3, d[4] + 0.6], -1, 1)):
            r = np.abs((1 - abs(k)) * s + abs(k) * (u if k > 0 else a) - d[3])
            m = 0.5 * agk * (np.minimum(r, KESIK) ** 2).sum(1) + c0 + 0.5 * (k - d[4]) ** 2 / 0.35 ** 2
            j = int(m.argmin())
            if en is None or m[j] < en[0]:
                en = (m[j], A[j].copy(), k)
        d[:2], d[4] = en[1], en[2]
        yer = once.copy()
        if np.hypot(*(d[:2] - once[:2])) > 0.35:
            yer[:2] = d[:2]
        adim = np.r_[S_ADIM, 0.05]
        agr = min(1.0, ETKIN / len(V)) / S_KENAR ** 2
        for c in (0.4, 0.3, 0.25, 0.25, 0.25, 0.25):
            Q = _don(V, d[2])
            (a, ax, ay), (s, sx, sy), (u, ux, uy) = self._kose_deger(self.o + d[:2] + Q, True)
            k = float(np.clip(d[4], -1, 1))
            z = (u, ux, uy) if k > 0 else (a, ax, ay)
            w1, w2 = 1 - abs(k), abs(k)
            r, gx, gy = w1 * s + w2 * z[0] - d[3], w1 * sx + w2 * z[1], w1 * sy + w2 * z[2]
            gk = (u - s) if k > 0 else (s - a)
            w = agr * (c * c / (c * c + r * r)) ** 2
            G = np.c_[gx, gy, gy * Q[:, 0] - gx * Q[:, 1], -np.ones(len(r)), gk]
            H = (G * w[:, None]).T @ G + np.diag(1 / s_on ** 2 + 1 / adim ** 2)
            x = np.linalg.solve(H, -(G * w[:, None]).T @ r - (d - on0) / s_on ** 2 - (d - yer) / adim ** 2)
            d += x
            d[4] = np.clip(d[4], -1, 1)
            if np.abs(x[:2]).max() < 2e-3:
                break
        if np.hypot(*(d[:2] - fark)) < 4.0:
            self.d, self.k = d[:4], float(d[4])

    def _fark(self, P, b):
        """Kenar noktasinin haritaya uzakligi: [en genis kose, en dar kose] araliginin disina ne kadar tasiyor. turevli."""
        a, ax, ay = self.h.disari_alt(P, True)
        u, ux, uy = self.h.disari_ust(P, True)
        ic, dis = a < b, u > b
        s = np.where(ic, a - b, np.where(dis, u - b, 0.0))
        return s, np.where(ic, ax, np.where(dis, ux, 0.0)), np.where(ic, ay, np.where(dis, uy, 0.0)), (ic | dis).astype(float)

    def _kestir(self, ag, gps):
        V = np.vstack([k[1] for k in self.K]) - self.o            # simdiki yere gore
        if len(V) > 700:
            V = V[np.linspace(0, len(V) - 1, 700).astype(int)]
        fark = gps - self.o                                       # GPS'in soyledigi kayma
        on0, s_on = np.r_[fark, 0.0, B0], np.array([S_GPS, S_GPS, S_ACI, S_B])
        d, once = self.d.copy(), self.d.copy()
        if len(V) < 12:
            return
        agr = min(1.0, ETKIN / len(V)) / S_KENAR ** 2
        # kaba arama: aci ve b sabit
        A, P = d[:2] + ag, self.o + _don(V[::max(1, len(V) // 250)], d[2])
        agk = min(1.0, ETKIN / len(P)) / S_KENAR ** 2
        T = P[None] + A[:, None]
        r = np.maximum(np.maximum(d[3] - self.h.disari_alt(T), self.h.disari_ust(T) - d[3]), 0.0)
        m = 0.5 * agk * (np.minimum(r, KESIK) ** 2).sum(1) + 0.5 * ((A - fark) ** 2).sum(1) / S_GPS ** 2 + 0.5 * (ag ** 2).sum(1) / 0.5 ** 2
        d[:2] = A[int(m.argmin())]
        yer = once.copy()
        if np.hypot(*(d[:2] - once[:2])) > 0.35:                  # kaba arama baska yere atladi: eski kestirime bagli kalma
            yer[:2] = d[:2]
        for c in (0.4, 0.3, 0.25, 0.25, 0.25, 0.25):
            Q = _don(V, d[2])
            r, gx, gy, var = self._fark(self.o + d[:2] + Q, d[3])
            w = agr * (c * c / (c * c + r * r)) ** 2
            G = np.c_[gx, gy, gy * Q[:, 0] - gx * Q[:, 1], -var]
            H = (G * w[:, None]).T @ G + np.diag(1 / s_on ** 2 + 1 / S_ADIM ** 2)
            a = np.linalg.solve(H, -(G * w[:, None]).T @ r - (d - on0) / s_on ** 2 - (d - yer) / S_ADIM ** 2)
            d += a
            if np.abs(a[:2]).max() < 2e-3:
                break
        if np.hypot(*(d[:2] - fark)) < 4.0:
            self.d = d

    def duzelt(self, g):
        """Gozlem -> duzeltilmis Gozlem"""
        gps = np.array([g.x, g.y])
        dt = 0.0 if self.son_t is None else g.t - self.son_t
        self.son_t = g.t
        if self.o is None:
            self.o = gps.copy()
        else:                                                     # odometri; aci duzeltmesi donusu de duzeltir
            v = (g.hiz + self.v0) / 2 * dt
            da = math.remainder(g.aci - self.a0, 2 * math.pi)
            a, y = g.aci - da / 2, da * (self.kayma[0] + self.kayma[1] * (g.hiz + self.v0) / 2)
            A = np.array([[v, y]])
            u = _don(A, a)[0]
            self.o = self.o + u
            for q in (self.d, self.cikti):
                q[:2] += _don(A, a + q[2])[0] - u
        self.v0, self.a0 = g.hiz, g.aci
        durgun = self.hazir and abs(g.hiz) < 0.1                  # dururken yeni bilgi yok: kestirimi titretme
        self.tm += 0.0 if durgun else dt
        E = g.kenar
        if E is not None:
            self.kare += 1
            if len(E) and not durgun:
                self.K.append((self.tm, self.o + _don(E, g.aci)))
            while self.K and self.tm - self.K[0][0] > PENCERE:
                self.K.pop(0)
            if self.K and self.kare == HAZIR_KARE:
                for i in range(8):
                    self._kestir(self.ag if i else self.ag0, gps)
                self.cikti, self.son = self.d[:3].copy(), g.t
            elif self.K and self.hazir and not durgun and g.t - self.son >= ARA:
                self.son = g.t
                self._kestir(self.ag, gps)
        f = self.d[:3] - self.cikti
        n = float(np.hypot(f[0], f[1]))
        self.adim_kay = f[:2] * min(1.0, YAN_HIZ * dt / n) if n > 1e-9 else np.zeros(2)      # bu adimda kamyonun haritada kaydigi miktar
        self.cikti[:2] += self.adim_kay
        self.cikti[2] += float(np.clip(f[2], -ACI_HIZ * dt, ACI_HIZ * dt))
        self.poz = (float(self.o[0] + self.cikti[0]), float(self.o[1] + self.cikti[1]), g.aci + float(self.cikti[2]))
        return replace(g, x=self.poz[0], y=self.poz[1], aci=self.poz[2])
