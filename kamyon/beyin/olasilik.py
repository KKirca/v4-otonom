"""Olasilikli rota: her "riskli yer" (bir binanin yola yakin oldugu nokta) icin kapali olma olasiligi tutulur, gorduukce guncellenir.

Kamyonun bildigi: haritadaki binalar, uydu isaretleri, modelin olculmus yanilma oranlari ve kendi gorduukleri. Gercek hasari BILMEZ.
  - Bina yikik mi: P_b (isaretten; bir yol kapali gorulurse 1'e, acik gorulurse asagi)
  - Yer kapali mi: p = P_b * pi  (pi: yikik bina bu yolu ne siklikla kapatir; S7 olcumunden)
Maliyet = sure + lam * p * (kapali cikarsa kaybedilecek sure). lam=0: uyduyu yok say; lam=1: beklenen sure.
Ters Dijkstra ile hedefe kalan sure butun parcalar icin bir kez hesaplanir; geri cikis yerleri de ayni tablodan karsilastirilir.
"""
import heapq
import math
import numpy as np
from beyin.rota import RotaServisi

V_DUZ, V_KAVSAK, V_GERI = 6.4, 3.2, 1.45     # m/s; tam suruslerden olculdu (araclar/uydu_yarisi.py kalibre)
BAK_SN = 5.0                                 # durma + 3 sn bakma + bildirme
GOR_M = 14.0                                 # engelden bu kadar once durulur (kamyonun arka dingiline gore)
SONSUZ = 1e9


class Yer:
    """Riskli yer: (parca, sira) listesi (iki yon), bina no, sinif 'kapat' / 'belirsiz'."""
    __slots__ = ("no", "bina", "sinif", "nokta", "x", "y", "aci")

    def __init__(self, no, bina, sinif, nokta, x, y, aci):
        self.no, self.bina, self.sinif, self.nokta, self.x, self.y, self.aci = no, bina, sinif, nokta, x, y, aci


PI = {"kapat": 0.50, "belirsiz": 0.09}       # yikik bina bu siniftaki yolu gercekten kapatma orani (YOL_KAPATMA.md 10)


class Graf:
    """Parca grafi, sureler ve dolanma sureleri. Harita + yasak donus basina bir kez kurulur."""

    def __init__(self, h, yasak=()):
        self.h, P = h, h.parcalar
        self.sonra = [[q for q in p.sonra if q not in yasak] for p in P]
        self.once = [[] for _ in P]
        for p in P:
            for q in self.sonra[p.no]:
                self.once[q].append(p.no)
        self.t = np.array([p.uz / (V_KAVSAK if p.kavsak else V_DUZ) for p in P])
        self._dol = {}

    def sure(self, p, i, j):
        q = self.h.parcalar[p]
        return (q.s[j] - q.s[i]) / (V_KAVSAK if q.kavsak else V_DUZ)

    def dolanma(self, p, sinir=400.0):
        """p'nin basina gelmisken p kapali cikarsa: geri geri cikip baska yoldan p'nin sonuna ulasmak kac sn fazla surer?"""
        if p in self._dol:
            return self._dol[p]
        P, hed = self.h.parcalar, set(self.sonra[p])
        ileri, geri, r = {}, {}, sinir
        yig = [(0.0, 1, k) for k in self.once[p]]                 # 1: k'nin SONUNDA duruyoruz, geri gidebiliriz; 0: q'nun BASINA geldik
        while yig:
            g, tur, q = heapq.heappop(yig)
            if g > sinir:
                break
            K = geri if tur else ileri
            if q in K:
                continue
            K[q] = g
            if not tur and q in hed:
                r = g
                break
            if tur:
                for z in self.sonra[q]:
                    if z != p and z not in ileri:
                        heapq.heappush(yig, (g + 3.0, 0, z))
                for z in self.once[q]:
                    if z not in geri:
                        heapq.heappush(yig, (g + P[q].uz / V_GERI, 1, z))
            else:
                for z in self.sonra[q]:
                    if z != p and z not in ileri:
                        heapq.heappush(yig, (g + self.t[q], 0, z))
        self._dol[p] = max(0.0, r - self.t[p])
        return self._dol[p]


