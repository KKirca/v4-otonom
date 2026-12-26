"""Rota servisi: serit parcalari grafinda A*. Kapanan yolu ogrenir, yeni rota verir. Acik yol yoksa None doner (eski yola DEVAM ETMEZ)."""
import heapq
import json
import math
import numpy as np


class RotaServisi:
    def __init__(self, harita, bildirim_yolu=None, yasak=()):
        self.h, self.bildirim_yolu = harita, bildirim_yolu
        self.kapali = {}            # parca -> [sira, ...]  (o noktadan gecilemez)
        self.yasak = set(yasak)     # kamyonun donemedigi baglantilar
        self.ceza = {}              # parca -> maliyet carpani (belirsiz yollar)
        self.bildirimler = []

    # ---- kapatma ----
    def noktayi_kapat(self, x, y, aci, yari=9.0):
        """Noktadaki yolun butun seritlerini (iki yon) o noktada kapatir. -> kapanan parca numaralari"""
        ix = np.array(self.h.agac.query_ball_point((x, y), yari), dtype=int)
        n, u = np.array([-math.sin(aci), math.cos(aci)]), np.array([math.cos(aci), math.sin(aci)])
        kapanan = set()
        for i in ix:
            v = self.h.N[i] - (x, y)
            c = math.cos(self.h.Naci[i] - aci)
            if abs(v @ u) <= 1.0 and abs(c) > 0.85 and self._ayni_yuzey((x, y), self.h.N[i]) and abs(v @ n) < yari:
                p = int(self.h.Np[i])
                self.kapali.setdefault(p, [])
                if int(self.h.Ni[i]) not in self.kapali[p]:
                    self.kapali[p].append(int(self.h.Ni[i]))
                kapanan.add(p)
        return sorted(kapanan)

    def _ayni_yuzey(self, a, b):
        a, b = np.asarray(a, float), np.asarray(b, float)
        t = np.linspace(0, 1, 12)[:, None]
        return bool((self.h.disari(a + (b - a) * t) < 0.8).all())

    def bildir(self, t, x, y, aci, bosluk, kare, neden="gececek yer yok"):
        k = self.noktayi_kapat(x, y, aci)
        b = {"zaman_sn": round(t, 2), "x": round(x, 2), "y": round(y, 2), "enlem_boylam": self.h.enlem_boylam(x, y),
             "kapanan_yol": ["%d/%d/%d" % self.h.parcalar[p].anahtar for p in k], "kalan_bosluk_m": round(float(bosluk), 2),
             "kare": int(kare), "neden": neden}
        self.bildirimler.append(b)
        if self.bildirim_yolu:
            with open(self.bildirim_yolu, "a", encoding="utf-8") as f:
                f.write(json.dumps(b, ensure_ascii=False) + "\n")
        return b

    def durum_bildir(self, t, x, y, neden):
        """Hicbir yolu kapatmayan bildirim: kamyonun kendisi duruyor."""
        b = {"zaman_sn": round(t, 2), "x": round(x, 2), "y": round(y, 2), "enlem_boylam": self.h.enlem_boylam(x, y), "kapanan_yol": [], "neden": neden}
        if self.bildirim_yolu:
            with open(self.bildirim_yolu, "a", encoding="utf-8") as f:
                f.write(json.dumps(b, ensure_ascii=False) + "\n")
        return b

    # ---- arama ----
    def gecilir(self, p, bas=None, son=None):
        """Parcanin bas..son araliginda kapali nokta var mi?"""
        return not any((bas is None or i >= bas) and (son is None or i <= son) for i in self.kapali.get(p, ()))

    def hedefler(self, x, y, aci):
        """B noktasi: kendi seridi ve varsa karsi seridi."""
        h = [self.h.bul(x, y, aci, kavsak=False) or self.h.bul(x, y, aci)]
        k = self.h.karsi_serit(x, y, aci)
        return [q for q in h + [k] if q]

    def rota(self, bas, hedefler):
        """bas: (parca, sira). -> {'parcalar': [...], 'bas': sira, 'son': sira, 'uz': m} ya da None"""
        P = self.h.parcalar
        hed = {}
        for p, i in hedefler:
            hed.setdefault(p, []).append(i)
        B = np.array([P[p].xy[i] for p, i in hedefler])
        kus = lambda p: float(np.hypot(*(B - P[p].xy[0]).T).min())
        p0, i0 = bas
        for i in sorted(hed.get(p0, [])):
            if i > i0 and self.gecilir(p0, i0, i):
                return {"parcalar": [p0], "bas": i0, "son": i, "uz": float(P[p0].s[i] - P[p0].s[i0])}
        if not self.gecilir(p0, i0):
            return None
        yig, en, onc, bitti = [], {}, {}, set()
        g0 = P[p0].uz - P[p0].s[i0]
        for q in P[p0].sonra:
            if q not in self.yasak:
                en[q], onc[q] = g0, None
                heapq.heappush(yig, (g0 + kus(q), q, None))
        while yig:
            f, p, son = heapq.heappop(yig)
            if son is not None:                                     # (hedef dugumu)
                yol, q = [p], onc[p]
                while q is not None:
                    yol.append(q)
                    q = onc[q]
                return {"parcalar": [p0] + yol[::-1], "bas": i0, "son": son, "uz": f}
            if p in bitti:
                continue
            bitti.add(p)
            for i in hed.get(p, []):
                if i > 0 and self.gecilir(p, None, i):
                    heapq.heappush(yig, (en[p] + P[p].s[i], p, i))
            if not self.gecilir(p):
                continue
            g = en[p] + P[p].uz * self.ceza.get(p, 1.0)
            for q in P[p].sonra:
                if q in self.yasak or q in bitti:
                    continue
                if g < en.get(q, 1e18):
                    en[q], onc[q] = g, p
                    heapq.heappush(yig, (g + kus(q), q, None))
        return None

    def cizgi(self, r):
        """Rotanin serit orta cizgisi (N,2) ve her noktanin parca numarasi."""
        P, xy, no = self.h.parcalar, [], []
        for k, p in enumerate(r["parcalar"]):
            q = P[p].xy
            a = r["bas"] if k == 0 else 0
            b = r["son"] + 1 if k == len(r["parcalar"]) - 1 else len(q)
            xy.append(q[a:b])
            no.append(np.full(b - a, p))
        return np.vstack(xy), np.concatenate(no)
