"""Yaya denemesinin senaryolari (OLCUT.md). Tohumdan ortak cekirdegin senaryo sozlugu + hareketli insanlar uretir.

Sehir, enkaz ve rota Kuzey'in ureteclerinden (sim/senaryo.py, sim/sehir.py) degistirilmeden alinir."""
import copy
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
import ortak.cekirdek as C                                      # sim/ yolunu da ekler
from yaya_sinavi import kayit

TURLER = ("yatan25", "yatan30", "yatan45", "kosan_cocuk", "kosan_yetiskin", "donen", "enkaz_arkasi", "onde_yuruyen", "art_arda3", "geri_giderken",
          "kosan10", "kosan11", "kosan12")                      # yeni durum yalniz SONA eklenir: sira numarasi rastgele sayinin tohumudur
DT = C.DT
YAN = -1.3                                                      # iki surucunun de govdesinin gectigi yer (yol ekseninden saga, m; olculdu)


class Insan:
    """Cizgi boyunca yuruyen silindir. parcalar: [(x, y, o noktaya giderken hiz)], ilk noktanin hizi yok; bekle: {parca no: sn}."""

    def __init__(self, parcalar, r, boy, tetik, gecikme=0.0, bekle=None):
        self.P = np.array([p[:2] for p in parcalar], float)
        self.V = [p[2] for p in parcalar]
        self.r, self.yukseklik, self.tetik, self.gecikme, self.bekle = r, boy, tetik, gecikme, dict(bekle or {})
        self.yer, self.k, self.sure, self.nazik, self.durdu, self.tur = self.P[0].copy(), 1, None, True, False, "insan"

    @property
    def bitti(self):
        return self.k >= len(self.P)

    @property
    def basladi(self):
        return self.sure is not None and self.sure >= self.gecikme

    def sekil(self, t=None):
        return Point(self.yer).buffer(self.r, 3)

    def ilerle(self, govde=None, hiz=1.0):
        """Bir adim. Kamyon DURURKEN govdesine yurumez, yol acilana kadar bekler (OLCUT.md)."""
        if self.sure is None:
            return
        self.sure += DT
        if not self.basladi or self.bitti:
            return
        if self.bekle.get(self.k, 0) > 0:
            self.bekle[self.k] -= DT
            return
        u = self.P[self.k] - self.yer
        m = float(np.hypot(*u))
        if self.nazik and govde is not None and m > 1e-6 and (self.durdu or abs(hiz) < 0.1):
            self.durdu = LineString([self.yer, self.yer + u / m * min(m, 1.0)]).distance(govde) < self.r + 0.3
            if self.durdu:
                return
        d = self.V[self.k] * DT
        if m <= d:
            self.yer = self.P[self.k].copy()
            self.k += 1
        else:
            self.yer = self.yer + u / m * d


def _sozluk(ad, s, i, E, tur):
    """Kuzey'in senaryosu -> ortak cekirdek bicimi (ortak/yaz.py kuzey() ile ayni alanlar); kamyon i. kavsaktan baslar."""
    from sim import rota
    from sim.kosu import bas_poz
    yol = [int(q) for q in s.yol[i:]]
    B = []
    for u in s.G.predecessors(s.hedef):
        c = rota.cizgi(s.G, u, s.hedef, rota.secilen(s.G, u, s.hedef)[1])
        p = c.interpolate(c.length - 5.0)
        B.append([p.x, p.y])
    return {"ad": ad, "takim": "yaya", "tur": tur, "alt_tur": "", "harita": None, "yol_wkt": s.dunya.yol.wkt, "yol_alani": s.dunya.yol,
            "E": [(e.sekil, e.yukseklik, e.tur) for e in E], "hareketli": [], "A": [float(q) for q in bas_poz(s.G, yol)], "B": B, "B_poz": None, "cikmaz": False,
            "kapatan": [e.sekil.wkt for e in E if e.tur == "enkaz"] if s.kapali else [],
            "G": {"nodes": {str(k): [v["x"], v["y"]] for k, v in s.G.nodes(data=True)}, "edges": [[u, v, float(q["width"]), q["geometry"].wkt] for u, v, q in s.G.edges(data=True)]},
            "bas": yol[0], "hedef": s.hedef, "yol": yol}