class Inanc:
    """Bina ve yer olasiliklari."""

    def __init__(self, yerler, P_b, pi=PI):
        self.yer, self.P = yerler, np.array(P_b, float)
        self.pi = np.array([pi[y.sinif] for y in yerler]) if yerler else np.zeros(0)
        self.b = np.array([y.bina for y in yerler], int)
        self.gor = np.full(len(yerler), -1)                       # -1 bilinmiyor, 0 acik, 1 kapali
        self.surum = 0

    def kopya(self):
        k = Inanc.__new__(Inanc)
        k.yer, k.P, k.pi, k.b, k.gor, k.surum = self.yer, self.P.copy(), self.pi, self.b, self.gor.copy(), self.surum
        return k

    def p(self):
        q = self.P[self.b] * self.pi if len(self.yer) else np.zeros(0)
        return np.where(self.gor == 1, 1.0, np.where(self.gor == 0, 0.0, q))

    def gordu(self, y, kapali):
        if self.gor[y] == int(kapali):
            return
        self.gor[y] = int(kapali)
        b, pi = self.b[y], self.pi[y]
        self.P[b] = 1.0 if kapali else self.P[b] * (1 - pi) / max(1e-9, 1 - self.P[b] * pi)
        self.surum += 1


class YolInanci(Inanc):
    """Kapanma YOL basina (tur 3): etiketler yol basinadir. Yol = en cok 100 m'lik parca; 'kapat' sinifinda yikigi varsa pi, yalniz 'belirsiz' yikigi varsa pi_b olasilikla
    BIR kez kapanir, yeri o binalardan birinin onudur. yol: her Yer'in yol numarasi. Gorulenler bina olasiligina yol yol islenir (inanc yayilimi: her yol oburlerinin dedigini kullanir)."""

    def __init__(self, yerler, P_b, yol, pi):
        super().__init__(yerler, P_b, {"kapat": pi, "belirsiz": PI["belirsiz"]})
        self.yol, self.P0 = np.asarray(yol, int), self.P.copy()
        self.n = int(self.yol.max()) + 1 if len(self.yol) else 0
        self.sert_ = np.array([y.sinif == "kapat" for y in yerler], bool)
        self.pk, self.pb = pi, PI["belirsiz"]
        self.uye = [[] for _ in range(self.n)]
        for i, r in enumerate(self.yol):
            self.uye[r].append(i)
        self.etki = {}                                            # yol -> {bina: log olabilirlik orani}

    def kopya(self):
        k = YolInanci.__new__(YolInanci)
        k.__dict__.update(self.__dict__)
        k.P, k.gor, k.etki = self.P.copy(), self.gor.copy(), {r: dict(e) for r, e in self.etki.items()}
        return k

    def _yer_p(self, P, sert, yol, n):
        """P: yer basina bina yikik olasiligi -> yer basina 'yol TAM BURADA kapali' olasiligi (gorulenlerden once)."""
        L = np.log1p(-np.minimum(P, 1 - 1e-9))
        A = 1 - np.exp(np.bincount(yol, L * sert, n))
        B = 1 - np.exp(np.bincount(yol, L * ~sert, n))
        a, b = np.bincount(yol, P * sert, n), np.bincount(yol, P * ~sert, n)
        return np.where(sert, (self.pk * A / np.maximum(a, 1e-12))[yol], (self.pb * (1 - A) * B / np.maximum(b, 1e-12))[yol]) * P

    def _bosluk(self, r):
        """r yolunun kendi dedigi cikarilmis bina olasiliklari (r'nin yerleri icin)."""
        u = self.uye[r]
        P = self.P[self.b[u]]
        e = self.etki.get(r)
        if e:
            l = np.log(np.maximum(P, 1e-12) / np.maximum(1 - P, 1e-12)) - np.array([e.get(int(b), 0.0) for b in self.b[u]])
            P = 1 / (1 + np.exp(-l))
        return P

    def p(self):
        if not len(self.yer):
            return np.zeros(0)
        q = self._yer_p(self.P[self.b], self.sert_, self.yol, self.n)
        for r in np.unique(self.yol[self.gor >= 0]):
            u = np.array(self.uye[r])
            g = self.gor[u]
            if (g == 1).any():
                q[u] = g == 1
                continue
            z = self._yer_p(self._bosluk(r), self.sert_[u], np.zeros(len(u), int), 1)
            q[u] = np.where(g == 0, 0.0, z / max(1e-9, 1 - z[g == 0].sum()))
        return np.clip(q, 0.0, 1.0)

    def gordu(self, y, kapali):
        if self.gor[y] == int(kapali):
            return
        r = int(self.yol[y])
        u = np.array(self.uye[r])
        P = self._bosluk(r)
        self.gor[y] = int(kapali)
        g, s, sifir = self.gor[u], self.sert_[u], np.zeros(len(u), int)

        def olabilirlik(Q):
            z = self._yer_p(Q, s, sifir, 1)
            return max(1e-9, z[g == 1].sum() if (g == 1).any() else 1 - z[g == 0].sum())
        eski, yeni = self.etki.get(r, {}), {}
        for b in np.unique(self.b[u]):
            m = self.b[u] == b
            a, k = P.copy(), P.copy()
            a[m], k[m] = 1 - 1e-6, 1e-6
            yeni[int(b)] = float(np.clip(math.log(olabilirlik(a) / olabilirlik(k)), -8, 8))
            q = self.P[b]
            l = math.log(max(q, 1e-12) / max(1 - q, 1e-12)) + yeni[int(b)] - eski.get(int(b), 0.0)
            self.P[b] = 1 / (1 + math.exp(-l))
        self.etki[r] = yeni
        self.surum += 1


