"""Yerel planlama. Iki yontem: (1) kafes: referans cizgi boyunca iki kademeli yanal kaydirma, saniyede bes kez;
(2) hibrit: ileri-geri manevrali Hibrit A*, kamyon durmusken, kafes yol bulamayinca. Ikisi de bulamazsa yol kapali sayilir."""
import heapq

import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

from sim.arac import KAMYON, aci

YOL_PAY = 0.15        # teker ile yol kenari
TASMA = 0.10          # dar kosede tekerin yol kenarini en cok asmasi (planda)
UFUK = 34.0
ADIM = 0.5


class YolParcasi:
    """Tek yonde gidilen cizgi (isaret +1 ileri, -1 geri). Referans ile ayni oku/izdusum arayuzu."""

    def __init__(self, x, y, yon, k, isaret=1, bosluk=None):
        self.x, self.y, self.yon, self.k = np.asarray(x), np.asarray(y), np.unwrap(yon), np.asarray(k)
        self.s = np.r_[0, np.cumsum(np.hypot(np.diff(self.x), np.diff(self.y)))]
        self.boy, self.isaret, self.bosluk = float(self.s[-1]), isaret, bosluk

    def izdusum(self, x, y, s0=None, pencere=8.0):
        u = (self.x - x) ** 2 + (self.y - y) ** 2
        if s0 is not None:
            u = np.where(np.abs(self.s - s0) <= pencere, u, np.inf)
        i = int(np.argmin(u))
        dx, dy = x - self.x[i], y - self.y[i]
        c, q = np.cos(self.yon[i]), np.sin(self.yon[i])
        return float(np.clip(self.s[i] + self.isaret * (c * dx + q * dy), 0, self.boy)), float(-q * dx + c * dy)

    def oku(self, s):
        return tuple(np.interp(s, self.s, v) for v in (self.x, self.y, self.yon, self.k))


def uygunluk(x, y, yon, harita, alan, olcu=KAMYON):
    """Her konum icin (engele bosluk, yol kenarina bosluk). Bosluk < olcu.pay ya da < YOL_PAY olan konum kullanilmaz."""
    L, r = olcu.daireler()
    c, s = np.cos(yon)[..., None], np.sin(yon)[..., None]
    engel = (harita.uzaklik_oku(x[..., None] + c * L, y[..., None] + s * L)).min(-1) - r
    kenar = np.minimum(alan.oku(x, y), alan.oku(x + olcu.dingil * c[..., 0], y + olcu.dingil * s[..., 0])) - olcu.iz / 2
    return engel, kenar


def _besinci(d0, d1, d2, dT, L, u):
    """d(0)=d0, d'(0)=d1, d''(0)=d2; d(L)=dT, turevleri 0. u: (n,) mesafe. Yayin (…, n) sekli."""
    d0, d1, d2, dT, L = (np.asarray(v, float)[..., None] for v in (d0, d1, d2, dT, L))
    t = np.clip(u / L, 0, 1)
    b1, b2 = d1 * L, 0.5 * d2 * L ** 2
    h = dT - d0
    c3, c4, c5 = 10 * h - 6 * b1 - 3 * b2, -15 * h + 8 * b1 + 3 * b2, 6 * h - 3 * b1 - b2
    return d0 + b1 * t + b2 * t ** 2 + c3 * t ** 3 + c4 * t ** 4 + c5 * t ** 5


