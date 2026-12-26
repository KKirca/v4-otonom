"""Kamyonun surebilecegi yumusak yol: serit cizgisinden baslar, govdeyi yolda ve engelden uzakta tutan egriyi bulur.

Degiskenler arka dingilin noktalaridir. Gauss-Newton ile kucultulen: egrilik + egrilik degisimi + seritten kopma
+ govdenin yol disina tasmasi + engele yaklasma + donus sinirini asma.
"""
import math
from dataclasses import dataclass
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.sparse import coo_matrix, identity
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree

ADIM = 1.0          # eniyileme noktalari arasi (m)
INCE = 0.25         # surulen yolun nokta araligi (m)


@dataclass
class Yol:
    xy: np.ndarray
    aci: np.ndarray
    kappa: np.ndarray
    s: np.ndarray

    @property
    def uz(self):
        return float(self.s[-1])

    def ters(self):
        """Geri geri surus icin: noktalar tersten, govde acisi ayni kalir."""
        return Yol(self.xy[::-1], self.aci[::-1], self.kappa[::-1], self.s[-1] - self.s[::-1])

    def kes(self, i, j=None):
        return Yol(self.xy[i:j], self.aci[i:j], self.kappa[i:j], self.s[i:j] - self.s[i])


def ornekle(xy, adim=ADIM):
    xy = np.asarray(xy, float)
    d = np.hypot(*np.diff(xy, axis=0).T)
    xy = xy[np.r_[True, d > 1e-6]]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
    n = max(4, int(round(s[-1] / adim)) + 1)
    u = np.linspace(0, s[-1], n)
    return np.c_[np.interp(u, s, xy[:, 0]), np.interp(u, s, xy[:, 1])]


