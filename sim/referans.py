"""Gidilecek cizgi: yol agindaki kirik cizgiden, kamyonun donebilecegi yumusak bir cizgi (arka dingil izi) uretir."""
import cv2
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import minimize

from sim.algi import ara_deger
from sim.arac import KAMYON, aci


class Alan:
    """Gidilebilir yolun isaretli uzaklik haritasi: iceride +, disarida - (yol kenarina metre)."""

    def __init__(self, sekil, h=0.25, pay=8.0):
        x0, y0, x1, y1 = sekil.bounds
        self.h, self.x0, self.y0 = h, x0 - pay, y0 - pay
        nx, ny = int((x1 - x0 + 2 * pay) / h) + 1, int((y1 - y0 + 2 * pay) / h) + 1
        m = np.zeros((ny, nx), np.uint8)
        for p in getattr(sekil, "geoms", [sekil]):
            hal = [np.round((np.asarray(r.coords)[:, :2] - [self.x0, self.y0]) / h * 16).astype(np.int32) for r in [p.exterior, *p.interiors]]
            cv2.fillPoly(m, hal, 1, shift=4)
        self.s = (cv2.distanceTransform(m, cv2.DIST_L2, cv2.DIST_MASK_PRECISE) - cv2.distanceTransform(1 - m, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)) * h

    def oku(self, x, y, turev=False):
        if not turev:
            return ara_deger(self.s, (np.asarray(y) - self.y0) / self.h, (np.asarray(x) - self.x0) / self.h)
        fx, fy = (np.asarray(x) - self.x0) / self.h, (np.asarray(y) - self.y0) / self.h
        n = self.s.shape
        j, i = np.clip(np.floor(fx).astype(int), 0, n[1] - 2), np.clip(np.floor(fy).astype(int), 0, n[0] - 2)
        a, b = np.clip(fx - j, 0, 1), np.clip(fy - i, 0, 1)
        q00, q01, q10, q11 = self.s[i, j], self.s[i, j + 1], self.s[i + 1, j], self.s[i + 1, j + 1]
        d = q00 * (1 - a) * (1 - b) + q01 * a * (1 - b) + q10 * (1 - a) * b + q11 * a * b
        return d, ((q01 - q00) * (1 - b) + (q11 - q10) * b) / self.h, ((q10 - q00) * (1 - a) + (q11 - q01) * a) / self.h


def ornekle(xy, ds):
    """Cizgiyi esit araliklarla yeniden ornekler."""
    xy = np.asarray(xy, float)
    xy = xy[np.r_[True, np.hypot(*np.diff(xy, axis=0).T) > 1e-6]]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
    t = np.linspace(0, s[-1], max(2, int(round(s[-1] / ds)) + 1))
    return np.column_stack([np.interp(t, s, xy[:, 0]), np.interp(t, s, xy[:, 1])])


def kaydir(xy, d):
    """Cizgiyi saga d metre kaydirir (sagdan gidis)."""
    t = np.gradient(xy, axis=0)
    t /= np.hypot(*t.T)[:, None] + 1e-9
    return xy + np.reshape(d, (-1, 1)) * np.column_stack([t[:, 1], -t[:, 0]])


