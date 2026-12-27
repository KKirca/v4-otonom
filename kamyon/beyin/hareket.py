"""Hareketli nesneler: lidar noktalarindan kume -> iz -> insan / hareketli arac / duran sey. Yalniz sensor verisi kullanir.

  insan: kucuk (en cok 1 m), 1,0-2,0 m boyunda (yukseklik biliniyorsa) ya da kucuk ve yurume hizinda hareket eden kume
  hareketli: 1 sn icinde boyu degismeden yer degistiren kume
Insan ve hareketli "engel" haritasina girmez, bu yuzden "yol kapali" dedirtmez. Yollari 3 sn ileriye tahmin edilir; kamyonla kesisiyorsa onlarinda durulur.
Yarim dakikadan uzun kimildamayan "insan" artik duran engel sayilir (yanindan yavasca gecilebilir).
"""
import math
from collections import deque
import numpy as np
from beyin.yol import dikdortgen_uzaklik

MENZIL, YOL_YANI = 35.0, 2.5
INSAN_BOY, INSAN_YUK = 1.05, (1.0, 2.0)
PAY_INSAN, PAY_DURAN, PAY_ARAC = 1.0, 0.4, 0.6            # kamyonla arada istenen bosluk (m)
DUR_ONCE = 4.0                            # kesisme yerinden bu kadar once dur
YAVAS_INSAN = 3.0                         # yolun kenarinda insan varken en cok hiz (m/s)
DURGUN_SINIR = 30.0


class Iz:
    __slots__ = ("no", "gec", "nokta", "xy", "v", "boy", "yuk", "kare", "kayip", "tur", "durgun_t", "t0", "oynadi", "tepe", "har", "xy0", "yler")

    def __init__(self, no, t, P, yuk):
        self.no, self.gec, self.kare, self.kayip, self.tur, self.v, self.t0 = no, deque(maxlen=14), 0, 0, None, np.zeros(2), t
        self.durgun_t, self.oynadi, self.tepe, self.har = t, False, yuk or 0.0, 0
        self.yler = deque(maxlen=4)                                     # son dort taramanin yuksekligi (tur 5)
        self.koy(t, P, yuk)
        self.xy0 = self.xy.copy()

    def koy(self, t, P, yuk):
        self.nokta, self.xy = P, (P.min(0) + P.max(0)) / 2
        self.boy, self.yuk = float(np.hypot(*np.ptp(P, axis=0))), yuk
        self.tepe = max(getattr(self, "tepe", 0.0), yuk or 0.0)
        self.yler.append(yuk or 0.0)
        self.gec.append((t, self.xy.copy(), self.boy, P))
        self.kare += 1
        self.kayip = 0


