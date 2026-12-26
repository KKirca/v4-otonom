"""Ortak sinavin tarafsiz cekirdegi: ayni kamyon, ayni algilayici, ayni hakem. Iki beyin de buradan kosulur (OLCUTLER3.md, B).

Yalniz numpy + shapely kullanir; iki sanal ortamda da calisir. Lidar benzetimi ve hareketli nesneler Kuzey'in sim/lidar.py ve sim/dunya.py dosyalarindan (veri/kuzey, degistirilmeden).
Hakem gercek konumu ve gercek engelleri bilir; beyinler yalniz algilayici degerlerini alir.
"""
import gzip
import json
import math
import os
import sys
from collections import deque
import numpy as np
import shapely
from shapely import wkt
from shapely.geometry import Polygon

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Kuzey'in kodu (041598a): KUZEY_YOLU, yoksa veri/kuzey, o da yoksa bu klasorun icinde durdugu depo (sim/ ve dr/ orada)
KUZEY = next((p for p in (os.environ.get("KUZEY_YOLU", ""), os.path.join(KOK, "veri", "kuzey"), os.path.dirname(KOK)) if p and os.path.isdir(os.path.join(p, "sim"))), "")
if KUZEY not in sys.path:
    sys.path.append(KUZEY)
DT = 0.05
BOY, EN, DINGIL, ARKA, IZ, DIREKSIYON = 8.0, 2.5, 4.5, 2.1, 2.1, math.radians(40)
ON = BOY - ARKA
SURE, VARIS, KAPALI_YARI = 900.0, 6.0, 15.0
ALCAK = 0.2                                      # bundan alcak molozun ustunden gecilir


def engebe(genlik, k, p, boy=75.0):
    """Dalgali arazi: z = genlik * (sin(2pi x/boy) + sin(2pi y/boy)) / 2. Kamyon bulundugu yerin egimine yatar; noktalarin yuksekligi ona gore degisir. genlik 1,4 m: en cok ~%6 yokus."""
    w = 2 * math.pi / boy
    c, s = math.cos(k.a), math.sin(k.a)
    dx, dy = p[:, 0] * c - p[:, 1] * s, p[:, 0] * s + p[:, 1] * c
    f = lambda x, y: genlik / 2 * (np.sin(w * x) + np.sin(w * y))
    return f(k.x + dx, k.y + dy) - f(k.x, k.y) - genlik / 2 * w * (math.cos(w * k.x) * dx + math.cos(w * k.y) * dy)


def dik(x, y, a, on=ON, arka=ARKA, w=EN / 2):
    c, s = math.cos(a), math.sin(a)
    k = np.array([(on, w), (-arka, w), (-arka, -w), (on, -w)])
    return np.array([x, y]) + k @ np.array([[c, s], [-s, c]])


class Arac:
    """Iki projenin hareket modelinin tam ortasi: bizimki 0,2 sn olu sure + 40 der/sn; Kuzey'inki 0,25 sn birinci derece gecikme + 30 der/sn + hizla acilma."""

    def __init__(self, x, y, a):
        self.x, self.y, self.a, self.v, self.d, self.iv, self.w = x, y, a, 0.0, 0.0, 0.0, 0.0
        self.kuyruk = deque([(0.0, 0.0, False)] * 2)

    def adim(self, ivme, direksiyon):
        # komut verildigi anda hiza ters yondeyse FRENDIR: gecikmeyle uygulansa da kamyonu ters yone itmez
        self.kuyruk.append((float(ivme), float(np.clip(direksiyon, -DIREKSIYON, DIREKSIYON)), self.v * ivme < 0))
        ivme, istek, fren = self.kuyruk.popleft()
        s = math.radians(35) * DT
        self.d += float(np.clip((istek - self.d) * (1 - math.exp(-DT / 0.125)), -s, s))
        if fren:
            ivme = -math.copysign(abs(ivme), self.v) if self.v else 0.0
        m = 5.0 if fren else 1.35
        self.iv += (float(np.clip(ivme, -m, m)) - self.iv) * (1 - math.exp(-DT / 0.175))
        v0, self.v = self.v, self.v + self.iv * DT
        if v0 * self.v < 0 or (ivme == 0 and abs(self.v) < 0.03):
            self.v = self.iv = 0.0
        v = (v0 + self.v) / 2
        self.w = v * math.tan(self.d) / (DINGIL + 0.0075 * v * v)
        o = self.a + self.w * DT / 2
        self.x += v * math.cos(o) * DT
        self.y += v * math.sin(o) * DT
        self.a = math.remainder(self.a + self.w * DT, 2 * math.pi)


