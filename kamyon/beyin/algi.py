"""Algi: lidar noktalari -> yol icindekiler -> hucreler -> 5 ardisik karede gorulen engel -> kumeleme (DBSCAN).

Fikir AESK LidarTracker / Barriers'tan (gorulme sayaci, uzun sure gorunmezse silme); kod bagimsiz yazildi.
"""
import math
import numpy as np
from scipy.spatial import cKDTree
from beyin.yatan import Yatan

HUCRE = 0.25
ESIK = 5             # engel saymak icin ardisik kare
SIL = 15             # gorunmesi gerekirken bu kadar kare gorunmezse sil
YOL_PAYI = 0.4       # yol kenarinin bu kadar disina kadar olan noktalar da tutulur
ALCAK_EN_AZ = 0.12   # bundan alcagin ustunden gecilir (Asama 17); 10 cm'lik parca bilerek engel sayilmaz
SAY8 = 5             # tur 5: son 8 taramanin en az bu kadarinda gorulen hucre engeldir
ALCAK_KENAR = 0.19   # tur 5: yol kenarina 1,3 m'den yakinken alcak engelin en az yuksekligi (kaldirim 12-15 cm)
KOR_YARI = 3.5       # lidarin bu kadar yakinindaki hucre icin "gorunmedi" denmez


