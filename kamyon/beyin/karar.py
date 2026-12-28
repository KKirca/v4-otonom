"""Karar makinesi: SUR -> (engel) -> GEC ya da BAK -> gec / kapali bildir -> GERI -> yeni rota -> SUR ... BITTI / YOL_YOK / TAKILDI.

Beyin yalniz Gozlem alir. Engelin gercek yerini, senaryoyu ve simulatoru bilmez.
"""
import math
import time
import numpy as np
from scipy.ndimage import gaussian_filter1d
from beyin import yol as Y
from beyin.algi import Algi
from beyin.arayuz import Komut
from beyin.ayar import TUR1
from beyin.hareket import Takip
from beyin.konum import Konum
from beyin.rota import RotaServisi
from beyin.surus import Surucu
from beyin.yatan import GECIS_HIZI, YANI, dikdortgen
from scipy.spatial import cKDTree

V_MAX = 25 / 3.6
V_GEC = 10 / 3.6
V_GERI = 6 / 3.6
YAN_PAY = 0.4              # gecis icin her iki yanda gereken bosluk
KARSI_BOSLUK = 40.0        # karsi seride tasmadan once bakilan mesafe
BAK_SURE = 3.0
BEKLEME_SINIRI = 60.0
LIDAR_BEKLE = 0.35         # bu kadar sure tarama gelmezse kor sayilir (Ayar.lidar_kesik)
DISARI_SINIR = 0.30        # planlanan yolda govdenin yol disina izin verilen tasmasi (hakem siniri 0,5)


def donus_yasaklari(h, arac, klasor=None):
    """Kamyonun geometri olarak donemedigi kavsak baglantilari (haritadan bir kez hesaplanir, diske yazilir)."""
    import hashlib
    import json
    import os
    from beyin.haritalar import KLASOR
    ad = hashlib.sha1(("%s %s %s v3" % (h.xodr, arac, DISARI_SINIR)).encode()).hexdigest()[:16]
    dosya = os.path.join(klasor or KLASOR, "yasak_%s.json" % ad)
    if os.path.exists(dosya):
        return set(json.load(open(dosya)))
    B = Beyin.__new__(Beyin)
    B.h, B.arac, B.ayar = h, arac, TUR1
    P, kotu = h.parcalar, []

    def uzat(p, yon, m=22.0):
        c, top = [], 0.0
        while top < m:
            q = P[p].once if yon < 0 else P[p].sonra
            if not q:
                break
            p = min(q, key=lambda z: P[z].kavsak)
            c.append(P[p].xy)
            top += P[p].uz
        if not c:
            return np.zeros((0, 2))
        r = np.vstack(c[::-1] if yon < 0 else c)
        return r[-int(m):] if yon < 0 else r[:int(m)]
    for p in P:
        if p.kavsak:
            ref = np.vstack([uzat(p.no, -1), p.xy, uzat(p.no, 1)])
            t = ref[min(2, len(ref) - 1)] - ref[0]
            if len(ref) < 6 or B._yumusat(ref, math.atan2(t[1], t[0]))[0] is None:
                kotu.append(p.no)
    gecici = dosya + ".%d" % os.getpid()
    json.dump(kotu, open(gecici, "w"))
    os.replace(gecici, dosya)
    return set(kotu)