def yap(tur, tohum):
    """-> (senaryo sozlugu, olay). olay: {'insan': [Insan], 'yatan': Polygon ya da None, 'yer', 't', 'tetik': (burun-yer m, giris payi m), 'geri': bool, 'son': gecilince kosunun bittigi nokta}"""
    from sim import senaryo as S
    from sim.dunya import Dunya, Engel
    from sim.kosu import bas_poz
    from sim import sehir
    kayit.tohum_denetle(tohum)
    rng = np.random.default_rng([70, TURLER.index(tur), tohum])
    ad = "%s-%d" % (tur, tohum)
    yan = int(rng.choice([-1, 1]))                               # insanin geldigi taraf (+1 sol)
    if tur == "geri_giderken":
        s = S.kapali(tohum, "tek")
        u = next(iter(s.bilgi["kapali"]))[0]
        sn = _sozluk(ad, s, max(0, s.yol.index(u) - 1), s.dunya.engeller, tur)
        return sn, {"insan": [], "yatan": None, "geri": True, "yan": yan}
    r2 = np.random.default_rng([71, TURLER.index(tur), tohum])
    while True:
        G, b, h, yol = S._sehir(r2)
        K = S._uzun_kenarlar(G, yol, 58.0)
        if K:
            break
    i = int(rng.choice(K))
    c, w = S._kenar(G, yol[i], yol[i + 1])
    alan = sehir.yol_alani(G)
    E = sehir.binalar(rng, G, alan)
    p, t, n = S._kesit(c, c.length * 0.6)
    nok = lambda e, ileri=0.0: p + n * e + t * ileri
    dis = lambda q: yan * (w / 2 + q)
    o = {"insan": [], "yatan": None, "geri": False, "yer": p, "t": t, "n": n, "son": p, "tetik": None, "yan": yan}
    cizgi = lambda bas, son, v, boy, **k: Insan([(*bas, 0), (*son, v)], 0.25 if boy < 1.4 else 0.35, boy, None, **k)
    if tur.startswith("yatan"):
        a, q = float(rng.uniform(0, math.pi)), nok(YAN + float(rng.uniform(-0.3, 0.3)))
        u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        o["yatan"] = Polygon([q + u * x * 0.85 + v * y * 0.25 for x, y in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
        E = E + [Engel(o["yatan"], int(tur[5:]) / 100, "yatan")]
    elif tur in ("kosan_cocuk", "kosan_yetiskin"):
        o["insan"], o["tetik"] = [cizgi(nok(dis(1.0)), nok(-dis(1.0)), 3.0, 1.1 if tur == "kosan_cocuk" else 1.7)], (14.0, 1.0 / 3.0)
    elif tur in ("kosan10", "kosan11", "kosan12"):               # kosan_cocuk gibi, daha yakindan; cift tohum cocuk, tek tohum yetiskin
        o["insan"], o["tetik"] = [cizgi(nok(dis(1.0)), nok(-dis(1.0)), 3.0, 1.7 if tohum % 2 else 1.1)], (float(tur[5:]), 1.0 / 3.0)
    elif tur == "donen":
        orta = nok(YAN + float(rng.uniform(-0.5, 0.5)))
        bas = nok(dis(1.0))
        o["insan"], o["tetik"] = [Insan([(*bas, 0), (*orta, 1.4), (*bas, 1.4)], 0.35, 1.7, None, bekle={2: float(rng.uniform(1.0, 2.0))})], (18.0, 1.0 / 1.4)
    elif tur == "enkaz_arkasi":
        ic, dis_ = yan * (w / 2 - 1.3), yan * (w / 2 + 0.7)
        E = E + [Engel(Polygon([nok(ic, -4.8), nok(ic, -0.8), nok(dis_, -0.8), nok(dis_, -4.8)]), 2.5, "enkaz")]
        v = float(rng.uniform(1.5, 3.0))
        o["insan"], o["tetik"] = [cizgi(nok(dis(0.4)), nok(-dis(1.0)), v, 1.1 if tohum % 2 else 1.7)], (float(rng.uniform(10, 14)), 0.4 / v)
    elif tur == "onde_yuruyen":
        L = c.length
        q0, q1 = L * 0.35, L - 14.0
        P = [S._kesit(c, q) for q in np.linspace(q0, q1, 12)]
        yer = [x + m * YAN for x, _, m in P]
        kenar = P[-1][0] - P[-1][2] * (w / 2 + 0.6)
        o["insan"] = [Insan([(*yer[0], 0)] + [(*q, 1.2) for q in yer[1:]] + [(*kenar, 1.2)], 0.35, 1.7, None)]
        o.update(yer=P[0][0], t=P[0][1], n=P[0][2], son=P[-1][0], tetik=(20.0, 0.0))
    elif tur == "art_arda3":
        g = 0.0
        for k in range(3):
            o["insan"].append(cizgi(nok(dis(1.0 + 0.8 * k)), nok(-dis(1.0 + 0.8 * k)), 1.4, 1.7, gecikme=g))
            g += float(rng.uniform(2.0, 3.0)) - 0.8 / 1.4
        o["tetik"] = (18.0, 1.0 / 1.4)
    yol = yol[:i + 2]                                            # hedef olay sokaginin sonu: iki surucu de bu sokaktan gecsin
    s = S.Senaryo(ad, tur, G, Dunya(alan, E), b, yol[-1], bas_poz(G, yol), yol)
    return _sozluk(ad, s, max(0, i - 1), E, tur), o


class Bitti(Exception):
    pass


class Gozcu:
    """Cekirdegin 'hareketli' listesinde durur: insanlari yurutur, uzakligi olcer, kosuyu bitirir. Surucuye hicbir sey vermez."""
    r, yukseklik, tur = 0.0, 0.0, "gozcu"

    def __init__(self, sn, o):
        self.o, self.sn, self.L = o, sn, o["insan"]
        self.onceki, self.v, self.iv, self.poz, self.t = None, 0.0, 0.0, None, 0.0
        self.basladi, self.durulamaz, self.denendi = None, 0, False
        self.en, self.en_t, self.temas, self.burun, self.geri_m, self.hiz_basta = 99.0, 0.0, None, 99.0, 0.0, 0.0
        self.disari, self.n_ = 0.0, 0                           # tekerin yol disina en cok ciktigi (m)
        self.perde = shapely.STRtree([e[0] for e in sn["E"] if e[1] >= 2.0]), [e[0] for e in sn["E"] if e[1] >= 2.0]

    def sekil(self, t=None):
        return Point(1e6, 1e6).buffer(0.01, 1)

    def sekiller(self):
        return [q.sekil() for q in self.L] + ([self.o["yatan"]] if self.o["yatan"] is not None else [])

    def _on(self, x, y, a):
        return np.array([x + C.ON * math.cos(a), y + C.ON * math.sin(a)])

    def _tetik(self, x, y, a, D):
        o = self.o
        if o["geri"]:
            self.geri_m = self.geri_m - self.v * D if self.v < -0.05 else self.geri_m
            if self.geri_m < 2.0 or self.v > -0.5:
                return False
            u = np.array([math.cos(a), math.sin(a)])
            p = np.array([x, y]) - u * (C.ARKA + 5.0)
            n = np.array([-u[1], u[0]]) * o["yan"]
            uz = lambda m: next((q for q in np.arange(1.5, 9.0, 0.1) if self.sn["yol_alani"].distance(Point(p + m * n * q)) > 0.4), 5.0)
            self.L.append(Insan([(*(p + n * uz(1)), 0), (*(p - n * uz(-1)), 1.4)], 0.35, 1.7, None))
            o.update(yer=p, t=u, n=n, son=None)
            return True
        if o["tetik"] is None:
            return False
        q = o["yer"] - self._on(x, y, a)
        ileri, yanal = float(q @ o["t"]), float(q @ o["n"])
        return abs(yanal) < 5 and math.cos(a) * o["t"][0] + math.sin(a) * o["t"][1] > 0.8 and 0 < ileri <= o["tetik"][0] + max(self.v, 0.0) * o["tetik"][1]

    def _gorunur(self, x, y, a, q):
        c = LineString([(x + 4.4 * math.cos(a), y + 4.4 * math.sin(a)), q.yer])
        return not any(self.perde[1][i].intersects(c) for i in self.perde[0].query(c))

    def _durulamaz_mi(self, x, y, a, w):
        """Kusursuz surucu: 0,3 sn sonra tam fren. Yine de degiyorsa durulamaz."""
        k = C.Arac(x, y, a)
        k.v, k.iv = self.v, float(np.clip(self.iv, -5, 1.35))
        k.d = math.atan(w * (C.DINGIL + 0.0075 * k.v ** 2) / k.v) if abs(k.v) > 0.5 else 0.0
        k.kuyruk = type(k.kuyruk)([(0.0, k.d, False)] * 2)
        L = [copy.deepcopy(q) for q in self.L]
        for i in range(120):
            k.adim(-math.copysign(5.0, k.v) if i >= 6 and abs(k.v) > 0.02 else 0.0, k.d)
            if abs(k.v) < 0.05:
                return 0
            g = Polygon(C.dik(k.x, k.y, k.a))
            for q in L:
                q.nazik = False
                q.ilerle()
                if g.intersects(q.sekil()):
                    return 1
        return 0

    def izle(self, x, y, a, t, dt):
        w = 0.0
        if self.onceki is not None:
            q = self.onceki
            v = ((x - q[0]) * math.cos(a) + (y - q[1]) * math.sin(a)) / dt
            self.iv, self.v, w = (v - self.v) / dt, v, math.remainder(a - q[2], 2 * math.pi) / dt
        self.onceki, self.poz, self.t = (x, y, a), (x, y, a), t
        if self.n_ % 4 == 0:
            c, s = math.cos(a), math.sin(a)
            T = [(x + p * c - q * s, y + p * s + q * c) for p in (0, C.DINGIL) for q in (C.IZ / 2, -C.IZ / 2)]
            self.disari = max(self.disari, float(shapely.distance(self.sn["yol_alani"], shapely.points(T)).max()))
        self.n_ += 1
        g = Polygon(C.dik(x, y, a))
        if self.basladi is None and self._tetik(x, y, a, dt):
            self.basladi, self.hiz_basta = t, self.v
            for q in self.L:
                q.sure = 0.0
        for q in self.L:
            q.ilerle(g, self.v)
        if self.basladi is not None and not self.denendi and any(q.basladi and self._gorunur(x, y, a, q) for q in self.L):
            self.denendi, self.durulamaz = True, self._durulamaz_mi(x, y, a, w)
        u = min((g.distance(q) for q in self.sekiller()), default=99.0)
        self.burun = min(self.burun, u)
        if abs(self.v) > 0.1 and u < self.en:
            self.en, self.en_t = u, t
        o = self.o
        if o["geri"]:
            if self.basladi is not None and t - self.basladi > 25:
                raise Bitti("insan geçti")
        elif (np.array([x, y]) - o["son"]) @ o["t"] - C.ARKA > 8 and abs((np.array([x, y]) - o["son"]) @ o["n"]) < 8:
            raise Bitti("geçti")

    def son_degme(self):
        """Cekirdek carpma dedi: bir adim ilerideki govde insana degiyor mu, neresiyle?"""
        x, y, a = self.poz
        for ek in (0.0, 1.0, 1.5, 2.0):
            x2, y2 = x + self.v * DT * ek * math.cos(a), y + self.v * DT * ek * math.sin(a)
            g = Polygon(C.dik(x2, y2, a))
            for s in self.sekiller():
                if g.distance(s) < 0.02:
                    q = np.array(g.intersection(s.buffer(0.03)).centroid.coords[0]) - (x2, y2)
                    b = q[0] * math.cos(a) + q[1] * math.sin(a)
                    return "ön" if b > C.ON - 0.6 else "arka" if b < -C.ARKA + 0.6 else "yan"
        return None