def spline_yol(P, ince=INCE):
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    c = CubicSpline(s, P)
    u = np.linspace(0, s[-1], max(2, int(s[-1] / ince) + 1))
    p, d1, d2 = c(u), c(u, 1), c(u, 2)
    v = np.hypot(d1[:, 0], d1[:, 1])
    k = (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / v ** 3
    ss = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    return Yol(p, np.unwrap(np.arctan2(d1[:, 1], d1[:, 0])), k, ss)


def dikdortgen_uzaklik(a, c, arac):
    """Arac ekseninde (a ileri, c sola) noktanin govdeye isaretli uzakligi ve turevi."""
    ma, ha, hc = (arac.on - arac.arka) / 2, arac.uzunluk / 2, arac.genislik / 2
    da, dc = np.abs(a - ma) - ha, np.abs(c) - hc
    sa, sc = np.where(a >= ma, 1.0, -1.0), np.where(c >= 0, 1.0, -1.0)
    dis = np.hypot(np.maximum(da, 0), np.maximum(dc, 0))
    ic = np.minimum(np.maximum(da, dc), 0)
    ga = np.where(dis > 1e-9, np.maximum(da, 0) / np.maximum(dis, 1e-9), (da >= dc) * 1.0) * sa
    gc = np.where(dis > 1e-9, np.maximum(dc, 0) / np.maximum(dis, 1e-9), (da < dc) * 1.0) * sc
    return dis + ic, ga, gc


def yumusat(ref, harita, arac, engel=None, engel_pay=0.5, yol_pay=0.15, kappa_max=None, bas_aci=None,
            w_ref=0.03, tur=45, baslangic=None, son_sabit=True):
    """ref: (N,2) kaba cizgi. baslangic: farkli bir ilk tahmin (N,2). Ilk iki nokta sabit (bas_aci verilirse o yone)."""
    R = ornekle(ref)
    n, h = len(R), float(np.mean(np.hypot(*np.diff(R, axis=0).T)))
    if bas_aci is not None:
        R[1] = R[0] + h * np.array([math.cos(bas_aci), math.sin(bas_aci)])
    P = R.copy() if baslangic is None else np.array(baslangic, float)
    P[:2] = R[:2]
    if son_sabit:
        P[-2:] = R[-2:]
    if kappa_max is None:
        kappa_max = 0.90 * arac.egrilik
    B = arac.cevre(1.0)
    agac = cKDTree(engel) if engel is not None and len(engel) else None
    sabit = np.zeros(n, bool)
    sabit[:2] = True
    if son_sabit:
        sabit[-2:] = True
    lam, eski = 1e-3, None
    w_s, w_j, w_k, w_y, w_e = 1.0, 2.5, 40.0, 6.0, 12.0
    ic = np.arange(1, n - 1)

    def kur(P, J=True):
        r, S, K, V, m = [], [], [], [], 0

        def ekle(res, sut, deg):
            """res: (q,), sut: (q,k) degisken no, deg: (q,k)"""
            nonlocal m
            q = len(res)
            r.append(res)
            if J and q:
                S.append(np.repeat(np.arange(m, m + q), sut.shape[1]))
                K.append(sut.ravel())
                V.append(deg.ravel())
            m += q
        for e in (0, 1):                                           # serite baglilik
            ekle(w_ref * (P[:, e] - R[:, e]), (2 * np.arange(n) + e)[:, None], np.full((n, 1), w_ref))
        E = (P[2:] - 2 * P[1:-1] + P[:-2]) / h ** 2
        for e in (0, 1):                                           # egrilik ve degisimi
            c = np.stack([2 * (ic - 1) + e, 2 * ic + e, 2 * (ic + 1) + e], 1)
            ekle(w_s * E[:, e], c, np.tile(np.array([1, -2, 1]) * w_s / h ** 2, (n - 2, 1)))
            i = np.arange(n - 3)
            c = np.stack([2 * i + e, 2 * (i + 1) + e, 2 * (i + 2) + e, 2 * (i + 3) + e], 1)
            ekle(w_j * (E[1:, e] - E[:-1, e]), c, np.tile(np.array([-1, 3, -3, 1]) * w_j / h ** 2, (n - 3, 1)))
        T = P[2:] - P[:-2]
        L = np.maximum(np.hypot(T[:, 0], T[:, 1]), 1e-6)
        U = T / L[:, None]
        N = np.c_[-U[:, 1], U[:, 0]]
        k = (E * N).sum(1)
        a = np.abs(k) > kappa_max                                  # donus siniri
        if a.any():
            sg = np.sign(k[a])[:, None]
            j = ic[a]
            c = np.stack([2 * (j - 1), 2 * (j - 1) + 1, 2 * j, 2 * j + 1, 2 * (j + 1), 2 * (j + 1) + 1], 1)
            g = np.hstack([N[a], -2 * N[a], N[a]]) * sg * w_k / h ** 2
            ekle(w_k * (np.abs(k[a]) - kappa_max), c, g)

        def govde(i, bx, by, res, gx, gy, w):
            """i: ic indis; (bx,by) dunya vektoru p->nokta; (gx,gy) res'in dunya konumuna turevi."""
            j = ic[i]
            gt = (-gx * by + gy * bx)                              # aciya gore turev
            dt = (gt / L[i])[:, None] * N[i]
            c = np.stack([2 * j, 2 * j + 1, 2 * (j + 1), 2 * (j + 1) + 1, 2 * (j - 1), 2 * (j - 1) + 1], 1)
            ekle(w * res, c, w * np.hstack([gx[:, None], gy[:, None], dt, -dt]))
        bx = U[:, :1] * B[:, 0] - U[:, 1:] * B[:, 1]
        by = U[:, 1:] * B[:, 0] + U[:, :1] * B[:, 1]
        Q = np.stack([P[1:-1, :1] + bx, P[1:-1, 1:] + by], -1)
        d, dx, dy = harita.disari(Q, turev=True)
        i, b = np.nonzero(d > -yol_pay)
        if len(i):
            govde(i, bx[i, b], by[i, b], d[i, b] + yol_pay, dx[i, b], dy[i, b], w_y)
        if agac is not None:
            C = P[1:-1] + U * (arac.on - arac.arka) / 2
            yari = math.hypot(arac.uzunluk, arac.genislik) / 2 + engel_pay
            ii, jj = [], []
            for q, l in enumerate(agac.query_ball_point(C, yari)):
                ii += [q] * len(l)
                jj += l
            if ii:
                ii, jj = np.array(ii), np.array(jj)
                v = engel[jj] - P[1:-1][ii]
                a_, c_ = (v * U[ii]).sum(1), (v * N[ii]).sum(1)
                d, ga, gc = dikdortgen_uzaklik(a_, c_, arac)
                z = d < engel_pay
                if z.any():
                    ii, v, ga, gc, d = ii[z], v[z], ga[z], gc[z], d[z]
                    # d(uzaklik)/dp = -(ga*U + gc*N);  aci: nokta yerel eksende -teta doner
                    g = ga[:, None] * U[ii] + gc[:, None] * N[ii]
                    govde(ii, v[:, 0], v[:, 1], engel_pay - d, g[:, 0], g[:, 1], w_e / math.sqrt(8))
        r = np.concatenate(r)
        if not J:
            return r, None
        return r, coo_matrix((np.concatenate(V), (np.concatenate(S), np.concatenate(K))), shape=(len(r), 2 * n)).tocsc()

    serbest = np.repeat(~sabit, 2)
    for _ in range(tur):
        r, J = kur(P)
        f = r @ r
        J = J[:, serbest]
        A, g = (J.T @ J).tocsc(), J.T @ r
        for _d in range(8):
            dz = -splu(A + lam * identity(A.shape[0], format="csc")).solve(g)
            m = np.abs(dz).max()
            if m > 1.0:
                dz *= 1.0 / m
            Y = P.copy().ravel()
            Y[serbest] += dz
            Y = Y.reshape(-1, 2)
            r2, _ = kur(Y, J=False)
            if r2 @ r2 < f:
                P, lam = Y, max(lam / 4, 1e-6)
                break
            lam = max(lam * 6, 1e-4)
        else:
            break
        if f - r2 @ r2 < 1e-5 * (1 + f):
            break
    return spline_yol(P)


def denetle(yol, harita, arac, engel=None):
    """Yolun gercek olculeri: {'disari': en cok tasma (m), 'engel': en az uzaklik (m), 'kappa': en buyuk egrilik, 'disari_s'}"""
    B = arac.cevre(0.5)
    adim = max(1, int(0.5 / INCE))
    xy, c, s = yol.xy[::adim], np.cos(yol.aci[::adim]), np.sin(yol.aci[::adim])
    Q = np.stack([xy[:, :1] + np.outer(c, B[:, 0]) - np.outer(s, B[:, 1]), xy[:, 1:] + np.outer(s, B[:, 0]) + np.outer(c, B[:, 1])], -1)
    d = harita.disari(Q).max(1)
    e = np.inf
    if engel is not None and len(engel):
        t = cKDTree(engel)
        C = xy + np.c_[c, s] * (arac.on - arac.arka) / 2
        for i, l in enumerate(t.query_ball_point(C, 9.0)):
            if l:
                v = engel[l] - xy[i]
                u, _, _ = dikdortgen_uzaklik(v @ (c[i], s[i]), v @ (-s[i], c[i]), arac)
                e = min(e, float(u.min()))
    ic = yol.kappa[2:-2] if len(yol.kappa) > 8 else yol.kappa
    return {"disari": float(d.max()), "disari_s": float(yol.s[::adim][int(d.argmax())]), "engel": e, "kappa": float(np.abs(ic).max()),
            "disari_dizi": d, "s_dizi": yol.s[::adim]}


def hiz_siniri(yol, v_max, a_yan=1.0, a_fren=1.0, v_son=0.0, dingil=None, dir_hiz=0.35):
    """Her noktada izin verilen hiz: virajda yavas, sona dogru dur. dingil verilirse direksiyonun donme hizi da (rad/sn) sinirlanir."""
    v = np.minimum(v_max, np.sqrt(a_yan / np.maximum(np.abs(yol.kappa), 1e-4)))
    if dingil is not None and len(yol.s) > 8:
        from scipy.ndimage import maximum_filter1d, uniform_filter1d
        d = np.abs(np.gradient(uniform_filter1d(np.arctan(dingil * yol.kappa), 5), yol.s + 1e-9 * np.arange(len(yol.s))))
        v = np.minimum(v, np.maximum(dir_hiz / np.maximum(maximum_filter1d(d, 9), 1e-4), 1.0))
    v[-1] = min(v[-1], v_son)
    ds = np.diff(yol.s)
    for i in range(len(v) - 2, -1, -1):
        v[i] = min(v[i], math.sqrt(v[i + 1] ** 2 + 2 * a_fren * ds[i]))
    return v