class KonumHatasi:
    """beyaz: her olcumde 0,3 m; gezen: eksen basina 0,6 m, 30 sn hafizali; yok: denetim kosusu."""

    def __init__(self, tur, tohum):
        self.tur, self.r = tur, np.random.default_rng(tohum + 99)
        self.d = self.r.normal(0, 0.6, 2) if tur == "gezen" else np.zeros(2)
        self.aci = 0.0 if tur == "yok" else math.radians(0.5) * self.r.choice([-1, 1])
        self.dkay = 0.0 if tur == "yok" else self.r.normal(0, math.radians(0.05))

    def oku(self):
        if self.tur == "gezen":
            k = math.exp(-0.1 / 30.0)
            self.d = k * self.d + math.sqrt(1 - k * k) * self.r.normal(0, 0.6, 2)
            return self.d
        return self.r.normal(0, 0.3, 2) if self.tur == "beyaz" else np.zeros(2)


def kapali_siralar(K, ara=6.0):
    """Yolu kapatan engel parcalarini siralara ayirir; -> her siranin dis zarfi. Kamyonun arka dingili zarfa girerse o siranin icinden gecmis demektir (tur 4: dar gecide girme)."""
    G = []
    for p in K:
        yak = [g for g in G if any(p.distance(q) < ara for q in g)]
        G = [g for g in G if g not in yak] + [[p] + [q for g in yak for q in g]]
    return [shapely.union_all(g).convex_hull for g in G]


def yukle(yol, engelsiz=False):
    d = json.load(gzip.open(yol, "rt", encoding="utf-8") if yol.endswith(".gz") else open(yol, encoding="utf-8"))
    if d["yol_wkt"].startswith("@"):             # paketlenmis senaryo: ortak yol yuzeyi ayri dosyada (ortak/paket.py)
        d["yol_wkt"] = gzip.open(os.path.join(os.path.dirname(os.path.abspath(yol)), "..", d["yol_wkt"][1:]), "rt", encoding="utf-8").read()
    d["yol_alani"] = wkt.loads(d["yol_wkt"])
    d["E"] = [] if engelsiz else [(wkt.loads(w), h, t) for w, h, t in d["engeller"]]
    if engelsiz:                                 # binalar kalir: onlar haritanin parcasi
        d["E"] = [(wkt.loads(w), h, t) for w, h, t in d["engeller"] if t == "bina"]
        d["hareketli"] = []
    return d