def kafes(ref, s0, d0, th0, k0, harita, alan, onceki=None, olcu=KAMYON, ufuk=UFUK, kmaks=None):
    """-> (YolParcasi, serbest uzunluk m, bosluk dizisi). onceki: bir onceki planin (s, d) islevi (kararlilik icin)."""
    kmaks = kmaks or 0.97 * olcu.maks_egrilik
    u = np.arange(0, min(ufuk, max(ref.boy - s0, 2 * ADIM)) + 1e-6, ADIM)
    s = np.minimum(s0 + u, ref.boy)
    rx, ry, ryon, rk = ref.oku(s)
    e1 = np.clip((1 - rk[0] * d0) * np.tan(np.clip(th0, -0.7, 0.7)), -0.8, 0.8)
    e2 = np.clip(k0 - rk[0], -0.12, 0.12)
    hedef, hedef2 = _yanal_hedefler(ref, s, alan, olcu)
    L1 = np.array([7.0, 10.0, 14.0, 20.0])
    A, B = np.meshgrid(L1, hedef, indexing="ij")
    A, B = A.ravel(), B.ravel()
    ilk = _besinci(d0, e1, e2, B, A, u)                                     # (m, n)
    # ikinci kademe: birinci bitince L2 boyunca ikinci hedefe
    L2 = np.array([11.0])
    P, Q, T = np.meshgrid(np.arange(len(A)), L2, hedef2, indexing="ij")
    P, Q, T = P.ravel(), Q.ravel(), T.ravel()
    v = np.clip((u - A[P][:, None]) / Q[:, None], 0, 1)
    gecis = v ** 3 * (10 - 15 * v + 6 * v ** 2)
    d = np.vstack([ilk, ilk[P] + (T - B[P])[:, None] * gecis])
    x, y = rx - np.sin(ryon) * d, ry + np.cos(ryon) * d
    dx, dy = np.gradient(x, axis=1), np.gradient(y, axis=1)
    yon = np.unwrap(np.arctan2(dy, dx), axis=1)
    yon += 2 * np.pi * np.round((ryon[0] - yon[:, :1]) / (2 * np.pi))    # referansla ayni tur sayisi (2 pi sicramasi olmasin)
    yon[:, 0] = ryon[0] + th0
    ds = np.hypot(dx, dy) + 1e-6
    k = np.gradient(yon, axis=1) / ds
    k[:, 0] = k[:, 1]
    # Once ucuz eleme: egrilik; sonra govde denetimi.
    uygun = (np.abs(k[:, 1:-1]).max(1) <= kmaks) & ((1 - rk * d).min(1) > 0.2)
    if not uygun.any():
        uygun = np.abs(k[:, 1:-1]).max(1) <= np.abs(k[:, 1:-1]).max(1).min() + 0.01
    i = np.nonzero(uygun)[0]
    d, x, y, yon, k = d[i], x[i], y[i], yon[i], k[i]
    engel, kenar = uygunluk(x, y, yon, harita, alan, olcu)
    # Kamyon zaten payin icindeyse (izleme hatasi) o kadarina izin ver, yoksa hic kipirdayamaz.
    pe, pk = min(olcu.pay, engel[:, 0].min() - 0.03), min(YOL_PAY, kenar[:, 0].min() - 0.03)
    yakin = u < 5.0
    kotu = (engel < np.where(yakin, _en_az_pay(pe, engel[:, 0].min()), olcu.pay)) | (kenar < np.where(yakin, pk, np.minimum(YOL_PAY, _ref_kenar(ref, s))))
    ilk_kotu = np.where(kotu.any(1), kotu.argmax(1), len(u))
    serbest = np.where(ilk_kotu >= len(u), u[-1], np.maximum(u[np.minimum(ilk_kotu, len(u) - 1)] - ADIM, 0))
    m = np.arange(len(u)) < ilk_kotu[:, None]
    say = np.maximum(m.sum(1), 1)
    yakinlik = (np.maximum(0.9 - engel, 0) ** 2 * m).sum(1) / say
    tekerlek = (np.maximum(0.25 - kenar, 0) ** 2 * m).sum(1) / say
    yanal = (d ** 2).mean(1)
    bukum = ((k - rk) ** 2).mean(1)
    degisim = (np.gradient(k, axis=1) ** 2).mean(1)
    maliyet = 6.0 * (u[-1] - serbest) + 5.0 * yakinlik + 4.0 * tekerlek + 0.8 * yanal + 40 * bukum + 200 * degisim
    if onceki is not None:
        os, od = onceki
        maliyet += 0.8 * np.minimum((d - np.interp(s, os, od)) ** 2, 1.0)[:, : max(2, int(20 / ADIM))].mean(1)
    j = int(np.argmin(maliyet))
    n = max(2, int(min(ilk_kotu[j], len(u))))
    p = YolParcasi(x[j, :n], y[j, :n], yon[j, :n], k[j, :n], 1, engel[j, :n])
    p.sd = (s, d[j])
    return p, float(serbest[j]), u[-1]


def _yanal_hedefler(ref, s, alan, olcu):
    """Denenen yanal kaymalar. Dar yolda +-3 m; genis yolda yolun izin verdigi yere kadar (en cok 9 m), daha seyrek."""
    a, b = np.r_[np.arange(-3.0, 3.01, 0.3), 0.0], np.arange(-2.4, 2.41, 0.8)
    x, y, yon, _ = ref.oku(s[::4])
    d = np.r_[np.arange(-9.0, -3.5, 0.6), np.arange(3.6, 9.01, 0.6)]
    yer = alan.oku(x - np.sin(yon) * d[:, None], y + np.cos(yon) * d[:, None]) > olcu.iz / 2 + YOL_PAY
    d = d[yer.mean(1) > 0.3]
    return np.unique(np.r_[a, d]), np.unique(np.r_[b, d[::2]])