class Algi:
    def __init__(self, harita, arac, lidar_ileri=None, esik=ESIK, say8=False, yatan=False, perde=False):
        self.h, self.arac, self.esik = harita, arac, esik
        self.lidar_ileri = (arac.on - arac.arka) / 2 if lidar_ileri is None else lidar_ileri
        self.H = {}                      # hucre -> [ardisik, kayip, x, y, toplam gorulme]
        self.suphe = np.zeros((0, 2))    # bu karede gorulen ama dogrulanmamis noktalar
        self._engel = np.zeros((0, 2))
        self.surum, self.kay = 0, np.zeros(2)
        self.tum = np.zeros((0, 2))      # son taramadaki BUTUN noktalar (yol disi dahil); yalniz manevra kullanir
        self.say8, self.bit = say8, {}   # tur 5: hucre -> son 8 taramanin gorulme bitleri
        self.yatan_acik = yatan          # tur 5: "yatan insan olabilir" (beyin/yatan.py)
        self.yatan = Yatan(harita) if yatan or perde else None      # noktalari iki parca da kullanir
        self.alcak = {}                  # hucre -> [gorulme, x, y, en yuksek, ilk uzaklik]; 10-30 cm'lik enkaz

    def kaydir(self, d):
        """Kamyonun haritadaki yeri d kadar duzeltildi: ona gore olculmus engeller de o kadar kayar."""
        self.kay += d
        if np.hypot(*self.kay) < 0.04:
            return
        H = {}
        for h in self.H.values():
            q = [h[0], h[1], h[2] + self.kay[0], h[3] + self.kay[1], h[4]]
            k = (int(math.floor(q[2] / HUCRE)), int(math.floor(q[3] / HUCRE)))
            if k not in H or H[k][0] < q[0]:
                H[k] = q
        if self.say8:                                             # goruntuyle birlikte gorulme gecmisi de tasinir
            B = {}
            for k0, h in self.H.items():
                q = (int(math.floor((h[2] + self.kay[0]) / HUCRE)), int(math.floor((h[3] + self.kay[1]) / HUCRE)))
                B[q] = B.get(q, 0) | self.bit.get(k0, 0)
            self.bit = B
        if self.yatan is not None:
            self.yatan.kaydir(self.kay)
        self.H = H
        if len(self._engel):
            self._engel = self._engel + self.kay
        if self.alcak:
            for z in self.alcak.values():
                z[1] += self.kay[0]
                z[2] += self.kay[1]
            if getattr(self, "_alcak_e", None) is not None:
                self._alcak_e = self._alcak_e + self.kay
        self.kay = np.zeros(2)

    def alcak_guncelle(self, x, y, aci, A):
        """Alcak noktalar (x,y,h). Yolun icinde (kaldirimdan 35 cm iceride), en az 3 noktali ve 12 cm'den yuksek kumeler; 4 taramada gorulunce engel olur.
        Yaklasinca gorunmez (lidarin altinda kalir), bu yuzden 'gorunmedi' diye SILINMEZ. -> yeni dogrulanan engeller [(x, y, h, uzaklik)]"""
        yeni = []
        if not len(A):
            return yeni
        c, s = math.cos(aci), math.sin(aci)
        D = np.c_[x + A[:, 0] * c - A[:, 1] * s, y + A[:, 0] * s + A[:, 1] * c]
        ic = (self.h.disari_alt(D) < -0.35) & (A[:, 0] > self.arac.on + 0.3) & (A[:, 0] < self.arac.on + 14)      # kose: kaldirimin yeri belirsiz, sayma
        kenar = ic & (self.h.disari_alt(D) > -1.3)                  # yol kenarina yakin: kaldirim olabilir (konum birkac desimetre yanlis olabilir)
        if kenar.any():
            # kaldirimin arkasi da yuksektir, enkazin arkasi yine yol duzeyidir: ayni dogrultuda 0,5-2 m geride yuksek nokta varsa kaldirim say
            o = np.array([self.arac.on, 0.0])
            V = A[:, :2] - o
            r = np.hypot(V[:, 0], V[:, 1])
            for i in np.nonzero(kenar)[0]:
                u = V[i] / max(r[i], 1e-6)
                ileri, yan = V @ u - r[i], np.abs(-V[:, 0] * u[1] + V[:, 1] * u[0])
                if ((ileri > 0.5) & (ileri < 2.0) & (yan < 0.4)).sum() >= 4:
                    ic[i] = False
        D, H = D[ic], A[ic, 2]
        if self.yatan is not None:
            self.yatan.ekle(D, H)
        if len(D) < 3:
            return yeni
        t = cKDTree(D)
        komsu = np.array([len(q) for q in t.query_ball_point(D, 0.35)])
        tepe = np.array([H[q].max() for q in t.query_ball_point(D, 0.35)])
        ok = komsu >= 3
        gor = {}
        for p, h in zip(D[ok], tepe[ok]):
            gor.setdefault((int(math.floor(p[0] / HUCRE)), int(math.floor(p[1] / HUCRE))), (p, h))
        for (i, j), (p, h) in gor.items():
            k = next((q for q in ((i + a, j + b) for a in (0, -1, 1) for b in (0, -1, 1)) if q in self.alcak), None)
            if k is None:
                self.alcak[(i, j)] = [1, p[0], p[1], h, math.hypot(p[0] - x, p[1] - y)]
                continue
            z = self.alcak[k]
            z[0] += 1
            z[3] = max(z[3], h)
            if z[0] >= 4 and len(z) == 5 and z[3] >= self._alcak_sinir(z):       # birkac taramanin en yuksegi: tek halka cismin alt yarisina denk gelebilir
                z.append(True)
                yeni.append((z[1], z[2], z[3], math.hypot(z[1] - x, z[2] - y) - self.arac.on))
                E = np.array([(q[1], q[2]) for q in self.alcak.values() if len(q) == 6])
                self._alcak_e = E
                self.surum += 1
        return yeni

    def _alcak_sinir(self, z):
        return ALCAK_KENAR if self.yatan_acik and self.h.disari_alt(np.array([[z[1], z[2]]]))[0] > -1.3 else ALCAK_EN_AZ

    def perde(self):
        """Yolun icindeki, 1,2 m'den yuksek ve en az 0,8 m genis dogrulanmis cisimler: arkasi gorunmez (tur 5)."""
        if self.yatan is None or not len(self._engel):
            return np.zeros((0, 2))
        T = np.array([(q[1], q[2]) for q in self.yatan.T.values() if q[3] >= 1.2 and q[0] >= 3])
        if not len(T):
            return T.reshape(0, 2)
        T = T[(self.h.disari(T) < -0.2) & (cKDTree(self._engel).query(T)[0] < 0.45)]
        if len(T) < 3:
            return T[:0]
        t = cKDTree(T)
        return T[[np.ptp(T[k], axis=0).max() >= 0.8 for k in t.query_ball_point(T, 1.5)]]

    def supheli(self):
        """Yolda, en az 2 taramada gorulmus ama henuz engel sayilmamis noktalar (tur 5)."""
        L = [(h[2], h[3]) for k, h in self.H.items() if h[0] < self.esik and bin(self.bit.get(k, 0)).count("1") >= 2] + [(z[1], z[2]) for z in self.alcak.values() if len(z) == 5 and z[0] >= 2 and z[3] >= self._alcak_sinir(z)]
        return np.array(L) if L else np.zeros((0, 2))

    def guncelle(self, x, y, aci, P, yuk=None):
        a = self.arac
        c, s = math.cos(aci), math.sin(aci)
        dis = ~((P[:, 0] > -a.arka - 0.15) & (P[:, 0] < a.on + 0.15) & (np.abs(P[:, 1]) < a.genislik / 2 + 0.15))
        P = P[dis]
        yuk = yuk[dis] if yuk is not None else None
        D = np.c_[x + P[:, 0] * c - P[:, 1] * s, y + P[:, 0] * s + P[:, 1] * c]
        self.tum = D
        yolda = self.h.disari(D) < YOL_PAYI if len(D) else np.zeros(0, bool)
        Y = D[yolda]
        # her yone en yakin olcum: gorunmesi gereken hucreyi anlamak icin
        n = 720
        menzil = np.full(n, 40.0)
        o = np.array([x + self.lidar_ileri * c, y + self.lidar_ileri * s])
        if len(D):
            v = D - o
            b = (np.arctan2(v[:, 1], v[:, 0]) / (2 * math.pi) * n).astype(int) % n
            np.minimum.at(menzil, b, np.hypot(v[:, 0], v[:, 1]))
        gor = {}
        for q in Y:
            gor.setdefault((int(math.floor(q[0] / HUCRE)), int(math.floor(q[1] / HUCRE))), q)
        komsu = {(i + a_, j + b_) for i, j in gor for a_ in (-1, 0, 1) for b_ in (-1, 0, 1)}
        for k, q in gor.items():
            if k not in self.H:
                self.H[k] = [0, 0, q[0], q[1], 0]
        degisti = False
        if self.H:
            K = list(self.H.items())
            M = np.array([(h[2], h[3]) for _, h in K]) - o
            r = np.hypot(M[:, 0], M[:, 1])
            b = (np.arctan2(M[:, 1], M[:, 0]) / (2 * math.pi) * n).astype(int)
            g = np.minimum(np.minimum(menzil[b % n], menzil[(b - 1) % n]), menzil[(b + 1) % n])
            gorunmeli = (r < 36) & (r > KOR_YARI + a.uzunluk / 2) & (g > r + 0.7)
            for (k, h), z in zip(K, gorunmeli) if self.say8 else ():
                if k in komsu:
                    b = self.bit[k] = (self.bit.get(k, 0) << 1 | 1) & 255
                    h[4] += 1
                    h[1] = 0
                elif z:
                    b = self.bit[k] = self.bit.get(k, 0) << 1 & 255
                    h[1] += 1
                else:
                    continue
                n = bin(b).count("1")
                if h[0] < self.esik:                             # henuz engel degil
                    if n >= SAY8:
                        h[0], degisti = self.esik, True
                    elif not n:
                        del self.H[k], self.bit[k]
                    else:
                        h[0] = n
                elif h[1] >= SIL:
                    del self.H[k], self.bit[k]
                    degisti = True
            for (k, h), z in zip(K, gorunmeli) if not self.say8 else ():
                if k in komsu:
                    h[0] += 1
                    h[4] += 1
                    h[1] = 0
                    degisti |= h[0] == self.esik
                elif z:
                    h[1] += 1
                    if h[0] < self.esik:
                        del self.H[k]
                    elif h[1] >= SIL:
                        del self.H[k]
                        degisti = True
        if degisti:
            self.surum += 1
            E = [(h[2], h[3]) for h in self.H.values() if h[0] >= self.esik]
            self._engel = np.array(E) if E else np.zeros((0, 2))
        if self.yatan is not None:
            self.yatan.ekle(Y, None if yuk is None else yuk[yolda])
            if self.yatan_acik:
                self.yatan.kur(self._engel, self.alcak)
        if len(Y) and len(self._engel):
            u, _ = cKDTree(self._engel).query(Y)
            self.suphe = Y[u > 0.7]
        else:
            self.suphe = Y
        if self.say8 and len(self.suphe):                        # tur 5: karsidan gelen arac cok noktalidir ya da ust uste gorulur; tek tuk nokta ve yol kenarindaki korkuluk degil (CARLA'da bos yerde bekletiyordu)
            S = self.suphe[self.h.disari(self.suphe) < -0.1]
            if len(S):
                cok = np.array([len(q) for q in cKDTree(S).query_ball_point(S, 0.8)]) >= 3
                eski = np.array([bin(self.bit.get((int(math.floor(x_ / HUCRE)), int(math.floor(y_ / HUCRE))), 0)).count("1") >= 3 for x_, y_ in S])
                S = S[cok | eski]
            self.suphe = S

    @property
    def engel(self):
        """Dogrulanmis engel noktalari (dunya ekseni). Tur 5: yatan insan olabilecek cisimlerin cevresindeki 0,8 m'lik halka da doludur."""
        E = self.engel_ham
        return np.vstack([E, self.yatan.halka]) if self.yatan is not None and len(self.yatan.halka) else E

    @property
    def engel_ham(self):
        return np.vstack([self._engel, self._alcak_e]) if getattr(self, "_alcak_e", None) is not None else self._engel

    def kumeler(self, eps=0.9):
        """[{'merkez', 'nokta', 'kare'}]"""
        if not len(self._engel):
            return []
        from sklearn.cluster import DBSCAN
        E = [(h[2], h[3], h[4]) for h in self.H.values() if h[0] >= self.esik]
        E = np.array(E)
        l = DBSCAN(eps=eps, min_samples=1).fit_predict(E[:, :2])
        return [{"merkez": E[l == i, :2].mean(0), "nokta": E[l == i, :2], "kare": int(E[l == i, 2].max())} for i in range(l.max() + 1)]
