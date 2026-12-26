"""Algi: lidar noktalari -> yol icindekiler -> hucreler -> 5 ardisik karede gorulen engel -> kumeleme (DBSCAN).

Fikir AESK LidarTracker / Barriers'tan (gorulme sayaci, uzun sure gorunmezse silme); kod bagimsiz yazildi.
"""
import math
import numpy as np
from scipy.spatial import cKDTree

HUCRE = 0.25
ESIK = 5             # engel saymak icin ardisik kare
SIL = 15             # gorunmesi gerekirken bu kadar kare gorunmezse sil
YOL_PAYI = 0.4       # yol kenarinin bu kadar disina kadar olan noktalar da tutulur
ALCAK_EN_AZ = 0.12   # bundan alcagin ustunden gecilir (Asama 17); 10 cm'lik parca bilerek engel sayilmaz
KOR_YARI = 3.5       # lidarin bu kadar yakinindaki hucre icin "gorunmedi" denmez


class Algi:
    def __init__(self, harita, arac, lidar_ileri=None, esik=ESIK):
        self.h, self.arac, self.esik = harita, arac, esik
        self.lidar_ileri = (arac.on - arac.arka) / 2 if lidar_ileri is None else lidar_ileri
        self.H = {}                      # hucre -> [ardisik, kayip, x, y, toplam gorulme]
        self.suphe = np.zeros((0, 2))    # bu karede gorulen ama dogrulanmamis noktalar
        self._engel = np.zeros((0, 2))
        self.surum, self.kay = 0, np.zeros(2)
        self.tum = np.zeros((0, 2))      # son taramadaki BUTUN noktalar (yol disi dahil); yalniz manevra kullanir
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
            if z[0] >= 4 and z[3] >= ALCAK_EN_AZ and len(z) == 5:       # birkac taramanin en yuksegi: tek halka cismin alt yarisina denk gelebilir
                z.append(True)
                yeni.append((z[1], z[2], z[3], math.hypot(z[1] - x, z[2] - y) - self.arac.on))
                E = np.array([(q[1], q[2]) for q in self.alcak.values() if len(q) == 6])
                self._alcak_e = E
                self.surum += 1
        return yeni

    def guncelle(self, x, y, aci, P):
        a = self.arac
        c, s = math.cos(aci), math.sin(aci)
        dis = ~((P[:, 0] > -a.arka - 0.15) & (P[:, 0] < a.on + 0.15) & (np.abs(P[:, 1]) < a.genislik / 2 + 0.15))
        P = P[dis]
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
            for (k, h), z in zip(K, gorunmeli):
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
        if len(Y) and len(self._engel):
            u, _ = cKDTree(self._engel).query(Y)
            self.suphe = Y[u > 0.7]
        else:
            self.suphe = Y

    @property
    def engel(self):
        """Dogrulanmis engel noktalari (dunya ekseni)."""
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