def _en_az_pay(pe, simdi):
    """Govde daireleri ve izgara, gercek boslugu 0,1-0,2 m eksik gosterir. Kamyon simdiden payin icindeyse uzaklasabilir ama daha cok yaklasamaz."""
    return pe if pe >= 0 else max(min(simdi - 0.01, 0.0), -0.12)


def _ref_kenar(ref, s):
    """Referansin kendisi yol kenarina taskinsa (dar kose) o noktada ayni taskinliga izin verilir."""
    k = getattr(ref, "kenar", None)
    return 9.0 if k is None else np.maximum(np.interp(s, ref.s, k) - 0.03, -TASMA)


# --- Hibrit A* -------------------------------------------------------------------------------------------------------

def hibrit(bas, hedef, harita, alan, olcu=KAMYON, h=0.5, aci_n=72, adim=1.0, sinir=60000, pay=None, yol_pay=0.10,
           yanal_tol=0.6, yon_tol=np.radians(12), geri_ceza=2.0, degis_ceza=4.0, bolge=30.0, ileri_bitir=True):
    """bas: (x, y, yon). hedef: (x, y, yon) listesi; herhangi birine toleransla varmak yeter.

    -> [YolParcasi, ...] (yon degistikce yeni parca) ya da None (bolgede yol yok). Bilgi: hibrit.sayac"""
    pay = olcu.pay if pay is None else pay
    hedef = np.atleast_2d(np.asarray(hedef, float))
    m = int(2 * bolge / h)
    x0, y0 = bas[0] - bolge, bas[1] - bolge
    gx, gy = np.meshgrid(x0 + (np.arange(m) + 0.5) * h, y0 + (np.arange(m) + 0.5) * h, indexing="ij")
    # Sezgisel: yalniz arka dingil noktasi icin (donus kisiti olmadan) hedefe en kisa bos yol.
    acik = (harita.uzaklik_oku(gx, gy) > olcu.en / 2 - 0.05) & (alan.oku(gx, gy) > olcu.iz / 2 - 0.35)
    hi, hj = ((hedef[:, 0] - x0) / h).astype(int), ((hedef[:, 1] - y0) / h).astype(int)
    ic = (hi >= 0) & (hj >= 0) & (hi < m) & (hj < m)
    hibrit.sayac = 0
    if not ic.any():
        return None
    hedef, hi, hj = hedef[ic], hi[ic], hj[ic]
    H = _uzaklik_alani(acik, hi, hj, h)
    bi, bj = int(bolge / h), int(bolge / h)
    if not np.isfinite(H[max(bi - 1, 0):bi + 2, max(bj - 1, 0):bj + 2]).any():
        return None
    kmaks = 0.95 * olcu.maks_egrilik
    kler = np.array([-kmaks, -kmaks / 2, 0, kmaks / 2, kmaks])
    K = np.r_[kler, kler]
    yonler = np.r_[np.ones(5), -np.ones(5)]
    ara = np.array([0.5, 1.0]) * adim
    e0, k0 = uygunluk(np.array([bas[0]]), np.array([bas[1]]), np.array([bas[2]]), harita, alan, olcu)
    pe, pk = _en_az_pay(min(pay, float(e0[0]) - 0.03), float(e0[0])), min(yol_pay, max(float(k0[0]) - 0.03, min(float(k0[0]), -TASMA)))    # zaten tasmissa daha cok tasamaz

    def anahtar(x, y, t, d):
        return (int((x - x0) / h), int((y - y0) / h), int(round(t / (2 * np.pi) * aci_n)) % aci_n, d)

    dugum = [(bas[0], bas[1], bas[2], 0, -1, 0.0, 0.0)]          # x, y, yon, isaret, ata, k, g
    acikl = [(0.0, 0)]
    en_iyi = {anahtar(*bas, 0): 0.0}
    kapali = set()
    while acikl and hibrit.sayac < sinir:
        _, n = heapq.heappop(acikl)
        x, y, t, d, _, k_once, g = dugum[n]
        a = anahtar(x, y, t, d)
        if a in kapali:
            continue
        kapali.add(a)
        hibrit.sayac += 1
        dx, dy = hedef[:, 0] - x, hedef[:, 1] - y
        yanal = np.abs(-np.sin(hedef[:, 2]) * dx + np.cos(hedef[:, 2]) * dy)
        boyuna = np.abs(np.cos(hedef[:, 2]) * dx + np.sin(hedef[:, 2]) * dy)
        if n and (d >= 0 or not ileri_bitir) and ((yanal < yanal_tol) & (boyuna < 0.8) & (np.abs(aci(t - hedef[:, 2])) < yon_tol)).any():
            return _geri_topla(dugum, n, adim, kler)
        # on cocuk birden: yay boyunca iki ara konum denetlenir
        ds = yonler[:, None] * ara
        tt = t + K[:, None] * ds
        kk = np.where(np.abs(K) < 1e-6, 1e-6, K)[:, None]
        X, Y = x + (np.sin(t + kk * ds) - np.sin(t)) / kk, y - (np.cos(t + kk * ds) - np.cos(t)) / kk
        en, ke = uygunluk(X, Y, tt, harita, alan, olcu)
        ok = ((en >= pe) & (ke >= pk)).all(1)
        for c in np.nonzero(ok)[0]:
            xc, yc, tc, dc = X[c, 1], Y[c, 1], float(aci(tt[c, 1])), int(yonler[c])
            i, j = int((xc - x0) / h), int((yc - y0) / h)
            if not (0 <= i < m and 0 <= j < m) or not np.isfinite(H[i, j]):
                continue
            b = anahtar(xc, yc, tc, dc)
            if b in kapali:
                continue
            gc = g + adim * (geri_ceza if dc < 0 else 1.0) + (degis_ceza if d and dc != d else 0.0) \
                + 0.3 * abs(K[c]) / kmaks + 0.4 * abs(K[c] - k_once) / kmaks + 1.5 * max(0.0, 0.5 - float(en[c].min()))
            if gc < en_iyi.get(b, np.inf):
                en_iyi[b] = gc
                dugum.append((xc, yc, tc, dc, n, K[c], gc))
                heapq.heappush(acikl, (gc + 1.05 * H[i, j], len(dugum) - 1))
    return None