def kos(sn, beyin_yap, hata="yok", tohum=0, kayit=None, sure=SURE):
    """beyin_yap(sn, poz0) -> nesne: adim(t, dt, gnss, hiz, donme, yon, lidar) -> (ivme, direksiyon); .durum: None / 'VARDI' / 'YOL_YOK' / 'DURDU'; .bildirim: [(x, y)]"""
    from sim.dunya import Dunya, Engel, Hareketli
    from sim.lidar import Lidar
    D = Dunya(sn["yol_alani"], [Engel(p, h, t) for p, h, t in sn["E"]], [Hareketli([tuple(q) for q in m["izler"]], m["r"], m["yukseklik"], m["tur"], m["tetik"]) for m in sn["hareketli"]])
    L, rng, H = Lidar(tohum=tohum), np.random.default_rng(tohum + 77), KonumHatasi(hata, tohum)
    x, y, a = sn["A"]
    k = Arac(x, y, a)
    bas = np.mean([H.oku() for _ in range(10)], 0)         # yola cikmadan 1 sn dururken okunan konum
    b = beyin_yap(sn, (x + float(bas[0]), y + float(bas[1]), a + H.aci))
    P = [(p, h) for p, h, _ in sn["E"] if h >= ALCAK]
    agac = shapely.STRtree([p for p, _ in P])
    alan = sn["yol_alani"]
    shapely.prepare(alan)
    r = {"carpti": 0, "teker_disi": 0.0, "govde_disi": 0.0, "en_yakin": 9.0, "yol_m": 0.0}
    t, n, durdu, neden, gn = 0.0, 0, 0, "", None
    kapatan = shapely.union_all([wkt.loads(w) for w in sn["kapatan"]]) if sn["kapatan"] else None
    sira, dar = kapali_siralar([wkt.loads(w) for w in sn["kapatan"]]), 0
    while True:
        for h in D.hareketli:
            h.izle(k.x, k.y, k.a, t, DT)
        if n % 2 == 0:
            q = H.oku()
            gn, nokta = (k.x + float(q[0]), k.y + float(q[1])), L.tara(D, k.x, k.y, k.a, t)
            if sn.get("yokus"):
                nokta = nokta.copy()
                nokta[:, 2] += engebe(sn["yokus"], k, nokta)
        dur = abs(k.v) < 1e-3
        ol = hata != "yok"
        b.gercek = (k.x, k.y, k.a)                         # yalniz kaldirim algilayicisinin benzetimi icin; beyne verilmez
        iv, di = b.adim(t, DT, gn if n % 2 == 0 else None, 0.0 if dur else k.v * (1 + ol * rng.normal(0, 0.01)), 0.0 if dur else k.w + H.dkay + ol * rng.normal(0, math.radians(0.15)), k.a + H.aci, nokta if n % 2 == 0 else None)
        if kayit is not None and n % 4 == 0:
            kayit.append((round(t, 2), k.x, k.y, k.a, k.v, k.d, b.ozet()))
        k.adim(iv, di)
        t += DT
        n += 1
        r["yol_m"] += abs(k.v) * DT
        if n % 2 == 0:
            g = Polygon(dik(k.x, k.y, k.a))
            if len(P):
                i = agac.query(g.buffer(3.0))
                if len(i):
                    r["en_yakin"] = min(r["en_yakin"], min(P[j][0].distance(g) for j in i))
            if r["en_yakin"] <= 0 or any(g.intersects(h.sekil(t)) for h in D.hareketli):
                r["carpti"], neden = 1, "carpma"
                break
        if n % 4 == 0:
            c, s = math.cos(k.a), math.sin(k.a)
            T = np.array([(0, IZ / 2), (0, -IZ / 2), (DINGIL, IZ / 2), (DINGIL, -IZ / 2)]) @ np.array([[c, s], [-s, c]]) + [k.x, k.y]
            r["teker_disi"] = max(r["teker_disi"], float(shapely.distance(alan, shapely.points(T)).max()))
            dar |= int(any(z.contains(shapely.Point(k.x, k.y)) for z in sira))
            r["govde_disi"] = max(r["govde_disi"], float(shapely.distance(alan, shapely.points(dik(k.x, k.y, k.a))).max()))
        if b.durum and abs(k.v) < 0.03:
            durdu += 1
            if durdu > 10:
                neden = b.durum
                break
        else:
            durdu = 0
        if t > sure:
            neden = "sure doldu"
            break
    uz = min(math.hypot(k.x - q[0], k.y - q[1]) for q in sn["B"])
    yanlis = sum(kapatan is None or kapatan.distance(shapely.Point(q)) > KAPALI_YARI for q in b.bildirim)
    vardi = (neden == "YOL_YOK") if sn["cikmaz"] else (neden == "VARDI" and uz <= VARIS)
    return {**{q: round(v, 3) for q, v in r.items()}, "vardi": int(vardi), "sure_sn": round(t, 1), "hedefe_m": round(uz, 2), "bildirim": len(b.bildirim), "yanlis_kapali": yanlis, "dar_girdi": dar,
            "neden": neden, "manevra": getattr(b, "manevra", 0), "olay": b.olay_metni()}
