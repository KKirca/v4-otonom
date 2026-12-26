"""Ileri-geri manevra: Hibrit A* (tur 3, C1).

KAYNAK: Kuzey'in sim/planla.py dosyasindaki `hibrit`, `_uzaklik_alani`, `_geri_topla` ve `uygunluk` (github.com/Meyusun/disaster-routing, dal otonom-kamyon, 041598a).
Bizim haritaya uyarlandi: engel = Algi noktalari (0,2 m izgarada uzaklik donusumu), yol kenari = Harita.disari. Yol kenari tekerle degil govdeyle de olculebilir (govde=True).
"""
import heapq
import math
import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from beyin import yol as Y

GRID = 0.2


def aci(a):
    return (np.asarray(a) + np.pi) % (2 * np.pi) - np.pi


class Yer:
    """Cevredeki engel uzakligi ve yol kenari; poz dizileri icin (engele bosluk, yol disina tasma)."""

    def __init__(self, h, arac, E, x, y, bolge=34.0, govde_izin=0.0, gecit=0.0, yol_engel=None, poz=None):
        """govde_izin: govdenin koseleri yol disina tekerlerden bu kadar cok sarkabilir (cisimlere yine degemez).
        gecit: > 0 ise yol_engel'in yanindaki, bu capta bir dairenin sigmadigi yol yeri de dolu sayilir (tur 4 e; fikir Kuzey'in sim/algi.py `_dar`)."""
        self.h, self.a, self.izin = h, arac, govde_izin
        n = self.n = int(2 * (bolge + 8) / GRID)
        self.kok = np.array([x, y]) - (bolge + 8)
        d = np.zeros((n, n), bool)
        if gecit and yol_engel is not None and len(yol_engel):
            N = self._dar(yol_engel, gecit, poz)
            E = np.vstack([E, N]) if len(E) else N
        if len(E):
            q = np.floor((E - self.kok) / GRID).astype(int)
            q = q[((q >= 0) & (q < n)).all(1)]
            d[q[:, 0], q[:, 1]] = True
        self.u = (distance_transform_edt(~d) * GRID - GRID / 2).astype("float32") if d.any() else np.full((n, n), 30.0, "float32")
        k = 7                                                     # govdeyi orten daireler
        b = arac.uzunluk / k
        self.L, self.r = -arac.arka + b * (np.arange(k) + 0.5), float(np.hypot(arac.genislik / 2, b / 2))
        w = arac.genislik / 2
        self.kose = np.array([(arac.on, w), (arac.on, -w), (-arac.arka, w), (-arac.arka, -w), (arac.dingil / 2, w), (arac.dingil / 2, -w)])
        t = w - 0.2                                               # tekerin dis yani
        self.teker = np.array([(0.0, t), (0.0, -t), (arac.dingil, t), (arac.dingil, -t)])

    def _dar(self, E, gecit, poz, g=0.1):
        """Yolda, engelin yakininda, `gecit` capli dairenin sigmadigi yerler (N,2). Kamyonun su an uzerinde durdugu yer sayilmaz: oradan cikabilmeli."""
        bas, son = self.kok, self.kok + self.n * GRID
        E = E[((E > bas) & (E < son)).all(1)]
        if not len(E):
            return np.zeros((0, 2))
        a, b = np.maximum(E.min(0) - 2 * gecit, bas), np.minimum(E.max(0) + 2 * gecit, son)
        m = np.maximum(np.ceil((b - a) / g).astype(int), 1)
        P = np.stack(np.meshgrid(a[0] + (np.arange(m[0]) + 0.5) * g, a[1] + (np.arange(m[1]) + 0.5) * g, indexing="ij"), -1)
        o = np.ones(tuple(m), bool)
        i = np.clip(((E - a) / g).astype(int), 0, m - 1)
        o[i[:, 0], i[:, 1]] = False
        de, dy = distance_transform_edt(o) * g, -self.h.disari(P)
        r = gecit / 2 - g / 2                                     # yarim hucre: tam 3,1 m'lik yer kapanmasin
        merkez = np.minimum(de, dy) >= r
        sigan = distance_transform_edt(~merkez) * g <= r + g / 2 if merkez.any() else np.zeros(tuple(m), bool)
        dar = (dy > 0) & ~sigan & (de < gecit)
        if poz is not None:
            c, s = math.cos(poz[2]), math.sin(poz[2])
            u, v = (P[..., 0] - poz[0]) * c + (P[..., 1] - poz[1]) * s, -(P[..., 0] - poz[0]) * s + (P[..., 1] - poz[1]) * c
            dar &= ~((u > -self.a.arka - 1.0) & (u < self.a.on + 1.0) & (np.abs(v) < self.a.genislik / 2 + 0.6))
        return P[dar]

    def engel(self, X, Yy):
        i = (X - self.kok[0]) / GRID - 0.5
        j = (Yy - self.kok[1]) / GRID - 0.5
        i, j = np.clip(i, 0, self.n - 1.001), np.clip(j, 0, self.n - 1.001)
        a, b = i.astype(int), j.astype(int)
        f, g = i - a, j - b
        u = self.u
        return u[a, b] * (1 - f) * (1 - g) + u[a + 1, b] * f * (1 - g) + u[a, b + 1] * (1 - f) * g + u[a + 1, b + 1] * f * g

    def govde_disi(self, x, y, t):
        """Govdenin yol disina tasmasi (izin sayilmadan)."""
        c, s, K = np.cos(t)[..., None], np.sin(t)[..., None], self.kose
        return self.h.disari(np.stack([x[..., None] + c * K[:, 0] - s * K[:, 1], y[..., None] + s * K[:, 0] + c * K[:, 1]], -1)).max(-1)

    def uygun(self, x, y, t):
        c, s = np.cos(t)[..., None], np.sin(t)[..., None]
        e = self.engel(x[..., None] + c * self.L, y[..., None] + s * self.L).min(-1) - self.r
        dis = lambda K: self.h.disari(np.stack([x[..., None] + c * K[:, 0] - s * K[:, 1], y[..., None] + s * K[:, 0] + c * K[:, 1]], -1)).max(-1)
        d = dis(self.kose) - self.izin
        return e, np.maximum(d, dis(self.teker)) if self.izin else d