class Referans:
    """0,25 m aralikli cizgi: x, y, yon, egrilik, s."""

    def __init__(self, xy, ds=0.25, bas_yon=None):
        xy = np.asarray(xy, float)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
        f = CubicSpline(s, xy, axis=0)
        n = max(3, int(s[-1] / ds) + 1)
        self.s = np.linspace(0, s[-1], n)
        self.ds = self.s[1]
        p, d1, d2 = f(self.s), f(self.s, 1), f(self.s, 2)
        self.x, self.y = p.T
        self.yon = np.unwrap(np.arctan2(d1[:, 1], d1[:, 0]))
        self.k = (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.maximum(np.hypot(*d1.T), 1e-6) ** 3
        self.boy = self.s[-1]

    def izdusum(self, x, y, s0=None, pencere=12.0):
        """-> (s, d): en yakin noktanin yolu ve sola + yanal uzaklik. s0 verilirse yalniz cevresine bakilir."""
        a, b = (0, len(self.s)) if s0 is None else (max(0, int((s0 - pencere) / self.ds)), min(len(self.s), int((s0 + pencere) / self.ds) + 2))
        i = a + int(np.argmin((self.x[a:b] - x) ** 2 + (self.y[a:b] - y) ** 2))
        dx, dy, c, q = x - self.x[i], y - self.y[i], np.cos(self.yon[i]), np.sin(self.yon[i])
        return float(np.clip(self.s[i] + c * dx + q * dy, 0, self.boy)), float(-q * dx + c * dy)

    def oku(self, s):
        return tuple(np.interp(s, self.s, v) for v in (self.x, self.y, self.yon, self.k))


def yumusat(cizgi, alan, bas=None, kmaks=None, olcu=KAMYON, sag=0.9, tur=3, ds=1.0):
    """Elastik serit: cizgiye yakin, yumusak, egriligi <= kmaks ve dort tekeri yolda olan arka dingil izi.

    cizgi: yol ortasi; bas: (x, y, yon) verilirse cizgi oradan ve o yonde baslar. -> (Referans, bilgi)"""
    kmaks = kmaks or min(0.155, 0.93 * olcu.maks_egrilik)
    orta = ornekle(cizgi, 0.5)
    # Sagdan gidis payi yolun genisligine gore: dar yolda ortadan.
    yer = alan.oku(orta[:, 0], orta[:, 1])
    hedef = kaydir(orta, np.clip(yer - olcu.iz / 2 - 0.7, 0, sag))
    p = ornekle(hedef, ds)
    # baslangic: hafif yuvarlatilmis kopya
    c = np.exp(-0.5 * (np.arange(-6, 7) / 3.0) ** 2); c /= c.sum()
    for _ in range(2):
        q = np.vstack([np.repeat(p[:1], 6, 0), p, np.repeat(p[-1:], 6, 0)])
        p = np.column_stack([np.convolve(q[:, 0], c, "valid"), np.convolve(q[:, 1], c, "valid")])
    w2, w3, wk, wa, wc, we = 1.0, 3.0, 4000.0, 0.01, 8.0, 0.5
    Lj, pay = np.array([0.0, olcu.dingil]), olcu.iz / 2 + 0.3
    for _t in range(tur):
        p = ornekle(p, ds)
        if bas is not None:
            t = np.array([np.cos(bas[2]), np.sin(bas[2])])
            i = int(np.argmin(np.hypot(*(p[: max(8, int(25 / ds))] - np.array(bas[:2]) - 2 * ds * t).T)))
            p = np.vstack([np.array(bas[:2]) + k * ds * t for k in range(3)] + [p[i + 1:]])
        N, sabit = len(p), 3 if bas is not None else 1
        if N < 6:
            break
        i = np.argmin((p[:, None, 0] - hedef[None, :, 0]) ** 2 + (p[:, None, 1] - hedef[None, :, 1]) ** 2, axis=1) if N * len(hedef) < 4e6 else _yakin(p, hedef)
        q = hedef[i]

        def f(z):
            P = p.copy()
            P[sabit:] = z.reshape(-1, 2)
            g = np.zeros_like(P)
            fark = P - q
            E = wa * (fark ** 2).sum(); g += 2 * wa * fark
            d1 = np.diff(P, axis=0); u = np.hypot(*d1.T) + 1e-9
            E += we * ((u - ds) ** 2).sum()
            a = 2 * we * ((u - ds) / u)[:, None] * d1
            g[1:] += a; g[:-1] -= a
            d2 = P[:-2] - 2 * P[1:-1] + P[2:]
            m = np.hypot(*d2.T) + 1e-12
            tas = np.maximum(m / ds ** 2 - kmaks, 0)
            E += w2 * (m ** 2).sum() + wk * (tas ** 2).sum()
            a = (2 * w2 + 2 * wk * tas / (ds ** 2 * m))[:, None] * d2
            g[:-2] += a; g[1:-1] -= 2 * a; g[2:] += a
            d3 = np.diff(d2, axis=0)
            E += w3 * (d3 ** 2).sum()
            a = np.zeros_like(d2); a[1:] += 2 * w3 * d3; a[:-1] -= 2 * w3 * d3
            g[:-2] += a; g[1:-1] -= 2 * a; g[2:] += a
            o = P[2:] - P[:-2]; ou = np.hypot(*o.T) + 1e-9; T = o / ou[:, None]
            for L in Lj:
                C = P[1:-1] + L * T
                S, sx, sy = alan.oku(C[:, 0], C[:, 1], True)
                h = np.maximum(pay - S, 0)
                E += wc * (h ** 2).sum()
                a = -2 * wc * h[:, None] * np.column_stack([sx, sy])
                g[1:-1] += a
                if L:
                    b = L * (a - (a * T).sum(1)[:, None] * T) / ou[:, None]
                    g[2:] += b; g[:-2] -= b
            return E, g[sabit:].ravel()

        r = minimize(f, p[sabit:].ravel(), jac=True, method="L-BFGS-B", options={"maxiter": 250, "maxcor": 20})
        p[sabit:] = r.x.reshape(-1, 2)
    R = Referans(p)
    on = R.x + olcu.dingil * np.cos(R.yon), R.y + olcu.dingil * np.sin(R.yon)
    kenar = np.minimum(alan.oku(R.x, R.y), alan.oku(*on)) - olcu.iz / 2
    return R, {"egrilik": float(np.abs(R.k).max()), "kenar": float(kenar[: max(1, len(kenar) - 20)].min()), "kenar_dizi": kenar}


def _yakin(p, hedef):
    from scipy.spatial import cKDTree
    return cKDTree(hedef).query(p)[1]


def aci_farki(a, b):
    return aci(a - b)