class Beyin:
    def __init__(self, harita, arac, hedef, bildirim=True, bildirim_yolu=None, servis=None, surucu=None, v_max=V_MAX, algi=None, konum_duzelt=True, kayma=(0.0, 0.0), ayar=TUR1):
        self.ayar, self.lidar_t, self.kor, self.fren_t, self.takili = ayar, None, False, None, []
        self.kose_t, self.kipir_t = -9.0, 0.0
        self.takip, self.bekle, self.bekle_neden, self.bos_t = Takip(harita, arac, hizli=ayar.guvenli_yaya) if ayar.hareketli else None, None, None, 0.0
        self.h, self.arac, self.hedef = harita, arac, hedef
        self.konum = Konum(harita, kayma=kayma, kose_ogren=ayar.kose_ogren) if konum_duzelt else None
        self.servis = servis or RotaServisi(harita, bildirim_yolu, donus_yasaklari(harita, arac))
        self.hedefler = self.servis.hedefler(*hedef)
        self.bildirim, self.v_max = bildirim, v_max
        self.algi = algi or Algi(harita, arac, say8=ayar.say8, yatan=ayar.yatan, perde=ayar.kapali_gorus)
        self.yaya_uz = None                # tur 5: izlenen insan/arac ile kesisme uzakligi
        self.surucu = surucu or Surucu(arac, once_dir=ayar.direksiyon_hizi, uzamsal=ayar.uzamsal, acil_fren=ayar.acil_fren, gecikme_tek=ayar.gecikme_tek, **(dict(ileri_bak=2.6, ileri_kat=0.6) if ayar.siki_takip else {}))
        self.durum, self.olay = "BASLA", []
        self.man, self.man_hedef, self.man_t, self.man_say, self.man_hesap = [], None, None, [], 0.0
        self.kip_son = None                # tur 4 d: son kipirdama ani
        self.zor, self.zor_geri, self.imkansiz, self.zor_bag, self.gecilen_dar = None, False, set(), set(), {}                 # tur 3 C6: (hedef pozlar, parcalar); manevrayla da donulemeyen baglantilar      # tur 3: ileri-geri manevra
        self.yol = self.ana = None
        self.iz = []                       # ileri giderken gecilen yer (x, y, aci)
        self.dur_s = None                  # yol uzerinde durulacak s
        self.son_plan, self.bak_t, self.kisa_geri, self.gecis = -9.0, None, 0, None
        self.son_surum, self.catisma = -1, None
        self.hareket_t = -9.0
        self.rotalar = []

    # ------------------------------------------------------------------ rota
    def _not(self, t, ne, **k):
        self.olay.append({"t": round(t, 2), "olay": ne, **k})

    def _ana_yol(self, poz, tur=25):
        """poz'dan hedefe surulebilir yol. Olmayan donus YALNIZ bu deneme icin yasaklanip yeniden aranir. -> (Yol, rota) ya da None"""
        asil = set(self.servis.yasak)
        try:
            return self._ana_yol_ara(poz, tur)
        finally:
            self.servis.yasak = asil

    def _ilk_donus_olur(self, poz, r, m=70.0):
        """Rotanin ilk m metresi bu pozdan surulebilir mi? (ucuz on eleme)"""
        ref, _ = self._ref(poz, r)
        if ref is None:
            return False
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(ref, axis=0).T))]
        return self._yumusat(ref[:max(6, int(np.searchsorted(s, m)))], poz[2])[0] is not None

    def _ref(self, poz, r):
        x, y, a = poz
        c, no = self.servis.cizgi(r)
        d = np.hypot(*(c - (x, y)).T)
        u = np.array([math.cos(a), math.sin(a)])
        k = 0
        while k < len(c) - 2 and ((c[k] - (x, y)) @ u < 2.5) and d[k] < 6:
            k += 1
        ref = np.vstack([[x, y], [x, y] + 1.0 * u, c[k:]])
        return (ref, np.r_[no[k], no[k], no[k:]]) if len(ref) >= 5 else (None, None)

    def _ana_yol_ara(self, poz, tur):
        x, y, a = poz
        for _ in range(tur):
            yer = self.h.bul(x, y, a, yari=5.0)
            if yer is None:
                return None
            r = self.servis.rota(yer, self.hedefler)
            if r is None:
                return None
            ref, nref = self._ref(poz, r)
            if ref is None:
                return None
            yol, den = self._yumusat(ref, a)
            if yol is None:                                        # neresi olmadi?
                kotu = den["kotu"]
                sr = np.r_[0, np.cumsum(np.hypot(*np.diff(ref, axis=0).T))]
                yasakla = set()
                for s in kotu:
                    j = int(np.clip(np.searchsorted(sr, s), 0, len(nref) - 1))
                    p = int(nref[j])
                    if not self.h.parcalar[p].kavsak:              # en yakin kavsak baglantisi
                        yak = [q for q in range(max(0, j - 14), min(len(nref), j + 14)) if self.h.parcalar[int(nref[q])].kavsak]
                        if yak:
                            p = int(nref[min(yak, key=lambda q: abs(q - j))])
                    yasakla.add(p)
                yasakla -= {r["parcalar"][0], r["parcalar"][-1]}
                yasakla -= self.servis.yasak
                if not yasakla:
                    return None
                if kotu[0] < 6:                                    # bu pozdan baslanamiyor
                    return None
                self.servis.yasak |= yasakla
                continue
            return yol, r
        return None

    def _yumusat(self, ref, a, engel=None, baslangic=None, engel_pay=0.5, engel_sinir=0.3):
        """Once rahat, sonra dar ayar. -> (Yol, None) ya da (None, denetim)"""
        en = None

        def olc(yol):
            d = Y.denetle(yol, self.h, self.arac, engel)
            k = np.abs(yol.kappa)
            k[:4] = 0
            d["kotu"] = sorted(list(d["s_dizi"][d["disari_dizi"] > DISARI_SINIR]) + list(yol.s[k > self.arac.egrilik]))
            return d
        for pay, w in ((0.15, 0.03), (-0.2, 0.01)):
            yol = Y.yumusat(ref, self.h, self.arac, engel=engel, bas_aci=a, yol_pay=pay, w_ref=w, engel_pay=engel_pay, baslangic=baslangic)
            d = olc(yol)
            if d["kotu"] and yol.uz > 90 and engel is None:         # uzun rotada tek tek onar
                yol, d = self._onar(yol, d, olc)
            if not d["kotu"] and d["engel"] >= engel_sinir:
                return (self._incelt(yol) if self.ayar.kose_incelt and engel is None else yol), None
            d["kotu"] = d["kotu"] or [0.0]
            en = d
        return None, en

    def _incelt(self, yol, yari=22.0):
        """Kabul edilmis ana yolda govdenin hedef'ten cok tastigi her koseyi kisa pencerede yeniden eniyiler; yalniz azaltiyorsa alir."""
        kp = self.ayar.kose_pay
        hedef, denendi = 0.08 - kp, []
        for _ in range(16 if not kp else 26):
            d = Y.denetle(yol, self.h, self.arac)
            z = [i for i in np.nonzero(d["disari_dizi"] > hedef)[0] if not any(abs(yol.xy[min(2 * i, len(yol.xy) - 1)] - q).max() < 8 for q in denendi)]
            if not z:
                break
            k = max(z, key=lambda i: d["disari_dizi"][i])
            s0, eski = float(d["s_dizi"][k]), float(d["disari_dizi"][k])
            denendi.append(yol.xy[min(2 * k, len(yol.xy) - 1)].copy())
            i, j = int(np.searchsorted(yol.s, max(0.0, s0 - yari))), int(np.searchsorted(yol.s, min(yol.s[-1], s0 + yari)))
            j = min(j, len(yol.xy) - 1)
            if j - i < 40:
                continue
            en = None
            for pay, w in ((0.30 + kp, 0.003), (0.10 + kp, 0.002)):
                y2 = Y.yumusat(yol.xy[i:j + 1], self.h, self.arac, bas_aci=float(yol.aci[i]), yol_pay=pay, w_ref=w, tur=60, kappa_max=0.95 * self.arac.egrilik)
                e = Y.denetle(y2, self.h, self.arac)
                ek = abs(math.remainder(float(y2.aci[-1] - yol.aci[j]), 2 * math.pi))
                if e["kappa"] <= self.arac.egrilik and ek < 0.03 and e["disari"] < eski - 0.03 and (en is None or e["disari"] < en[0]):
                    en = (e["disari"], y2)
            if en is None:
                continue
            y2 = en[1]
            xy = np.vstack([yol.xy[:i], y2.xy, yol.xy[j + 1:]])
            s = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
            yol = Y.Yol(xy, np.unwrap(np.r_[yol.aci[:i], y2.aci, yol.aci[j + 1:]]), np.r_[yol.kappa[:i], y2.kappa, yol.kappa[j + 1:]], s)
        return yol

    def _onar(self, yol, d, olc, yari=28.0):
        """Bozuk kalan her yerin cevresini kisa pencerede yeniden eniyiler, iki ucu sabit tutup yerine koyar."""
        for _ in range(12):
            if not d["kotu"]:
                break
            s0 = d["kotu"][0]
            i, j = int(np.searchsorted(yol.s, max(0.0, s0 - yari))), int(np.searchsorted(yol.s, min(yol.s[-1], s0 + yari)))
            j = min(j, len(yol.xy) - 1)
            tamam = False
            for pay, w in ((0.0, 0.01), (-0.2, 0.004)):
                y2 = Y.yumusat(yol.xy[i:j + 1], self.h, self.arac, bas_aci=float(yol.aci[i]), yol_pay=pay, w_ref=w, tur=80)
                if not olc(y2)["kotu"]:
                    tamam = True
                    break
            if not tamam:
                break
            xy = np.vstack([yol.xy[:i], y2.xy, yol.xy[j + 1:]])
            s = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
            yol = Y.Yol(xy, np.unwrap(np.r_[yol.aci[:i], y2.aci, yol.aci[j + 1:]]), np.r_[yol.kappa[:i], y2.kappa, yol.kappa[j + 1:]], s)
            d = olc(yol)
        return yol, d

    def _yol_ver(self, yol, geri=False, yavas=None):
        self.yol = yol
        if geri:
            v = Y.hiz_siniri(yol, V_GERI, a_yan=0.6, a_fren=0.6)
        else:
            v = Y.hiz_siniri(yol, self.v_max, dingil=self.arac.dingil if self.ayar.direksiyon_hizi else None)
            if yavas is not None:
                v[(yol.s >= yavas[0]) & (yol.s <= yavas[1])] = np.minimum(v[(yol.s >= yavas[0]) & (yol.s <= yavas[1])], V_GEC)
                ds = np.diff(yol.s)
                for i in range(len(v) - 2, -1, -1):
                    v[i] = min(v[i], math.sqrt(v[i + 1] ** 2 + 2.0 * ds[i]))
        self.surucu.yol_ver(yol, v, geri)
        self.dur_s, self.son_surum, self.catisma = None, -1, None

    # ------------------------------------------------------------------ engel geometrisi
    def _catisma(self, menzil=36.0, pay=0.25):
        """Suruluen yolun ilerisinde govdenin engele pay'dan cok yaklastigi ilk ve son s. Yoksa None."""
        E = self.algi.engel
        if not len(E):
            return None
        i, yl = self.surucu.i, self.yol
        j = int(np.searchsorted(yl.s, yl.s[i] + menzil))
        ix = np.arange(i, max(i + 1, j), 2)
        E = E[np.hypot(*(E - yl.xy[i]).T) < menzil + 10]
        if not len(E):
            return None
        a = yl.aci[ix]
        c, s = np.cos(a), np.sin(a)
        dx, dy = E[:, 0] - yl.xy[ix, 0][:, None], E[:, 1] - yl.xy[ix, 1][:, None]
        u, _, _ = Y.dikdortgen_uzaklik(dx * c[:, None] + dy * s[:, None], -dx * s[:, None] + dy * c[:, None], self.arac)
        k = np.nonzero(u.min(1) < pay)[0]
        return (float(yl.s[ix[k[0]]]), float(yl.s[ix[k[-1]]])) if len(k) else None

    def _kenar(self, p, n, e, yon):
        """Yol kenarinin tam yeri: e'den disari dogru isaretli uzakligin sifir oldugu nokta."""
        q = e + yon * np.array([0.0, 0.05, 0.1])
        d = self.h.disari(p + q[:, None] * n)
        return float(np.interp(0.0, d, q)) if d[-1] > d[0] else float(e)

    def _kesit(self, ref):
        """ref boyunca (1 m arayla) enine kesit: yol araligi ve engelsiz araliklar. Engel olmayan kesitte None."""
        R = Y.ornekle(ref, 0.5)
        t = np.gradient(gaussian_filter1d(R, 2, axis=0, mode="nearest"), axis=0)
        t /= np.hypot(t[:, 0], t[:, 1])[:, None]
        n = np.c_[-t[:, 1], t[:, 0]]
        e = np.arange(-10, 10.01, 0.1)
        ic = self.h.disari(R[:, None] + e[None, :, None] * n[:, None]) < 0.0
        E = self.algi.engel
        orta = len(e) // 2
        yat = cKDTree(self.algi.yatan.halka) if self.ayar.yatan and len(self.algi.yatan.halka) else None
        kes = []
        for i in range(len(R)):
            v = E - R[i]
            g = np.abs(v @ t[i]) < 0.45
            if not g.any():
                kes.append(None)
                continue
            y = v[g] @ n[i]
            y = y[np.abs(y) < 10]
            if not ic[i].any():
                kes.append(None)
                continue
            m0 = orta if ic[i, orta] else int(np.nonzero(ic[i])[0][np.abs(np.nonzero(ic[i])[0] - orta).argmin()])
            l = m0
            while l > 0 and ic[i, l - 1]:
                l -= 1
            r = m0
            while r < len(e) - 1 and ic[i, r + 1]:
                r += 1
            sg, sl = self._kenar(R[i], n[i], e[l], -1), self._kenar(R[i], n[i], e[r], 1)
            if yat is not None and yat.query(R[i])[0] < 7.0 and (np.abs((yat.data - R[i]) @ t[i]) < 0.45).any():      # tur 5: yatan insanin yaninda payi insandan yana kullan, kaldirima 5 cm yaklas
                sg, sl = sg - 0.35, sl + 0.35
            ustu = np.sort(y[(y > sg - 0.3) & (y < sl + 0.3)])
            if not len(ustu):
                kes.append(None)
                continue
            u = np.r_[sg, np.clip(ustu, sg, sl), sl]            # ardisik noktalar arasindaki bosluklar
            ar = [(float(a_), float(b_)) for a_, b_ in zip(u[:-1], u[1:]) if b_ - a_ > 0.45]
            kes.append(ar)
        return R, n, kes

    def _gecis_plani(self, g):
        """Engelin yanindan gecen yol ara. -> (sonuc, bosluk) ; sonuc: Yol tuple'i, 'dar', 'olmadi', 'bekle'"""
        ana, L = self.ana, self.arac
        i = int(np.argmin(np.hypot(*(ana.xy - (g.x, g.y)).T)))
        # baslangic: yavas giderken bir saniye sonrasi, dururken simdiki yer
        bas_i, on = self.surucu.i, None
        if g.hiz > 0.5:
            k = int(np.searchsorted(self.yol.s, self.yol.s[bas_i] + g.hiz * 0.6 + 0.5))
            k = min(k, len(self.yol.xy) - 1)
            on = (bas_i, k)
            bx, by, ba = *self.yol.xy[k], self.yol.aci[k]
            i = int(np.argmin(np.hypot(*(ana.xy - (bx, by)).T)))
        else:
            bx, by, ba = g.x, g.y, g.aci
        s0 = ana.s[i]
        j = int(np.searchsorted(ana.s, s0 + 50))
        kes_yol = ana.xy[i:j:2]
        if len(kes_yol) < 8:
            return "olmadi", 0.0
        R, n, kes = self._kesit(kes_yol)
        dolu = [k for k, q in enumerate(kes) if q is not None]
        gerek = L.genislik + 2 * YAN_PAY - (0.15 if self.ayar.gecis_histerezis and self.durum == "GEC" else 0.0)
        if not dolu:
            bosluk = 99.0
        else:
            bosluk = min((max([b - a for a, b in kes[k]], default=0.0)) for k in dolu)
        if bosluk < gerek:
            return "dar", bosluk
        son = (dolu[-1] if dolu else 0) * 0.5
        bitis = min(ana.s[-1], s0 + son + 26.0)
        j = int(np.searchsorted(ana.s, bitis))
        j = min(j, len(ana.xy) - 1)
        a_ref = ana.xy[i:j + 1]
        u = np.array([math.cos(ba), math.sin(ba)])
        k = 0
        while k < len(a_ref) - 3 and (a_ref[k] - (bx, by)) @ u < 1.5:
            k += 1
        ref = np.vstack([[bx, by], a_ref[k:]])
        # aday yan kaymalar: her kesitte uygun araliktaki en yakin / en genis / sol / sag
        w = L.genislik / 2 + YAN_PAY
        adaylar = []
        for tarz in ("yakin", "genis", "sol", "sag"):
            d = np.full(len(R), np.nan)
            for q in dolu:
                u_ = [(a + w, b - w) for a, b in kes[q] if b - a >= gerek - 0.05]
                if not u_:
                    d = None
                    break
                o = [(min(max(0.0, a), b) if a <= b else (a + b) / 2) for a, b in u_]
                if tarz == "yakin":
                    d[q] = min(o, key=abs)
                elif tarz == "genis":
                    m = max(range(len(u_)), key=lambda z: u_[z][1] - u_[z][0])
                    d[q] = o[m]
                else:
                    d[q] = max(o) if tarz == "sol" else min(o)
            if d is None:
                continue
            if any(np.allclose(np.nan_to_num(d), np.nan_to_num(e_), atol=0.3) for e_ in adaylar):
                continue
            adaylar.append(d)
        E = self.algi.engel
        E = E[np.hypot(*(E - (bx, by)).T) < 70]
        en, en_m = None, 1e9
        Rs = np.r_[0, np.cumsum(np.hypot(*np.diff(R, axis=0).T))]
        for d in adaylar:
            f = np.zeros(len(R))
            ok = ~np.isnan(d)
            if ok.any():
                q = np.nonzero(ok)[0]
                f = np.interp(np.arange(len(R)), q, d[q])
                on_, ark = int((L.on + 1) / 0.5), int((L.arka + 1) / 0.5)
                a0, a1 = max(0, q[0] - on_), min(len(R) - 1, q[-1] + ark)
                g_ = np.zeros(len(R))
                x_ = np.arange(len(R))
                orta = (x_ >= a0) & (x_ <= a1)
                g_[orta] = f[orta]
                rmp = 16
                g_[:a0] = f[a0] * np.clip(1 - (a0 - x_[:a0]) / rmp, 0, 1)
                g_[a1 + 1:] = f[a1] * np.clip(1 - (x_[a1 + 1:] - a1) / rmp, 0, 1)
                f = gaussian_filter1d(g_, 3)
            RR = Y.ornekle(ref)
            t = np.gradient(gaussian_filter1d(RR, 1, axis=0, mode="nearest"), axis=0)
            t /= np.hypot(t[:, 0], t[:, 1])[:, None]
            nn = np.c_[-t[:, 1], t[:, 0]]
            yer = np.array([np.argmin(np.hypot(*(R - p).T)) for p in RR])
            bas0 = RR + f[yer][:, None] * nn
            for ep in (0.6, 0.45):
                yl, den = self._yumusat(ref, ba, engel=E, baslangic=bas0, engel_pay=ep, engel_sinir=0.32)
                if yl is not None:
                    break
            if yl is None:
                continue
            m = float(np.abs(f).max()) + 20 * float(np.mean(yl.kappa ** 2))
            if m < en_m:
                en, en_m = (yl, f), m
        if en is None:
            return "olmadi", bosluk
        yl, f = en
        if self._karsida_suphe(yl, g):
            return "bekle", bosluk
        # on parca + gecis + ana yolun kalani
        P = [yl.xy]
        if on is not None and on[1] > on[0]:
            P.insert(0, self.yol.xy[on[0]:on[1]])
        xy = np.vstack(P + [ana.xy[j + 1:]]) if j + 1 < len(ana.xy) else np.vstack(P)
        aci = np.concatenate(([self.yol.aci[on[0]:on[1]]] if len(P) == 2 else []) + [yl.aci] + ([ana.aci[j + 1:]] if j + 1 < len(ana.xy) else []))
        kap = np.concatenate(([self.yol.kappa[on[0]:on[1]]] if len(P) == 2 else []) + [yl.kappa] + ([ana.kappa[j + 1:]] if j + 1 < len(ana.xy) else []))
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
        bas_s = float(s[len(P[0])] if len(P) == 2 else 0.0)
        uz = Y.Yol(xy, np.unwrap(aci), kap, s)
        if self.ayar.ek_onar:                                   # ek yerlerinde kirik kalabilir: bozuksa cevresini yeniden eniyile
            def olc(y_):
                d_ = Y.denetle(y_, self.h, L, E)
                k_ = np.abs(y_.kappa)
                k_[:4] = 0
                d_["kotu"] = sorted(list(d_["s_dizi"][d_["disari_dizi"] > DISARI_SINIR]) + list(y_.s[k_ > L.egrilik]))
                return d_
            d_ = olc(uz)
            sinir = bas_s + yl.uz - 14.0                        # yalniz gecisten sonraki ek; gecisin kendisi zaten denetlendi
            if d_["kotu"] and d_["kotu"][-1] > sinir:
                d_["kotu"] = [q for q in d_["kotu"] if q > sinir]
                y2, d2 = self._onar(uz, d_, lambda y_: {**(z := olc(y_)), "kotu": [q for q in z["kotu"] if q > sinir]}, yari=22.0)
                if not d2["kotu"] and d2["engel"] >= min(0.3, d_["engel"]):
                    uz = y2
        d0 = (dolu[0] * 0.5 if dolu else 0.0)
        return (uz, (max(0.0, bas_s + d0 - L.on - 9.0), bas_s + son + L.arka + 3.0)), bosluk

    def _tasti(self, g):
        """Govdenin sol on kosesi karsi seride girdi mi?"""
        k = self.arac.kose(g.x, g.y, g.aci)[0]
        q = self.h.bul(*k, yari=3.0)
        return q is not None and math.cos(self.h.parcalar[q[0]].aci[q[1]] - g.aci) < -0.5

    def _karsida_suphe(self, yl, g):
        """Gecis karsi seride tasiyorsa: ileride 40 m icinde dogrulanmamis (hareketli olabilecek) nokta var mi?"""
        S = self.algi.suphe
        if not len(S):
            return False
        S = S[np.hypot(*(S - (g.x, g.y)).T) < KARSI_BOSLUK + self.arac.on]
        u = np.array([math.cos(g.aci), math.sin(g.aci)])
        S = S[(S - (g.x, g.y)) @ u > 0]
        if not len(S):
            return False
        tas = False
        for k in range(0, len(yl.xy), 8):                       # govdenin sol kenari karsi seritte mi
            sol = yl.xy[k] + self.arac.genislik / 2 * np.array([-math.sin(yl.aci[k]), math.cos(yl.aci[k])])
            q = self.h.bul(*sol, yari=3.0, kavsak=False)
            if q and math.cos(self.h.parcalar[q[0]].aci[q[1]] - yl.aci[k]) < -0.8:
                tas = True
                break
        if not tas:
            return False
        for p in S:                                             # kendi seridimizdeki degil, karsi seritteki supheli noktalar
            q = self.h.bul(*p, yari=3.0)
            if q and math.cos(self.h.parcalar[q[0]].aci[q[1]] - g.aci) < 0.5:
                return True
        return False

    # ------------------------------------------------------------------ kapali yol
    def _kapali(self, g, bosluk):
        """Yol kapali: bildir, geri cekil, yeni rota."""
        E = self.algi.engel
        s = self.catisma[0] if self.catisma else self.yol.s[self.surucu.i] + 10
        i = int(np.searchsorted(self.yol.s, s + self.arac.on))
        i = min(i, len(self.yol.xy) - 1)
        p = self.yol.xy[i]
        if len(E):                                              # engelin kendisine en yakin yol noktasi
            c = E[np.hypot(*(E - p).T).argmin()]
            i = int(np.hypot(*(self.yol.xy - c).T).argmin())
            p = self.yol.xy[i]
        kare = max([k["kare"] for k in self.algi.kumeler() if np.hypot(*(k["merkez"] - p)) < 8] or [0])
        if not self.bildirim:
            self._not(g.t, "kapali_bildirim_yok", bosluk=round(bosluk, 2))
            self._dur(g, "TAKILDI")
            return
        b = self.servis.bildir(g.t, float(p[0]), float(p[1]), float(self.yol.aci[i]), bosluk, kare)
        self._not(g.t, "kapali_bildirildi", bosluk=round(bosluk, 2), yer=[b["x"], b["y"]], kapanan=len(b["kapanan_yol"]))
        self._geri_plan(g)

    def _geri_izi(self, g):
        """Simdiki yerden geriye: gecilen iz + gerekirse haritadan onceki serit."""
        iz = np.array(self.iz) if self.iz else np.zeros((0, 3))
        if len(iz) and np.hypot(iz[-1, 0] - g.x, iz[-1, 1] - g.y) < 0.05:
            iz = iz[:-1]
        iz = np.vstack([iz, [g.x, g.y, g.aci]]) if len(iz) else np.array([[g.x, g.y, g.aci]])
        uz = float(np.hypot(*np.diff(iz[:, :2], axis=0).T).sum()) if len(iz) > 1 else 0.0
        ek = None
        if uz < 90:
            x, y, a = iz[0]
            q = self.h.bul(x, y, a)
            if q:
                p, i = q
                c = [self.h.parcalar[p].xy[:i + 1]]
                top, on = self.h.parcalar[p].s[i], p
                while top < 60 and self.h.parcalar[on].once:
                    # en duz gelen onceki serit
                    on = min(self.h.parcalar[on].once, key=lambda z: abs(math.remainder(self.h.parcalar[z].aci[0] - self.h.parcalar[on].aci[-1], 2 * math.pi)))
                    c.insert(0, self.h.parcalar[on].xy)
                    top += self.h.parcalar[on].uz
                r = np.vstack(c)
                if len(r) > 6 and np.hypot(*(r[-1] - (x, y))) < 6:
                    r = np.vstack([r[:-2], [x, y]])
                    # ters cevrilmis baslangic: iz[0] pozunda biten ileri yol
                    t = Y.yumusat(r[::-1], self.h, self.arac_ters(), bas_aci=a + math.pi)
                    den = Y.denetle(Y.Yol(t.xy, t.aci + math.pi, t.kappa, t.s), self.h, self.arac)
                    if den["disari"] < DISARI_SINIR and den["kappa"] < self.arac.egrilik:
                        ek = np.c_[t.xy, t.aci + math.pi]
        iz = iz[::-1]
        if ek is not None:
            iz = np.vstack([iz, ek[1:]])
        d = np.r_[True, np.hypot(*np.diff(iz[:, :2], axis=0).T) > 1e-3]
        return iz[d]

    def arac_ters(self):
        """Ayni govde, burnu ters yonde sayilir (geri uzatma icin)."""
        from beyin.arac import AracOlcu
        a = self.arac
        return AracOlcu(a.uzunluk, a.genislik, a.dingil, a.on, a.direksiyon)

    @staticmethod
    def _geri_yolu(G):
        """Izin tersi. Egrilik govdenin egriligidir: geri giderken aci degisimi / yol, eksi isaretli."""
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(G[:, :2], axis=0).T))]
        a = np.unwrap(G[:, 2])
        u = np.arange(0, s[-1], 0.25) if s[-1] > 1 else s
        x, y, a = np.interp(u, s, G[:, 0]), np.interp(u, s, G[:, 1]), gaussian_filter1d(np.interp(u, s, a), 2, mode="nearest")
        k = -np.gradient(a, u) if len(u) > 2 else np.zeros(len(u))
        return Y.Yol(np.c_[x, y], a, gaussian_filter1d(k, 2), u)

    def _geri_plan(self, g):
        G = self._geri_izi(g)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(G[:, :2], axis=0).T))]
        aday = []
        for d in np.arange(0.0, s[-1] + 0.01, 3.0):
            i = int(np.searchsorted(s, d))
            i = min(i, len(G) - 1)
            yer = self.h.bul(*G[i], yari=5.0)
            if yer is None:
                continue
            r = self.servis.rota(yer, self.hedefler)
            if r is not None:
                aday.append((r["uz"] + 3.0 * d, i, d, r))
        aday.sort(key=lambda q: q[0])
        arka = self._arka_engel()
        en, deneme = None, 0
        for tahmin, i, d, r in aday:
            if en is not None and tahmin >= en[0] or deneme >= 30:
                break
            if d > 0.5 and len(arka) and i > 2:                  # geri giderken arkada engel var mi
                gy = Y.Yol(G[:i + 1, :2], np.unwrap(G[:i + 1, 2]), np.zeros(i + 1), s[:i + 1])
                if Y.denetle(gy, self.h, self.arac, arka)["engel"] < self._geri_sinir(g, 0.15):
                    continue
            if not self._ilk_donus_olur(tuple(G[i]), r):
                if en is None and deneme < 6 and d > 25:         # tek cikis yolu baska donus olabilir
                    pass
                else:
                    continue
            deneme += 1
            y = self._ana_yol(tuple(G[i]))
            if y is not None and (en is None or 3.0 * d + y[0].uz < en[0]):
                en = (3.0 * d + y[0].uz, i, d, y)
        if self.ayar.don_hesap or (self.ayar.manevra and en is None):
            m = self._don_ara(g, G, s, en[0] if en is not None else 1e9)
            if m is not None:
                _, i, d, hedef, P = m
                self._not(g.t, "manevrayla_don", geri=round(float(d), 1), parca=len(P), yerine=None if en is None else round(float(en[2]), 1))
                self.man_hedef = (hedef, P)
                if d <= 0.5:
                    self._manevra_basla(g, P, hedef)
                else:
                    self.sonraki = None
                    self._yol_ver(self._geri_yolu(G[:i + 1]), geri=True)
                    self.durum = "GERI"
                return
        if en is not None:
            _, i, d, self.sonraki = en
            if d <= 0.5:
                self._yeni_rota(g)
                return
            self._yol_ver(self._geri_yolu(G[:i + 1]), geri=True)
            self.durum = "GERI"
            self._not(g.t, "geri", mesafe=round(float(d), 1))
            return
        if self.ayar.dar_kavsak and self._zor_yol_dene(g, G, s):
            return
        self._not(g.t, "acik_yol_yok")
        self._dur(g, "YOL_YOK")

    # ------------------------------------------------------------------ tur 3: ileri-geri manevra (kaynak: Kuzey'in surucu.py/_manevra, _cikis_dene; bizim yapiya gore yazildi)
    def _manevra_ara(self, poz, H, sinir=20000):
        from beyin import manevra as M
        E = self._cisimler()
        yer = M.Yer(self.h, self.arac, E, poz[0], poz[1], govde_izin=0.6, gecit=self.ayar.gecit, yol_engel=self.algi.engel, poz=poz)
        e, u = yer.uygun(H[:, 0], H[:, 1], H[:, 2])
        H = H[(e > 0.15) & (u < 0.05) & (yer.govde_disi(H[:, 0], H[:, 1], H[:, 2]) < 0.05)]      # sonunda govde yolun icinde olsun: oradan duz surus baslayacak
        if not len(H):
            return None
        t0 = time.time()
        P = M.ara(tuple(float(q) for q in poz), H, yer, sinir=sinir, yanal_tol=0.4, yon_tol=math.radians(8))
        self.man_hesap += time.time() - t0                        # yalniz olcum: benzetim saati hesap suresini saymaz
        return P

    def _cisimler(self):
        """Engeller + son taramadaki yol disi cisimler (bina, duvar): manevrada govde kaldirimin ustune sarkabilir."""
        return np.vstack([self.algi.engel, self.algi.tum]) if len(self.algi.tum) else self.algi.engel

    @staticmethod
    def _hedef_pozlar(yol, s0, s1, yan=(0.0, -1.0, 1.0, -1.8, 1.8, -3.0, 3.0, -4.5, 4.5)):
        q = np.arange(s0, min(s1, yol.s[-1]), 1.0)
        x, y, a = np.interp(q, yol.s, yol.xy[:, 0]), np.interp(q, yol.s, yol.xy[:, 1]), np.interp(q, yol.s, np.unwrap(yol.aci))
        return np.vstack([np.c_[x - np.sin(a) * d, y + np.cos(a) * d, a] for d in yan]) if len(q) else np.zeros((0, 3))

    def _manevra_gecis(self, g):
        """Engelin yaninda yer var ama tek hamlede sigmiyor: engelin otesindeki pozlara ileri-geri yol ara. Ayni yerde en cok 2 kez."""
        if sum(math.hypot(q[0] - g.x, q[1] - g.y) < 12 for q in self.man_say) >= 2 or self.catisma is None:
            return False
        self.man_say.append((g.x, g.y))
        H = self._hedef_pozlar(self.yol, self.catisma[1] + 1.5, self.catisma[1] + 18.0)
        for _ in range(3):
            P = self._manevra_ara((g.x, g.y, g.aci), H)
            if not P:
                return False
            z = P[-1][0]
            if self._ana_yol((float(z.xy[-1, 0]), float(z.xy[-1, 1]), float(z.aci[-1]))) is not None:      # vardigi yerden yola devam edilebilmeli
                self._manevra_basla(g, P, H)
                return True
            H = H[np.hypot(*(H[:, :2] - z.xy[-1]).T) > 2.0]
        return False

    def _manevra_basla(self, g, P, H, onarim=0):
        """H: manevranin varacagi pozlar; yarida kalirsa bulundugu yerden ayni pozlara yeniden aranir (onarim: kacinci kez)."""
        self.man_H, self.man_onarim, self.man_dar = H, onarim, False
        self.man_duz = len(P) == 1 and not P[0][1] and not onarim      # yalniz ileri: gelinen iz surer, gerekirse ayni yoldan geri cikilir
        self.man, self.durum, self.man_t = list(P), "MANEVRA", None
        self._not(g.t, "manevra", parca=len(P), boy=round(sum(p.uz for p, _ in P), 1))
        self._yol_ver(*self.man[0])
        self.surucu.hiz = np.minimum(self.surucu.hiz, Y.hiz_siniri(self.yol, 1.2, a_yan=0.6, a_fren=0.6))

    def _manevra_adim(self, g):
        self.surucu.ilerle(g.x, g.y)
        yl, i, geri = self.yol, self.surucu.i, self.man[0][1]
        if self.man_duz and g.hiz > 0.05 and (not self.iz or math.hypot(self.iz[-1][0] - g.x, self.iz[-1][1] - g.y) > 0.25):
            self.iz.append((g.x, g.y, g.aci))
        kalan = yl.s[-1] - yl.s[i]
        dur = Komut(self.surucu.son_dir, 0.0, 1.0, geri)
        if kalan < 0.4 and abs(g.hiz) < 0.1 or kalan < 0.12:
            if abs(g.hiz) > 0.05:
                return dur
            self.man.pop(0)
            if self.man:
                self._yol_ver(*self.man[0])
                self.surucu.hiz = np.minimum(self.surucu.hiz, Y.hiz_siniri(self.yol, 1.2, a_yan=0.6, a_fren=0.6))
                return dur
            self.bak_ilk = None
            if not self.man_duz:
                self.iz = [(g.x, g.y, g.aci)]                      # manevradan onceki iz artik duz geri gidilemez
            y = self._ana_yol((g.x, g.y, g.aci))
            if y is None:
                self._geri_plan(g)
            else:
                self.sonraki = y
                self._yeni_rota(g)
            return dur
        a = float(yl.aci[i])
        kay = -(g.x - yl.xy[i, 0]) * math.sin(a) + (g.y - yl.xy[i, 1]) * math.cos(a)      # cizgiden yana kayma
        E = self._cisimler()
        if len(E) and g.lidar is not None:
            j = int(np.searchsorted(yl.s, yl.s[i] + 4.0))
            if j > i + 2:
                b = yl.kes(i, j)
                w = kay * np.exp(-(b.s - b.s[0]) / 4.0)[:, None] * np.c_[-np.sin(b.aci), np.cos(b.aci)]
                d = Y.denetle(Y.Yol(b.xy + w, b.aci, b.kappa, b.s), self.h, self.arac, E)["engel"]      # planin degil gidisin denetimi
                self.man_dar = d < 0.06 and d < self._uzaklik(g, E) - 0.02 or abs(kay) > 0.4
        if getattr(self, "man_dar", False):
            self.man_t = self.man_t or g.t
            if g.t - self.man_t > 1.5 and abs(g.hiz) < 0.1 and self.man_onarim < 3:
                P = self._manevra_ara((g.x, g.y, g.aci), self.man_H)
                if P:
                    self._manevra_basla(g, P, self.man_H, self.man_onarim + 1)
                    return dur
                self.man_onarim = 3
            if g.t - self.man_t > 5.0:                             # yol artik acik degil: bastan dusun
                self._not(g.t, "manevra_birakildi")
                self.man, self.man_t, self.man_dar = [], None, False
                if not self.man_duz:
                    self.iz = [(g.x, g.y, g.aci)]
                y = self._ana_yol((g.x, g.y, g.aci))
                if y is None or len(self.man_say) > 6:
                    self._geri_plan(g)
                else:
                    self.man_say.append((g.x, g.y))
                    self.sonraki = y
                    self._yeni_rota(g)
            return dur
        self.man_t = None
        fark = abs(math.atan(self.arac.dingil * float(yl.kappa[min(i + 2, len(yl.kappa) - 1)])) - self.surucu.dir_k)      # direksiyon yetismeden ilerleme
        return self.surucu.komut(g, 1.2 if fark < 0.12 else 0.5 if fark < 0.3 else 0.15)

    def _uzaklik(self, g, E):
        c, s = math.cos(g.aci), math.sin(g.aci)
        dx, dy = E[:, 0] - g.x, E[:, 1] - g.y
        return float(Y.dikdortgen_uzaklik(dx * c + dy * s, -dx * s + dy * c, self.arac)[0].min())

    # ------------------------------------------------------------------ tur 3 C6: tek hamlede donulemeyen kavsak
    def _zor_yol(self, poz, tur=8):
        """Yasak baglantilari manevrayla gecen rota. -> (kavsak onune kadar Yol ya da None, hedef pozlar, manevra parcalari) ya da None. Yalniz ilk dar kavsak planlanir; gecince yeniden dusunulur."""
        S = self.servis
        asil, ceza = S.yasak, S.ceza
        zor = set(asil) | self.zor_bag                            # ogrenilenler kalir: yoksa her kavsakta rota degisir, kamyon donup durur
        try:
            S.ceza = {**ceza, **{q: 1.0 + 80.0 / max(self.h.parcalar[q].uz, 1.0) for q in zor}}      # manevra ~80 m yola bedel
            for _ in range(tur):
                S.yasak = set(self.imkansiz)
                yer = self.h.bul(*poz, yari=5.0)
                r = S.rota(yer, self.hedefler) if yer else None
                if r is None:
                    return None
                L = r["parcalar"]
                k = next((i for i, p in enumerate(L) if i and (p in zor)), None)
                if k is None:                                      # yasaksiz rota var ama tek hamlede cikilamiyor
                    k = next((i for i, p in enumerate(L) if i and self.h.parcalar[p].kavsak), None)
                    if k is None:
                        return None
                q = L[k]
                if self.gecilen_dar.get(q, 0) >= 2:                # iki kez gecip yine buraya geldik
                    self.imkansiz.add(q)
                    continue
                self.zor_q = q
                c, no = S.cizgi(r)
                j = int(np.nonzero(no == q)[0][0])
                a = np.arctan2(*np.gradient(c, axis=0).T[::-1])
                sc = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
                son = sc[min(len(sc) - 1, int(np.nonzero(no == q)[0][-1]))]
                H = self._hedef_pozlar(Y.Yol(c, a, a * 0, sc), son + 5.0, son + 24.0, yan=(0.0, 0.8, 1.6, -0.6))
                yeni = None
                for once in (2.0, 7.0, 12.0):
                    m = sc[j] - once
                    if m < 2.0:                                    # zaten kavsagin dibindeyiz: buradan
                        P = self._manevra_ara(poz, H)
                        if P:
                            return None, H, P
                        break
                    i = int(np.searchsorted(sc, m))
                    p = (float(c[i, 0]), float(c[i, 1]), float(a[i]))
                    P = self._manevra_ara(p, H)
                    if not P:
                        continue
                    ref, nref = self._ref(poz, r)
                    if ref is None:
                        continue
                    n = int(np.hypot(*(ref - c[i]).T).argmin())
                    if n < 5:
                        continue
                    y, den = self._yumusat(ref[:n + 1], poz[2])
                    if y is not None:
                        return y, H, P
                    sr = np.r_[0, np.cumsum(np.hypot(*np.diff(ref[:n + 1], axis=0).T))]      # kavsaga kadar olan yolda baska bir yer tek hamlede olmuyor
                    m = int(np.clip(np.searchsorted(sr, den["kotu"][0]), 0, n))
                    yak = [z for z in range(max(0, m - 14), min(n + 1, m + 14)) if self.h.parcalar[int(nref[z])].kavsak and int(nref[z]) != q]
                    if yak:
                        yeni = int(nref[min(yak, key=lambda z: abs(z - m))])
                    break
                if yeni is not None and yeni not in zor:           # once orayi manevrayla gec
                    zor.add(yeni)
                    self.zor_bag.add(yeni)
                    continue
                self.imkansiz.add(q)
            return None
        finally:
            S.yasak, S.ceza = asil, ceza

    def _zor_basla(self, g, z):
        y, H, P = z
        self.gecilen_dar[self.zor_q] = self.gecilen_dar.get(self.zor_q, 0) + 1
        self._not(g.t, "dar_kavsak", uzaklik=round(y.uz, 1) if y is not None else 0.0, parca=len(P))
        if y is None:
            self._manevra_basla(g, P, H)
            return
        self.ana, self.zor = y, (H, P)
        self.rotalar.append(y.xy.copy())
        self._yol_ver(y)
        self.durum, self.kisa_geri, self.bak_t, self.bak_ilk = "SUR", 0, None, None

    def _zor_yol_dene(self, g, G, s):
        for d in (0.0, 15.0, 30.0, 45.0):
            if d > s[-1]:
                break
            i = min(int(np.searchsorted(s, d)), len(G) - 1)
            z = self._zor_yol(tuple(float(q) for q in G[i]))
            if z is None:
                continue
            if d < 0.5:
                self._zor_basla(g, z)
            else:
                self.zor_geri, self.sonraki = True, None
                self._yol_ver(self._geri_yolu(G[:i + 1]), geri=True)
                self.durum = "GERI"
                self._not(g.t, "geri", mesafe=round(float(d), 1))
            return True
        return False

    def _don_ara(self, g, G, s, sinir):
        """Izin uzerindeki birkac yerden, kavsakta ileri-geri manevrayla baska yola donmek (geldigi yola da). -> (maliyet, i, geri m, hedef pozlar, parcalar) ya da None
        Maliyet _geri_plan ile ayni birimde (m): duz yol 1, geri gidis 3; manevra suresi 5 m/sn sayilir."""
        from beyin import manevra as M
        aday, son = [], -9.0
        for d in np.arange(0.0, s[-1] + 0.01, 3.0):
            i = min(int(np.searchsorted(s, d)), len(G) - 1)
            p = G[i]
            c, q = math.cos(p[2]), math.sin(p[2])
            on = (p[0] + 2 * c, p[1] + 2 * q)                      # govdenin ortasi kavsagin 9 m yakininda mi?
            if not len(ix := self.h.agac.query_ball_point(on, 9.0)) or not self.h.Nk[ix].any():
                continue
            if d - son < 2.9 and d > 0:
                continue
            son = d
            for yer, ters in ((self.h.bul(*p, yari=5.0), False), (self.h.karsi_serit(p[0], p[1], p[2], yari=6.0), True)):
                r = self.servis.rota(yer, self.hedefler) if yer else None
                if r is not None:
                    aday.append((3.0 * d + r["uz"] + 60.0, i, d, r, ters))      # 60 m: en kisa manevra (~12 sn)
        aday.sort(key=lambda q: q[0])
        en, deneme = None, 0
        for alt, i, d, r, ters in aday:
            if alt >= (en[0] if en else sinir) or deneme >= 6:
                break
            deneme += 1
            c, _ = self.servis.cizgi(r)
            c = Y.ornekle(c)
            if len(c) < 24:
                continue
            t = np.gradient(gaussian_filter1d(c, 2, axis=0, mode="nearest"), axis=0)
            H = self._hedef_pozlar(Y.Yol(c, np.arctan2(t[:, 1], t[:, 0]), np.zeros(len(c)), np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]), 5.0, 26.0, yan=(0.0, 0.8, -0.6))
            P = self._manevra_ara(tuple(G[i]), H)
            if not P:
                continue
            m = 3.0 * d + r["uz"] + 5.0 * M.sure(P)
            if m < (en[0] if en else sinir):
                en = (m, i, d, H, P)
        return en

    def _geri_sinir(self, g, m):
        """Geri yolda engele en az uzaklik. Zaten engelin dibindeysek, simdikinden daha fazla yaklasmayan yol da olur."""
        E = self._arka_engel()
        if not self.ayar.dongu_kir or not len(E):
            return m
        c, s = math.cos(g.aci), math.sin(g.aci)
        dx, dy = E[:, 0] - g.x, E[:, 1] - g.y
        d = float(Y.dikdortgen_uzaklik(dx * c + dy * s, -dx * s + dy * c, self.arac)[0].min())
        return min(m, max(d - 0.03, -0.05))

    def _yeni_rota(self, g):
        self.zor = None
        self.ana, r = self.sonraki
        self.rotalar.append(self.ana.xy.copy())
        self._yol_ver(self.ana)
        self.durum, self.kisa_geri, self.bak_t = "SUR", 0, None
        self._not(g.t, "yeni_rota", uzunluk=round(self.ana.uz, 1))

    def _dur(self, g, durum):
        self.durum = durum
        self._not(g.t, durum)

    # ------------------------------------------------------------------ dongu
    @property
    def bitti(self):
        return self.durum in ("BITTI", "YOL_YOK", "TAKILDI")

    # ------------------------------------------------------------------ tur 5: yaya icin tedbirler
    def _arka_engel(self):
        """Geri giderken 'insan olabilir' halkasi sayilmaz: ondan uzaklasabilmeli (noktalarin kendisi sayilir)."""
        return self.algi.engel_ham if self.ayar.yatan else self.algi.engel

    def _yatan_not(self, g):
        for p in self.algi.yatan.nokta:
            m = p.mean(0)
            if all(math.dist(m, q) > 2.0 for q in self.algi.yatan.goruldu):
                self.algi.yatan.goruldu.append(tuple(m))
                self._not(g.t, "insan_olabilir", yer=[round(float(m[0]), 1), round(float(m[1]), 1)], boy=[round(q, 2) for q in dikdortgen(p)], uzaklik=round(float(np.hypot(*(m - (g.x, g.y)))) - self.arac.on, 1))

    def _yanindan(self, P, pay, menzil=22.0):
        """Surulen yolda govdenin P noktalarina pay'dan cok yaklastigi ilk yere kalan yol (m) ya da None."""
        yl, i = self.yol, self.surucu.i
        j = min(len(yl.s) - 1, int(np.searchsorted(yl.s, yl.s[i] + menzil)))
        ix = np.arange(i, j + 1, 2)
        P = P[np.hypot(*(P - yl.xy[i]).T) < menzil + 9]
        if not len(P) or not len(ix):
            return None
        c, s = np.cos(yl.aci[ix])[:, None], np.sin(yl.aci[ix])[:, None]
        dx, dy = P[:, 0] - yl.xy[ix, 0][:, None], P[:, 1] - yl.xy[ix, 1][:, None]
        k = np.nonzero(Y.dikdortgen_uzaklik(dx * c + dy * s, -dx * s + dy * c, self.arac)[0].min(1) < pay)[0]
        return float(yl.s[ix[k[0]]] - yl.s[i]) if len(k) else None

    def _supheli_hiz(self, g):
        """2: yolda dogrulanmamis nokta: ona varmadan rahatca durabilecek hiz."""
        S = self.algi.supheli() if self.ayar.say8 else ()
        u = self._yanindan(S, 0.5) if len(S) else None
        return None if u is None else max(2.0, math.sqrt(2 * 2.5 * max(u - 2.5, 0.0)))

    def _yatan_hiz(self, g):
        """3: insan olabilecek alcak cismin yanindan en cok 1,5 m/s."""
        Q = self.algi.yatan.nokta if self.ayar.yatan else ()
        u = self._yanindan(np.vstack(Q), YANI) if len(Q) else None
        return None if u is None else math.sqrt(GECIS_HIZI ** 2 + 2 * 1.0 * max(u - 1.0 - 0.6 * abs(g.hiz), 0.0))      # yavaslama 2 m kala bitmis olsun

    def _gorus_hiz(self, g):
        """5: gorusu kapatan yuksek enkazin yanindan yavas."""
        P = self.algi.perde() if self.ayar.kapali_gorus else ()
        v = None
        for pay, hiz in ((3.2, V_GEC), (5.5, 4.0)):                 # yakin enkazdan cikan insana daha az zaman kalir
            u = self._yanindan(P, pay) if len(P) else None
            if u is not None:
                q = math.sqrt(hiz ** 2 + 2 * 1.2 * max(u - 0.5, 0.0))
                v = q if v is None else min(v, q)
        return v

    def _tedbir(self, g):
        return min((v for v in (self._supheli_hiz(g), self._yatan_hiz(g), self._gorus_hiz(g)) if v is not None), default=None)

    def _yaya_freni(self, g, k, p):
        """4: izlenen insan ya da arac durma yolumuza girecekse (ya da rahat duramayacak kadar yakinsa) tam fren."""
        v = g.hiz
        if abs(v) < 0.3:
            return False
        if self.yaya_uz is not None and v > 0 and v * v / (2 * max(self.yaya_uz - 1.0, 0.2)) > 2.0:
            return True
        L = [z for z in self.takip.izler if z.tur and np.hypot(*z.v) > 0.25 and np.hypot(*(z.xy - p[:2])) < 24]      # duran insan icin Takip.sinir 4 m once durur; burada yalniz hareketliler
        if not L:
            return False
        S = abs(v) * 0.35 + v * v / (2 * 4.0) + 0.3
        s = np.linspace(0, S, 10)
        kap, yon = math.tan(k.direksiyon) / self.arac.dingil, 1 if v > 0 else -1
        a = p[2] + kap * s * yon
        x = p[0] + yon * np.cumsum(np.r_[0, np.diff(s) * np.cos((a[1:] + a[:-1]) / 2)])
        y = p[1] + yon * np.cumsum(np.r_[0, np.diff(s) * np.sin((a[1:] + a[:-1]) / 2)])
        c, q = np.cos(a)[:, None], np.sin(a)[:, None]
        for z in L:
            N, h = z.nokta[:: max(1, len(z.nokta) // 16)], z.v
            for kat in (1.0, 1.7):             # sabit hizla ve frenle variş zamani
                T = (s / abs(v) * kat)[:, None]
                dx, dy = N[:, 0] + h[0] * T - x[:, None], N[:, 1] + h[1] * T - y[:, None]
                d = Y.dikdortgen_uzaklik(dx * c + dy * q, -dx * q + dy * c, self.arac)[0].min(1)
                if d.min() < 0.35 and d.min() < d[0] - 0.05:
                    return True
        return False

    def _guvenli(self, g, k):
        """Son denetim: secilen direksiyonla durana kadar gidilecek yol engele degiyorsa fren. Planlayicidan bagimsizdir."""
        p = self.konum.poz if self.konum is not None and self.konum.kare and self.konum.poz else (g.x, g.y, g.aci)
        if self.ayar.guvenli_yaya and self.takip is not None and not self.bitti and self._yaya_freni(g, k, p):
            return Komut(k.direksiyon, 0.0, 1.0, k.geri)
        E = self._cisimler() if self.durum == "MANEVRA" else self._arka_engel() if k.geri else self.algi.engel
        if not len(E) or self.bitti:
            return k
        E = E[np.hypot(*(E - p[:2]).T) < self.arac.uzunluk + 8]
        if not len(E):
            return k
        L, v = self.arac, g.hiz if abs(g.hiz) > 0.2 else (-0.4 if k.geri else 0.4)
        S = abs(v) * 0.4 + v * v / (2 * 2.0) + 0.25                  # tepki + durma yolu
        s = np.linspace(0, S, 6) * (1 if v > 0 else -1)
        kap = math.tan(k.direksiyon) / L.dingil
        a = p[2] + kap * s
        x = p[0] + np.cumsum(np.r_[0, np.diff(s) * np.cos((a[1:] + a[:-1]) / 2)])
        y = p[1] + np.cumsum(np.r_[0, np.diff(s) * np.sin((a[1:] + a[:-1]) / 2)])
        c, q = np.cos(a)[:, None], np.sin(a)[:, None]
        dx, dy = E[:, 0] - x[:, None], E[:, 1] - y[:, None]
        d = Y.dikdortgen_uzaklik(dx * c + dy * q, -dx * q + dy * c, L)[0].min(1)
        if d.min() < 0.08 and d.min() < d[0] - 0.02:
            if self.fren_t is None:
                self.fren_t = g.t
                self._not(g.t, "son_an_freni", uzaklik=round(float(d.min()), 2))
            if g.t - self.fren_t > 6.0 and self.durum in ("SUR", "GEC", "GERI") and abs(g.hiz) < 0.1:       # bu yolla cikilamiyor: yeniden dusun
                self.fren_t, self.durum, self.bak_t = None, "BAK", g.t
                self.bak_ilk, self.kisa_geri = g.t, self.kisa_geri + 1
                y2 = self._ana_yol(p)
                if y2 is not None:
                    self.ana = y2[0]
                    self._yol_ver(self.ana)
                    self.bak_t = g.t
            return Komut(k.direksiyon, 0.0, 1.0, k.geri)
        if self.fren_t is not None and d.min() > 0.12:
            self.fren_t = None
        if k.geri and d.min() < 0.45 and abs(g.hiz) > 0.6:           # engelin dibinde geri giderken cok yavas
            return Komut(k.direksiyon, 0.0, max(k.fren, 0.3), True)
        return k

    def adim(self, g):
        k = self._adim_kor(g)
        if self.ayar.hareketsiz and not self.bitti:
            if self.kip_son is None or abs(g.hiz) > 0.05:
                self.kip_son = g.t
            elif g.t - self.kip_son > self.ayar.hareketsiz:      # hicbir nedenle sonsuza kadar beklenmez
                self._not(g.t, "ilerleyemiyor")
                self.servis.durum_bildir(g.t, float(g.x), float(g.y), "ilerleyemiyor")
                self._dur(g, "TAKILDI")
                return Komut(self.surucu.son_dir, 0.0, 1.0, False)
        return self._guvenli(g, k) if self.ayar.son_guvenlik else k

    def _adim_kor(self, g):
        if not self.ayar.lidar_kesik:
            return self._adim(g)
        if g.lidar is not None or self.lidar_t is None:
            self.lidar_t = g.t
        if g.t - self.lidar_t <= LIDAR_BEKLE:
            if self.kor:
                self.kor = False
                self._not(g.t, "lidar_geldi")
            return self._adim(g)
        if not self.kor:                                        # tarama gelmiyor: kor surme, dur
            self.kor = True
            self._not(g.t, "lidar_yok")
        if abs(g.hiz) < 0.1 or self.yol is None or self.bitti:
            return Komut(self.surucu.son_dir, 0.0, 1.0, self.durum == "GERI")
        k = self.surucu.komut(self.konum.duzelt(g) if self.konum is not None and self.konum.kare else g, 0.0)
        return Komut(k.direksiyon, 0.0, max(k.fren, 0.6), k.geri)

    def _adim(self, g):
        if self.konum is not None and (g.kenar is not None or self.konum.kare):   # kaldirim verisi yoksa hicbir sey degismez
            g = self.konum.duzelt(g)
            if self.ayar.engel_kaydir:
                kx, ky = self.konum.adim_kay
                self.algi.kaydir(self.konum.adim_kay)
                if kx or ky:                                    # az once gecilen iz de engelle birlikte kayar (eskisi kendi yerinde dogruydu)
                    n = len(self.iz)
                    for i in range(max(0, n - 60), n):
                        w = min(1.0, (i - (n - 60)) / 20.0)
                        self.iz[i] = (self.iz[i][0] + w * kx, self.iz[i][1] + w * ky, self.iz[i][2])
            if not self.konum.hazir:                            # yola cikmadan once dururken yerini bul (1 sn)
                return Komut()
        if g.lidar is not None:
            P = g.lidar
            if self.takip is not None:
                m = self.takip.guncelle(g.t, g.x, g.y, g.aci, P, g.yukseklik)
                P = P[~m]
            self.algi.guncelle(g.x, g.y, g.aci, P, None if g.yukseklik is None else g.yukseklik[~m] if self.takip is not None else g.yukseklik)
            if self.takip is not None:
                self._hareketliler(g, m)
            if self.ayar.alcak and g.alcak is not None:
                for x_, y_, h_, u_ in self.algi.alcak_guncelle(g.x, g.y, g.aci, self._alcak_suz(g)):
                    self._not(g.t, "alcak_engel", yer=[round(float(x_), 1), round(float(y_), 1)], yukseklik=round(float(h_), 2), uzaklik=round(float(u_), 1))
            if self.ayar.yatan:
                self._yatan_not(g)
            self.surucu.v_ust = self._tedbir(g) if self.durum in ("SUR", "GEC", "BAK") and self.yol is not None else None
            S = self.algi.suphe                                 # yakinda hareketli bir sey varken "kapali" denmez
            if len(S) and (np.hypot(*(S - (g.x, g.y)).T) < 30).any():
                self.hareket_t = g.t
        if self.durum == "BASLA":
            y = self._ana_yol((g.x, g.y, g.aci))
            if y is None and self.ayar.yedek_baslangic:         # konum birkac cm yanlis olabilir
                for q in (0.15, -0.15, 0.3, -0.3):
                    y = self._ana_yol((g.x - q * math.sin(g.aci), g.y + q * math.cos(g.aci), g.aci))
                    if y is not None:
                        break
            if y is None and (self.ayar.don_hesap or self.ayar.dar_kavsak):               # tek hamlede cikilamiyor: geri gidip ya da manevrayla cikmayi dene
                self._geri_plan(g)
                return Komut()
            if y is None:
                self._dur(g, "YOL_YOK")
                return Komut()
            self.sonraki = y
            self._yeni_rota(g)
        if self.bitti:
            return Komut(self.surucu.son_dir, 0.0, 1.0, False)
        if self.durum == "GERI":
            return self._geri_adim(g)
        if self.durum == "MANEVRA":
            return self._manevra_adim(g)
        if hasattr(self.servis, "gectim") and g.lidar is not None:
            self.servis.gectim(g.x, g.y, g.aci)
        # iz
        if g.hiz > 0.05 and (not self.iz or math.hypot(self.iz[-1][0] - g.x, self.iz[-1][1] - g.y) > 0.25):
            self.iz.append((g.x, g.y, g.aci))
        self.surucu.ilerle(g.x, g.y)
        if self.ayar.kose_yeniden and self.durum == "SUR" and self.catisma is None and g.t - self.kose_t > 0.7:
            self._kose_yeniden(g)
        s = self.yol.s[self.surucu.i]
        kalan = self.yol.s[-1] - s
        if self.zor is not None and (kalan < 1.5 and abs(g.hiz) < 0.15 or kalan < 0.3):      # dar kavsagin onundeyiz: buradan manevra
            if abs(g.hiz) > 0.05:
                return Komut(self.surucu.son_dir, 0.0, 1.0)
            (H, P), self.zor = self.zor, None
            P = self._manevra_ara((g.x, g.y, g.aci), H) or P
            self._manevra_basla(g, P, H)
            return Komut(0.0, 0.0, 1.0)
        if kalan < 1.5 and abs(g.hiz) < 0.15 or kalan < 0.3:
            self._dur(g, "BITTI")
            return Komut(0.0, 0.0, 1.0)
        # ilerideki engel
        if g.lidar is not None:
            self.catisma = self._catisma(pay=0.12 if self.ayar.gecis_histerezis and self.durum == "GEC" else 0.25)
        v = None
        if self.catisma is not None:
            uz = self.catisma[0] - s                            # govde bu kadar ilerleyince degecek
            if uz < 30 and g.t - self.son_plan > 0.5 and self.durum != "BAK":
                self.son_plan = g.t
                p, b = self._gecis_plani(g)
                if isinstance(p, tuple):
                    self._gec(g, p, b)
                    return self.surucu.komut(g)
                self.son_bosluk = b
            v = math.sqrt(max(0.0, 2 * 1.0 * (uz - 7.0)))       # engelden 7 m once dur
            if self.durum != "BAK" and (abs(g.hiz) < 0.1 and uz < 10.0):
                self.durum, self.bak_t = "BAK", g.t
                self.bak_ilk = getattr(self, "bak_ilk", None) or g.t
                self._not(g.t, "bak", uzaklik=round(uz, 1))
        elif self.durum == "BAK":
            self.durum, self.bak_ilk = "SUR", None
        if self.durum == "GEC" and len(self.algi.suphe) and not self._tasti(g):
            i = self.surucu.i                                   # henuz seridimizdeyiz: karsidan gelen varsa bekle
            if self._karsida_suphe(self.yol.kes(i, i + 120), g):
                v = 0.0
        if self.durum == "BAK":
            v = 0.0
            if g.t - self.bak_t >= BAK_SURE:
                p, b = self._gecis_plani(g)
                if isinstance(p, tuple):
                    self._gec(g, p, b)
                elif (p == "bekle" or g.t - self.hareket_t < 2.0) and g.t - self.bak_ilk < BEKLEME_SINIRI:
                    self.bak_t = g.t - BAK_SURE + 1.0           # 1 sn sonra yeniden bak
                elif (p == "olmadi" or self.ayar.manevra and b >= self.arac.genislik + 0.5) and self.kisa_geri < 2 and self._biraz_geri(g):      # sinirda olculen bosluga geriden bir daha bak
                    pass
                elif self.ayar.manevra and b >= self.arac.genislik + 0.5 and self._manevra_gecis(g):      # eski yontem yetmedi: son care
                    pass
                elif self.ayar.kapali_bekle and g.t - (self.bak_ilk or g.t - 99) < self.ayar.kapali_bekle:
                    self.bak_t = g.t - BAK_SURE + 1.0
                else:
                    self.bak_ilk = None
                    self._kapali(g, b)
        if self.bitti:
            return Komut(self.surucu.son_dir, 0.0, 1.0)
        return self.surucu.komut(g, v)

    def _kose_yeniden(self, g):
        """Konum duzeltmesi donusun ortasinda plani kaydirabilir: ayrilma buyukse onumuzdeki parcayi simdiki pozdan yeniden eniyile."""
        yl, i = self.yol, self.surucu.i
        j = min(len(yl.xy) - 1, int(np.searchsorted(yl.s, yl.s[i] + 24.0)))
        if j - i < 40 or np.abs(yl.kappa[i:min(j, i + 48)]).max() < 0.04:
            return
        a = yl.aci[i]
        e = -(g.x - yl.xy[i, 0]) * math.sin(a) + (g.y - yl.xy[i, 1]) * math.cos(a)
        da = math.remainder(g.aci - a, 2 * math.pi)
        if abs(e) < 0.12 and abs(da) < math.radians(2.5):
            return
        self.kose_t = g.t
        # simdiki yolu surdurseydik: sapma 8 m'de sonerek kapanir varsay
        t = np.clip((yl.s[i:j + 1] - yl.s[i]) / 8.0, 0, 1)
        sapma = (1 - t) ** 2 * e
        n = np.c_[-np.sin(yl.aci[i:j + 1]), np.cos(yl.aci[i:j + 1])]
        eski = Y.denetle(Y.Yol(yl.xy[i:j + 1] + sapma[:, None] * n, yl.aci[i:j + 1] + (1 - t) ** 2 * da, yl.kappa[i:j + 1], yl.s[i:j + 1] - yl.s[i]), self.h, self.arac)["disari"]
        ref = np.vstack([[g.x, g.y], yl.xy[i + 6:j + 1]])
        y2 = Y.yumusat(ref, self.h, self.arac, bas_aci=g.aci, yol_pay=0.30, w_ref=0.003, tur=35, kappa_max=0.97 * self.arac.egrilik)
        d = Y.denetle(y2, self.h, self.arac)
        if d["kappa"] > 1.02 * self.arac.egrilik or d["disari"] > eski - 0.03 or abs(math.remainder(float(y2.aci[-1] - yl.aci[j]), 2 * math.pi)) > 0.05:
            return
        xy = np.vstack([y2.xy, yl.xy[j + 1:]])
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
        yeni = Y.Yol(xy, np.unwrap(np.r_[y2.aci, yl.aci[j + 1:]]), np.r_[y2.kappa, yl.kappa[j + 1:]], s)
        top, dk = self.surucu.topla, self.surucu.dir_k
        self.ana = yeni
        self._yol_ver(yeni)
        self.surucu.topla, self.surucu.dir_k = top, dk

    def _gec(self, g, p, b):
        yl, yavas = p
        self._yol_ver(yl, yavas=yavas)
        if self.durum != "GEC":
            self._not(g.t, "gecis", bosluk=round(min(b, 99.0), 2))
        self.durum, self.bak_ilk = "GEC", None
        self.gec_son = float(yavas[1])                          # gecis bolumunun sonu (yalniz anlatim icin)

    def _alcak_suz(self, g):
        """Insanin ayagi, aracin tekeri alcak enkaz degildir: 0,7 m yakininda yuksek bir sey olan alcak noktalar atilir; hareketli izinin gectigi yerdeki eski kayitlar da silinir."""
        A = g.alcak
        if len(A) and len(g.lidar):
            from scipy.spatial import cKDTree
            Q = g.lidar if not self.ayar.yatan or g.yukseklik is None else g.lidar[g.yukseklik > 0.75]      # tur 5: 30-45 cm'lik cismin kendi noktalari onu elemesin
            A = A[cKDTree(Q).query(A[:, :2])[0] > 0.7] if len(Q) else A
        L = [z.nokta for z in self.takip.izler if z.tur] if self.takip is not None else []
        if L and self.algi.alcak:
            from scipy.spatial import cKDTree
            t = cKDTree(np.vstack(L))
            sil = [k for k, z in self.algi.alcak.items() if t.query((z[1], z[2]))[0] < 0.9]
            if sil:
                for k in sil:
                    del self.algi.alcak[k]
                E = [(z[1], z[2]) for z in self.algi.alcak.values() if len(z) == 6]
                self.algi._alcak_e = np.array(E) if E else None
        return A

    def _hareketliler(self, g, m):
        """Insan ve hareketli araclar: hiz siniri, bekleme nedeni; engel haritasindan izlerini sil."""
        L = [z for z in self.takip.izler if z.tur]
        if L:
            Q = np.vstack([z.nokta for z in L])
            if len(self.algi._engel):                               # daha once 'engel' diye yazilmis olabilir
                from scipy.spatial import cKDTree
                t = cKDTree(Q)
                sil = [k for k, h in self.algi.H.items() if t.query((h[2], h[3]))[0] < 0.6]
                if sil:
                    for k in sil:
                        del self.algi.H[k]
                        self.algi.bit.pop(k, None)              # tur 5: gorulme gecmisi de silinir
                    E = [(h[2], h[3]) for h in self.algi.H.values() if h[0] >= self.algi.esik]
                    self.algi._engel = np.array(E) if E else np.zeros((0, 2))
            Oy = [z.nokta for z in L if z.oynadi]
            yol = np.vstack(Oy) if Oy else np.zeros((0, 2))
            yol = yol[self.h.disari(yol) < (-0.1 if self.ayar.say8 else 0.4)] if len(yol) else yol      # tur 5: yolun disindaki iz karsidan gelen arac degil
            if len(yol):                                            # karsi seritten gelen: gecis icin 'suphe' olarak kalir
                self.algi.suphe = np.vstack([self.algi.suphe, yol]) if len(self.algi.suphe) else yol
        v, ne = None, None
        if self.yol is not None and self.surucu.yol is self.yol:
            v, ne, uz = self.takip.sinir(self.yol, self.surucu.i, g.hiz, g.t)
            self.yaya_uz = uz if ne else None
            if v is None and self.bekle and g.t - self.bos_t < 1.0:  # yol yeni bosaldi: 1 sn daha bekle
                v = 0.0 if abs(g.hiz) < 0.3 else None
            elif ne:
                self.bos_t = g.t
        self.surucu.v_ek = v
        if abs(g.hiz) > 0.1 or self.bekle or self.durum not in ("SUR", "GEC"):
            self.kipir_t = g.t
        elif g.t - self.kipir_t > 45.0:                         # neden yokken uzun sure durduk: bildiklerimizi bastan degerlendir
            self._not(g.t, "uzun_durdu")
            self.kipir_t = g.t
            for z in self.takip.izler:
                z.tur, z.kare = None, -10 ** 6
            y = self._ana_yol((g.x, g.y, g.aci))
            if y is not None:
                self.ana = y[0]
                self._yol_ver(self.ana)
                self.durum = "SUR"
        if ne and v < 2.0 and self.bekle != ne:
            self.bekle = ne
            z = self.takip.son
            self._not(g.t, ne, uzaklik=round(uz, 1), yer=[round(float(q), 1) for q in z.xy], boy=round(z.boy, 2), yuk=None if z.yuk is None else round(z.yuk, 2), hiz=round(float(np.hypot(*z.v)), 2), oynadi=z.oynadi, kare=z.kare,
                      yol_kenari=round(float(self.h.disari(z.xy[None])[0]), 2))
            self.bekle_neden = ("Yolda insan var", "Duruyorum, geçmesini bekliyorum.", "uyari") if ne == "insan" else ("Yolda araç var", "Hareket eden bir araç yolumu kesiyor, bekliyorum.", "uyari")
        elif self.bekle and v is None and g.t - self.bos_t >= 1.0:
            self._not(g.t, "yol_bosaldi")
            self.bekle, self.bekle_neden = None, None

    def _biraz_geri(self, g, mesafe=9.0):
        """Gecis icin yer var ama manevra sigmadi: biraz geri cekilip yeniden dene."""
        G = self._geri_izi(g)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(G[:, :2], axis=0).T))]
        i = min(int(np.searchsorted(s, mesafe)), len(G) - 1)
        if s[i] < 3:
            return False
        self.kisa_geri += 1
        self.sonraki = None
        self._yol_ver(self._geri_yolu(G[:i + 1]), geri=True)
        self.durum = "GERI"
        self._not(g.t, "biraz_geri", mesafe=round(float(s[i]), 1))
        return True

    def _geri_adim(self, g):
        while len(self.iz) > (0 if self.ayar.iz_duzelt else 1) and math.hypot(self.iz[-1][0] - g.x, self.iz[-1][1] - g.y) > 0.3 and \
                (self.iz[-1][0] - g.x) * math.cos(g.aci) + (self.iz[-1][1] - g.y) * math.sin(g.aci) > 0:
            self.iz.pop()
        self.surucu.ilerle(g.x, g.y)
        kalan = self.yol.s[-1] - self.yol.s[self.surucu.i]
        if kalan < 0.6 and abs(g.hiz) < 0.1 or kalan < 0.15:
            if abs(g.hiz) > 0.05:
                return Komut(self.surucu.son_dir, 0.0, 1.0, True)
            if self.zor_geri:                                   # dar kavsaktan gecmek icin geri geldik
                self.zor_geri = False
                self.iz = [(g.x, g.y, g.aci)]
                z = self._zor_yol((g.x, g.y, g.aci))
                if z:
                    self._zor_basla(g, z)
                    return Komut(0.0, 0.0, 1.0)
            if self.man_hedef is not None:                      # buraya manevrayla donmek icin geldik: gercek pozdan yeniden ara
                (H, P), self.man_hedef = self.man_hedef, None
                q = P[0][0]
                if math.hypot(q.xy[0, 0] - g.x, q.xy[0, 1] - g.y) > 0.4 or abs(math.remainder(q.aci[0] - g.aci, 2 * math.pi)) > 0.05:
                    P = self._manevra_ara((g.x, g.y, g.aci), H) or P      # plandan ayri yerde durduk: once buradan yeniden ara
                if P:
                    self._manevra_basla(g, P, H)
                    return Komut(0.0, 0.0, 1.0)
            if self.sonraki is None:                            # kisa geri: ayni rotaya don
                y = self._ana_yol((g.x, g.y, g.aci))
            else:                                               # gercek pozdan yeniden hesapla
                y = self._ana_yol((g.x, g.y, g.aci))
                if y is None or y[0].uz > self.sonraki[0].uz + 60:
                    y = self.sonraki
            if y is None:
                self._geri_plan(g)
                return Komut(0.0, 0.0, 1.0)
            kisa = self.kisa_geri
            self.sonraki = y
            self._yeni_rota(g)
            self.kisa_geri = kisa
            return Komut(0.0, 0.0, 1.0)
        # arkada engel
        E = self._arka_engel()
        v = None
        if len(E):
            i = self.surucu.i
            j = int(np.searchsorted(self.yol.s, self.yol.s[i] + 8))
            if j > i + 2:
                b = self.yol.kes(i, j)
                if Y.denetle(b, self.h, self.arac, E)["engel"] < self._geri_sinir(g, 0.1):
                    self._not(g.t, "geride_engel")
                    if self.ayar.dongu_kir:
                        self.takili = [q for q in self.takili if math.hypot(q[0] - g.x, q[1] - g.y) < 6] + [(g.x, g.y)]
                        if len(self.takili) == 3:               # bu engelle bas edemiyoruz: yolu kapali say
                            self._kapali(g, 0.0)
                            return Komut(0.0, 0.0, 1.0)
                        if len(self.takili) > 5:
                            self._not(g.t, "acik_yol_yok")
                            self._dur(g, "YOL_YOK")
                            return Komut(0.0, 0.0, 1.0)
                    self._geri_plan(g)
                    if self.durum != "SUR":
                        return Komut(0.0, 0.0, 1.0)
        return self.surucu.komut(g, v)