def manevra(bas, hedef, harita, alan, olcu=KAMYON, sinir=15000, **ayar):
    """Once genis (0,25 m), olmazsa dar (olcu.pay) payla hibrit arama: dar yerde izleme hatasina yer kalsin."""
    for pay in (max(0.25, olcu.pay + 0.1), olcu.pay):
        p = hibrit(bas, hedef, harita, alan, olcu, sinir=sinir, pay=pay, **ayar)
        if p:
            return p
    return None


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


def _geri_topla(dugum, n, adim, kler):
    zincir = []
    while n > 0:
        zincir.append(n)
        n = dugum[n][4]
    zincir = zincir[::-1]
    parcalar, i = [], 0
    while i < len(zincir):
        d = dugum[zincir[i]][3]
        x, y, t = [], [], []
        k = []
        a = dugum[dugum[zincir[i]][4]]
        x.append(a[0]); y.append(a[1]); t.append(a[2]); k.append(dugum[zincir[i]][5])
        while i < len(zincir) and dugum[zincir[i]][3] == d:
            q = dugum[zincir[i]]
            p = dugum[q[4]]
            for u in (np.arange(1, 5) / 4 * adim):
                s, kk = d * u, q[5] if abs(q[5]) > 1e-6 else 1e-6
                x.append(p[0] + (np.sin(p[2] + kk * s) - np.sin(p[2])) / kk)
                y.append(p[1] - (np.cos(p[2] + kk * s) - np.cos(p[2])) / kk)
                t.append(p[2] + kk * s); k.append(q[5])
            i += 1
        parcalar.append(YolParcasi(x, y, np.asarray(t), k, d))
    return parcalar


def en_genis_bosluk(ref, s, harita, alan, yari=6.0, adim=0.5):
    """s cevresinde yolu enine tarar: en dar kesitteki en genis bosluk (m). Yalniz bildirim icin."""
    en_az = np.inf
    w = np.arange(-8, 8.01, 0.1)
    for q in np.arange(max(s - 2, 0), min(s + yari, ref.boy) + 1e-6, adim):
        x, y, yon, _ = ref.oku(q)
        X, Y = x - np.sin(yon) * w, y + np.cos(yon) * w
        bos = (harita.uzaklik_oku(X, Y) > 0.05) & (alan.oku(X, Y) > 0)
        uz = np.diff(np.nonzero(np.diff(np.r_[0, bos.astype(int), 0]))[0])[::2] * 0.1
        en_az = min(en_az, uz.max() if len(uz) else 0.0)
    return float(en_az)