def kalan(G, hedefler, engel, risk):
    """Ters Dijkstra. engel: {parca: [kapali sira]}; risk: {parca: [(sira, sn)]}. -> V (parcanin BASINDAN hedefe sn), sonraki parca (-1: hedef bu parcada)"""
    n = len(G.t)
    V, S = np.full(n, SONSUZ), np.full(n, -2)
    yig = []
    for p, i in hedefler:
        if i > 0 and not any(k <= i for k in engel.get(p, ())):
            g = G.sure(p, 0, i) + sum(r for k, r in risk.get(p, ()) if k <= i)
            if g < V[p]:
                V[p], S[p] = g, -1
                heapq.heappush(yig, (g, p))
    bitti = np.zeros(n, bool)
    while yig:
        g, p = heapq.heappop(yig)
        if bitti[p]:
            continue
        bitti[p] = True
        for q in G.once[p]:
            if bitti[q] or q in engel:
                continue
            w = g + G.t[q] + (sum(r for _, r in risk[q]) if q in risk else 0.0)
            if w < V[q]:
                V[q], S[q] = w, p
                heapq.heappush(yig, (w, q))
    return V, S


class OlasilikServisi(RotaServisi):
    """RotaServisi ile ayni arayuz (beyin farki bilmez). uz: maliyet esdegeri metre (sn * V_DUZ)."""

    def __init__(self, harita, inanc, bildirim_yolu=None, yasak=(), lam=1.0, graf=None, sert=()):
        super().__init__(harita, bildirim_yolu, yasak)
        self.G, self.I, self.lam, self.sert = graf or Graf(harita, self.yasak), inanc, lam, set(sert)
        self._yasak_n, self._V, self.sayac = len(self.yasak), {}, 0
        self.nokta = {}                                           # parca -> [(sira, yer no)]
        for y in inanc.yer:
            for p, i in y.nokta:
                self.nokta.setdefault(p, []).append((i, y.no))

    def bildir(self, t, x, y, aci, bosluk, kare, neden="gececek yer yok"):
        b = super().bildir(t, x, y, aci, bosluk, kare, neden)
        d = [(math.hypot(q.x - x, q.y - y), q.no) for q in self.I.yer if abs(q.x - x) < 14 and abs(q.y - y) < 14 and abs(math.cos(q.aci - aci)) > 0.8]
        if d:                                                     # gorulen engel hangi riskli yerdeydi?
            self.I.gordu(min(d)[1], True)
        self.sayac += 1
        return b

    def gecti(self, p, i):
        """Kamyon p parcasinin i noktasini gecti: oradaki riskli yerler acikmis. Yanlis kapatilmis yol boyle acilir."""
        for k, y in self.nokta.get(p, ()):
            if k <= i and self.I.gor[y] == -1:
                self.I.gordu(y, False)

    def gectim(self, x, y, aci):
        """Tam suruste her adim cagirilir: gecip arkada biraktigi riskli yerler acikmis."""
        if not self.I.yer:
            return
        if not hasattr(self, "_xy"):
            from scipy.spatial import cKDTree
            self._xy = np.array([(q.x, q.y) for q in self.I.yer])
            self._agac = cKDTree(self._xy)
        c, s = math.cos(aci), math.sin(aci)
        for k in self._agac.query_ball_point((x, y), 9.0):
            if self.I.gor[k] == -1:
                dx, dy = self._xy[k] - (x, y)
                if -9.0 < dx * c + dy * s < -3.0 and abs(-dx * s + dy * c) < 4.5 and abs(math.cos(self.I.yer[k].aci - aci)) > 0.8:
                    self.I.gordu(k, False)

    def tablo(self, hedefler, lam=None, inanc=None):
        lam, I = self.lam if lam is None else lam, inanc or self.I
        if len(self.yasak) != self._yasak_n:                      # kamyonun donemedigi yeni baglanti ogrenildi
            self.G, self._yasak_n, self._V = Graf(self.h, self.yasak), len(self.yasak), {}
        a = (tuple(hedefler), lam, I.surum, self.sayac, id(I))
        if a not in self._V:
            pr = I.p()
            engel = {p: list(k) for p, k in self.kapali.items()}
            risk = {}
            for p, L in self.nokta.items():
                for i, y in L:
                    if pr[y] >= 0.999 or (y in self.sert and I.gor[y] == -1):
                        engel.setdefault(p, []).append(i)
                    elif lam > 0 and pr[y] > 1e-4:
                        q = self.h.parcalar[p]
                        kayip = BAK_SN + q.s[i] / V_GERI + min(self.G.dolanma(p), 300.0)
                        risk.setdefault(p, []).append((i, lam * pr[y] * kayip))
            if len(self._V) > 40:
                self._V.clear()
            self._V[a] = (*kalan(self.G, hedefler, engel, risk), engel, risk)
        return self._V[a]

    def rota(self, bas, hedefler):
        V, S, engel, risk = self.tablo(hedefler)
        return self._izle(bas, hedefler, V, S, engel, risk)

    def _izle(self, bas, hedefler, V, S, engel, risk):
        p0, i0 = bas
        ek = lambda i, j: sum(r for k, r in risk.get(p0, ()) if i <= k and (j is None or k <= j))
        for i in sorted(i for p, i in hedefler if p == p0 and i > i0):
            if not any(i0 <= k <= i for k in engel.get(p0, ())):
                return {"parcalar": [p0], "bas": i0, "son": i, "uz": (self.G.sure(p0, i0, i) + ek(i0, i)) * V_DUZ}
        if any(k >= i0 for k in engel.get(p0, ())):
            return None
        q = min(self.G.sonra[p0], key=lambda z: V[z], default=None)
        if q is None or V[q] >= SONSUZ:
            return None
        t = self.G.sure(p0, i0, len(self.h.parcalar[p0].s) - 1) + ek(i0, None) + V[q]
        yol = [p0]
        while q >= 0:
            yol.append(int(q))
            if len(yol) > 3000:
                return None
            q = S[q]
        son = min(i for p, i in hedefler if p == yol[-1] and not any(k <= i for k in engel.get(p, ())))
        return {"parcalar": yol, "bas": i0, "son": son, "uz": float(t * V_DUZ)}