def hibrit(bas, hedef, yer, h=0.5, aci_n=72, adim=1.0, sinir=15000, pay=0.25, tasma=0.05, yanal_tol=0.5, yon_tol=math.radians(10), geri_ceza=2.0, degis_ceza=4.0, bolge=30.0, ileri_bitir=True):
    """bas: (x, y, aci); hedef: (N, 3) pozlar, birine varmak yeter. -> [(Yol, geri mi), ...] ya da None"""
    A = yer.a
    hedef = np.atleast_2d(np.asarray(hedef, float))
    m = int(2 * bolge / h)
    x0, y0 = bas[0] - bolge, bas[1] - bolge
    gx, gy = np.meshgrid(x0 + (np.arange(m) + 0.5) * h, y0 + (np.arange(m) + 0.5) * h, indexing="ij")
    acik = (yer.engel(gx, gy) > A.genislik / 2 - 0.05) & (yer.h.disari(np.stack([gx, gy], -1)) < -A.genislik / 2 + 0.55)
    hi, hj = ((hedef[:, 0] - x0) / h).astype(int), ((hedef[:, 1] - y0) / h).astype(int)
    ic = (hi >= 0) & (hj >= 0) & (hi < m) & (hj < m)
    if not ic.any():
        return None
    hedef, hi, hj = hedef[ic], hi[ic], hj[ic]
    H = _uzaklik_alani(acik, hi, hj, h)
    b0 = int(bolge / h)
    if not np.isfinite(H[b0 - 1:b0 + 2, b0 - 1:b0 + 2]).any():
        return None
    km = 0.95 * A.egrilik
    kler = np.array([-km, -km / 2, 0, km / 2, km])
    K, yonler = np.r_[kler, kler], np.r_[np.ones(5), -np.ones(5)]
    ara = np.array([0.5, 1.0]) * adim
    e0, d0 = (float(q[0]) for q in yer.uygun(np.array([bas[0]]), np.array([bas[1]]), np.array([bas[2]])))
    pe, pd = min(pay, max(e0 - 0.03, -0.12)), max(tasma, d0 + 0.03)      # zaten yakinsa daha cok yaklasamaz, uzaklasabilir

    def anahtar(x, y, t, d):
        return (int((x - x0) / h), int((y - y0) / h), int(round(t / (2 * np.pi) * aci_n)) % aci_n, d)
    dug, yig, en, kapali, say = [(bas[0], bas[1], bas[2], 0, -1, 0.0, 0.0)], [(0.0, 0)], {anahtar(*bas, 0): 0.0}, set(), 0
    while yig and say < sinir:
        _, n = heapq.heappop(yig)
        x, y, t, d, _, k_once, g = dug[n]
        a = anahtar(x, y, t, d)
        if a in kapali:
            continue
        kapali.add(a)
        say += 1
        dx, dy = hedef[:, 0] - x, hedef[:, 1] - y
        yanal, boyuna = np.abs(-np.sin(hedef[:, 2]) * dx + np.cos(hedef[:, 2]) * dy), np.abs(np.cos(hedef[:, 2]) * dx + np.sin(hedef[:, 2]) * dy)
        if n and (d >= 0 or not ileri_bitir) and ((yanal < yanal_tol) & (boyuna < 0.8) & (np.abs(aci(t - hedef[:, 2])) < yon_tol)).any():
            return _topla(dug, n, adim)
        ds = yonler[:, None] * ara
        kk = np.where(np.abs(K) < 1e-6, 1e-6, K)[:, None]
        tt = t + K[:, None] * ds
        X, Yy = x + (np.sin(t + kk * ds) - np.sin(t)) / kk, y - (np.cos(t + kk * ds) - np.cos(t)) / kk
        e, u = yer.uygun(X, Yy, tt)
        ok = ((e >= pe) & (u <= pd)).all(1)
        for c in np.nonzero(ok)[0]:
            xc, yc, tc, dc = X[c, 1], Yy[c, 1], float(aci(tt[c, 1])), int(yonler[c])
            i, j = int((xc - x0) / h), int((yc - y0) / h)
            if not (0 <= i < m and 0 <= j < m) or not np.isfinite(H[i, j]):
                continue
            b = anahtar(xc, yc, tc, dc)
            if b in kapali:
                continue
            gc = g + adim * (geri_ceza if dc < 0 else 1.0) + (degis_ceza if d and dc != d else 0.0) + 0.3 * abs(K[c]) / km + 0.4 * abs(K[c] - k_once) / km + 1.5 * max(0.0, 0.5 - float(e[c].min()))
            if gc < en.get(b, np.inf):
                en[b] = gc
                dug.append((xc, yc, tc, dc, n, K[c], gc))
                heapq.heappush(yig, (gc + 1.05 * H[i, j], len(dug) - 1))
    return None