class Takip:
    def __init__(self, harita, arac, hizli=False):
        self.hizli = hizli               # tur 5, 4: kosan insani 0,4 sn'de tani
        self.h, self.arac, self.izler, self.no, self.son = harita, arac, [], 0, None

    def _kume(self, D):
        """0,6 m'den yakin noktalar ayni kume."""
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        from scipy.spatial import cKDTree
        q = cKDTree(D).query_pairs(0.6, output_type="ndarray")
        n = len(D)
        return connected_components(coo_matrix((np.ones(len(q)), (q[:, 0], q[:, 1])), shape=(n, n)), directed=False)

    def guncelle(self, t, x, y, aci, P, yuk=None):
        """-> noktalardan hangileri insan/hareketli (bool maske, P sirasiyla)"""
        c, s = math.cos(aci), math.sin(aci)
        D = np.c_[x + P[:, 0] * c - P[:, 1] * s, y + P[:, 0] * s + P[:, 1] * c]
        A = self.arac
        ic = (np.hypot(P[:, 0], P[:, 1]) < MENZIL) & ~((P[:, 0] > -A.arka - 0.3) & (P[:, 0] < A.on + 0.3) & (np.abs(P[:, 1]) < A.genislik / 2 + 0.25))
        if len(D):
            ic &= self.h.disari(D) < YOL_YANI
        ix, maske = np.nonzero(ic)[0], np.zeros(len(P), bool)
        for z in self.izler:
            z.kayip += 1
        if len(ix):
            n, L = self._kume(D[ix])
            K = [ix[L == k] for k in range(n)]
            K = [k for k in K if len(k) >= 2]
            eski = list(self.izler)
            for k in sorted(K, key=lambda k: -len(k)):
                Q = D[k]
                m, b = (Q.min(0) + Q.max(0)) / 2, float(np.hypot(*np.ptp(Q, axis=0)))
                yk = float(np.max(yuk[k])) if yuk is not None else None
                en, ed = None, 1.3
                for z in eski:
                    d = float(np.hypot(*(z.xy + z.v * (t - z.gec[-1][0]) - m)))
                    if d < ed and abs(z.boy - b) < 1.5 + 0.4 * z.boy:
                        en, ed = z, d
                if en is None:
                    self.no += 1
                    en = Iz(self.no, t, Q, yk)
                    self.izler.append(en)
                else:
                    eski.remove(en)
                    en.koy(t, Q, yk)
                self._siniflandir(en, t)
                if en.tur:
                    maske[k] = True
        self.izler = [z for z in self.izler if z.kayip <= (12 if z.tur else 4)]
        return maske

    def _kayan(self, ilk, son):
        """Tur 5: yol kenarindaki korkulukta lidar halkalarinin izi kamyonla birlikte kayar ve kosan insana benzer. Yolun disinda, kenara paralel giden sey yola girmiyor: hareketli sayma."""
        d = self.h.disari(np.array([ilk, son]))
        return bool(d[1] > -0.3 and abs(d[1] - d[0]) < 0.25 * float(np.hypot(*(np.asarray(son) - ilk))))

    def _kosuyor(self, z, t):
        """Kucuk bir sey son 0,45 sn'de hep ayni yone, 1,6 m/s'den hizli gittiyse kosan insandir; 1,25 sn'lik pencere beklenmez."""
        q = [u for u in z.gec if t - u[0] <= 0.45]
        tepe = max(z.yler)                                              # "tepe" omur boyu en buyuk deger: duvar dibinde duran insan duvarla birlesince insandan uzun gorunuyordu
        if len(q) < 4 or z.boy > 1.35 or z.yuk is not None and not 0.6 < tepe <= 2.1:
            return False
        X = np.array([u[1] for u in q])
        d, dt = X[-1] - X[0], t - q[0][0]
        m = float(np.hypot(*d))
        if m < 0.55 or not 1.6 <= m / dt <= 5.5 or self._kayan(X[0], X[-1]):
            return False
        a = np.diff(X, axis=0)
        u = d / m
        if (a @ u < 0.04).any() or np.abs(a @ np.array([-u[1], u[0]])).max() > 0.2:
            return False
        z.v, z.har, z.oynadi, z.tur, z.durgun_t = d / dt, max(z.har, 3), True, "insan", t
        z.tepe = tepe
        return True

    def _siniflandir(self, z, t):
        if self.hizli and self._kosuyor(z, t):
            return
        g = [q for q in z.gec if t - q[0] <= 1.25]
        if len(g) >= 6 and t - g[0][0] > 0.55:
            dt = t - g[0][0]
            d = z.xy - g[0][1]
            v = d / dt
            B = np.array([q[2] for q in g])
            yol = float(np.hypot(*d))
            sabit = np.ptp(B) < 0.35 + 0.2 * B.mean()                   # gorunen boyu degismiyor (bakis acisi oyunu degil)
            ara = g[len(g) // 2]
            v1, v2 = (ara[1] - g[0][1]) / max(ara[0] - g[0][0], 1e-3), (z.xy - ara[1]) / max(t - ara[0], 1e-3)
            tutarli = np.hypot(*(v1 - v2)) < 0.6 * np.hypot(*v) + 0.25
            hareket = yol > (0.6 if z.boy < 1.3 else 0.9) and np.hypot(*v) > 0.55 and sabit and tutarli and z.boy < 6.5
            hareket = hareket and not (self.hizli and self._kayan(g[0][1], z.xy))
            z.har = min(z.har + 1, 8) if hareket else max(z.har - 1, 0)
            hareket = hareket and z.har >= 3                            # bir anlik titreme hareket sayilmaz
            z.v = 0.5 * z.v + 0.5 * v if hareket else 0.6 * z.v
            if hareket:
                z.durgun_t = t
                z.oynadi = z.oynadi or float(np.hypot(*(z.xy - z.xy0))) > 1.0      # titreyen direk 1 m gitmez
                z.tur = "insan" if z.boy <= INSAN_BOY + 0.2 and np.hypot(*v) < 3.2 and (z.yuk is None or 0.8 < z.tepe <= INSAN_YUK[1]) else "arac"
        else:
            hareket = False
        if z.tur is None and z.yuk is not None and z.kare >= 3 and z.boy <= INSAN_BOY and INSAN_YUK[0] <= z.yuk and z.tepe <= INSAN_YUK[1]:
            z.tur = "insan"                                             # duran insan olabilir
        if z.tur == "insan" and z.tepe > INSAN_YUK[1] and not (z.har >= 6 and z.boy < 1.0):
            z.tur = None                                                # insandan uzun: direk
        if z.tur == "arac" and self.h.disari(z.nokta).min() > -0.3:
            z.tur = None                                                # yola hic girmemis buyuk sey: cit, duvar, park etmis arac
        if z.tur and t - z.durgun_t > DURGUN_SINIR:
            z.tur = None                                                # artik duran engel say
            z.gec.clear()
            z.gec.append((t, z.xy.copy(), z.boy, z.nokta))
            z.kare = -10 ** 6                                           # ayni sey bir daha 'insan' sayilmasin

    def sinir(self, yol, i, v, t):
        """Surulen yolun ilerisinde insan/hareketli ile kesisme. -> (en cok hiz ya da None, neden: 'insan'/'arac'/None, uzaklik)"""
        L = [z for z in self.izler if z.tur and np.hypot(*(z.xy - yol.xy[i])) < MENZIL + 5]
        if not L:
            return None, None, None
        j = min(len(yol.xy) - 1, int(np.searchsorted(yol.s, yol.s[i] + 28.0)))
        ix = np.arange(i, j + 1, 3)
        S = yol.s[ix] - yol.s[i]
        c, s = np.cos(yol.aci[ix])[:, None], np.sin(yol.aci[ix])[:, None]
        T = S / max(abs(v), 2.0)
        en, ne, uz = None, None, None
        for z in L:
            pay = (PAY_INSAN if z.oynadi else PAY_DURAN) if z.tur == "insan" else PAY_ARAC
            Q = z.nokta[:: max(1, len(z.nokta) // 24)]
            vz = z.v if np.hypot(*z.v) > 0.25 else np.zeros(2)
            kes = np.zeros(len(ix), bool)
            yak = np.full(len(ix), 99.0)
            for k, dt in enumerate((0.0, -1.2, -0.4, 0.4, 1.2, 2.2)):
                ta = np.clip(T + dt, 0.0, 3.5) if k else np.zeros(len(ix))      # ilk deger: su anki yeri
                dx = Q[None, :, 0] + vz[0] * ta[:, None] - yol.xy[ix, 0][:, None]
                dy = Q[None, :, 1] + vz[1] * ta[:, None] - yol.xy[ix, 1][:, None]
                d = dikdortgen_uzaklik(dx * c + dy * s, -dx * s + dy * c, self.arac)[0].min(1)
                if k == 0:
                    yak = d
                    if z.tur == "arac" and np.hypot(*vz) > 0.25:                # giden arac: bulundugu yer bosalacak
                        continue
                kes |= d < pay
            if kes.any():
                u = float(S[np.nonzero(kes)[0][0]])
                h = math.sqrt(max(0.0, 2 * 1.6 * (u - DUR_ONCE)))
                if en is None or h < en:
                    en, ne, uz, self.son = h, z.tur, u, z
            elif z.tur == "insan" and yak[:max(2, len(yak) // 2)].min() < 2.5 and (en is None or en > YAVAS_INSAN):
                en, ne, uz = YAVAS_INSAN, None, None
        return en, ne, uz