def ara(bas, hedef, yer, sinir=15000, tasma=0.05, **k):
    """Once genis (0,25 m), olmazsa dar (0,12 m) payla: dar yerde izleme hatasina yer kalsin."""
    for pay in (0.25, 0.12):
        p = hibrit(bas, hedef, yer, sinir=sinir, pay=pay, tasma=tasma, **k)
        if p:
            return p
    return None


def sure(parcalar, hiz=1.2):
    """Manevranin yaklasik suresi (sn): yavas gidis + her yon degisiminde durma ve direksiyon cevirme."""
    return sum(p.uz for p, _ in parcalar) / (0.75 * hiz) + 4.0 * len(parcalar)


def _uzaklik_alani(acik, hi, hj, h):
    m = acik.shape[0]
    no = np.arange(m * m).reshape(m, m)
    r, c, w = [], [], []
    for di, dj in ((1, 0), (0, 1), (1, 1), (1, -1)):
        a = no[: m - di, max(0, -dj): m - max(0, dj)]
        b = no[di:, max(0, dj): m - max(0, -dj)]
        ok = acik.ravel()[a.ravel()] & acik.ravel()[b.ravel()]
        r.append(a.ravel()[ok]); c.append(b.ravel()[ok]); w.append(np.full(ok.sum(), h * np.hypot(di, dj)))
    G = coo_matrix((np.concatenate(w), (np.concatenate(r), np.concatenate(c))), shape=(m * m, m * m)).tocsr()
    return dijkstra(G, directed=False, indices=np.unique(no[hi, hj]), min_only=True).reshape(m, m)


def _topla(dug, n, adim):
    """Dugum zinciri -> yon degistikce yeni parca. Egrilik, Yol'un geri gidis kuralina gore isaretlenir (beyin.karar._geri_yolu)."""
    z = []
    while n > 0:
        z.append(n)
        n = dug[n][4]
    z, out, i = z[::-1], [], 0
    while i < len(z):
        d, a = dug[z[i]][3], dug[dug[z[i]][4]]
        x, y, t, k = [a[0]], [a[1]], [a[2]], [dug[z[i]][5]]
        while i < len(z) and dug[z[i]][3] == d:
            q = dug[z[i]]
            p = dug[q[4]]
            for u in np.arange(1, 5) / 4 * adim:
                s, kk = d * u, q[5] if abs(q[5]) > 1e-6 else 1e-6
                x.append(p[0] + (np.sin(p[2] + kk * s) - np.sin(p[2])) / kk)
                y.append(p[1] - (np.cos(p[2] + kk * s) - np.cos(p[2])) / kk)
                t.append(p[2] + kk * s)
                k.append(q[5])
            i += 1
        xy = np.c_[x, y]
        out.append((Y.Yol(xy, np.unwrap(t), np.array(k), np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]), d < 0))
    return out
