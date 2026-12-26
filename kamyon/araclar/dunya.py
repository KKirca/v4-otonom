"""Asama 12: olculmus yanilma oranlarina gore uretilen rastgele "gercek hasar" dunyalari. GERCEK HASAR HARITASI DEGILDIR.

Dunya = hangi binalar yikik + uydu hangi binalari isaretledi + hangi yollar gercekten kapali.
Kamyon yalniz isaretleri, bina izlerini ve oranlari bilir; yikik/kapali listesi yalniz hakeme ve "gercegi bilen" yonteme verilir.
"""
import functools
import json
import math
import os
from dataclasses import dataclass, field
import numpy as np
from beyin.haritalar import KOK, hazir_oku, yukle
from beyin.olasilik import Inanc, PI, Yer, YolInanci

BINA = "maras_bina_2023-04-01.json"                 # haritalar/ (gz) ya da veri/osm/; © OpenStreetMap katkicilari, ODbL
YIKIK_ORT = 60                                    # 1 km karede ortalama yikik bina (Islahiye merkezi: 60)
# isaretlerin yikik olan orani (kesinlik), yikiklarin bulunan orani (bulma)
ORAN = {"maras": (0.47, 0.65), "islahiye": (0.76, 0.46)}
KAPAT_TP, KAPAT_FP = 32 / 37, 8 / 12              # isaretlilerden olasiligi >= 0,60 olanlar (model_esik.md)
ALAN_ORAN = ((60, 7 / 669), (120, 11 / 659), (250, 26 / 1431), (1e9, 37 / 663))      # yikilma orani, bina alanina gore (islahiye_hata.md)
ENKAZ_M, GECIS_M, BELIRSIZ_M = 9.4, 3.5, 15.0     # S7


EK = []                                           # tur 4: OSM'de karsiligi olmayan gercek yikik / isaret parcalari (araclar/gercek_yaris.py); bos: eski davranis


def ek_koy(L):
    """Bina listesine kendi cizgisiyle parca ekler ve bagli hesaplari yeniler."""
    EK[:] = list(L)
    for f in (binalar, yerler, yol_no, _alan):
        f.cache_clear()


@functools.lru_cache(maxsize=1)
def binalar():
    """Bina izleri (harita ekseni). Kutu icinde, 30 m2'den buyuk."""
    from shapely.geometry import Polygon
    from araclar.maras import metre
    B = []
    y = os.path.join(KOK, "veri", "osm", BINA)
    for e in json.loads(open(y, encoding="utf-8").read() if os.path.exists(y) else hazir_oku(BINA))["elements"]:
        if e["type"] == "way" and len(e.get("geometry", [])) > 3:
            p = Polygon(metre([(g["lon"], g["lat"]) for g in e["geometry"]])).buffer(0)
            if p.geom_type == "Polygon" and p.area > 30 and abs(p.centroid.x) < 520 and abs(p.centroid.y) < 520:
                B.append(p)
    return B + list(EK)


@functools.lru_cache(maxsize=1)
def yerler():
    """Her bina icin S7'nin 'kapat' ya da 'belirsiz' diyecegi yol noktalari (bina yikik OLSAYDI). -> [Yer]"""
    from shapely import STRtree, points
    from beyin.rota import RotaServisi
    h, B = yukle("maras"), binalar()
    T, nk = STRtree(B), np.nonzero(~h.Nk)[0]
    ix, bx = T.query(points(h.N[nk]), predicate="dwithin", distance=BELIRSIZ_M + 1.7)
    d = np.array([B[b].distance(points(h.N[nk[i]])) for i, b in zip(ix, bx)])
    L = []
    for b in range(len(B)):
        m = np.nonzero(bx == b)[0]
        kalan = {}
        for k in m:                                              # parca basina en yakin nokta
            n = nk[ix[k]]
            p = int(h.Np[n])
            if p not in kalan or d[k] < kalan[p][0]:
                kalan[p] = (d[k], n)
        gor = set()
        for dk, n in sorted(kalan.values()):
            p, i = int(h.Np[n]), int(h.Ni[n])
            if p in gor:
                continue
            r = RotaServisi(h)
            r.noktayi_kapat(*h.N[n], h.Naci[n])                   # iki yon birlikte
            r.kapali.setdefault(p, [i])
            gor |= set(r.kapali)
            nok = [(q, s[len(s) // 2]) for q, s in r.kapali.items()]
            C = np.array([h.parcalar[q].xy[s] for q, s in nok])
            u = np.array([-math.sin(h.Naci[n]), math.cos(h.Naci[n])])
            e = (C - h.N[n]) @ u                                  # yolun iki kenari bu noktada
            gen = float(np.ptp(e)) + float(np.mean([h.parcalar[q].gen for q, _ in nok]))
            orta = float(B[b].distance(points(C.mean(0))))
            bos = max(0.0, orta - gen / 2)                        # bina cephesinden yol kenarina
            sinif = "kapat" if gen - max(0.0, ENKAZ_M - bos) < GECIS_M else "belirsiz" if orta <= BELIRSIZ_M else None
            if sinif:
                L.append(Yer(len(L), b, sinif, nok, *map(float, C.mean(0)), float(h.Naci[n])))
    return L


YOL_M = 100.0                                     # etiketlerdeki yol parcasinin en cok uzunlugu


@functools.lru_cache(maxsize=1)
def yol_no():
    """Her Yer'in yol numarasi: iki kavsak arasi, iki yon birlikte, en cok 100 m'lik esit parcalar (etiketlerle ayni olcu)."""
    h, Y = yukle("maras"), yerler()
    P = h.parcalar
    kok = list(range(len(P)))

    def bul(a):
        while kok[a] != a:
            kok[a] = kok[kok[a]]
            a = kok[a]
        return a
    duz = {y.no: [q for q, _ in y.nokta if not P[q].kavsak] or [y.nokta[0][0]] for y in Y}      # kavsak ici seritler ayri yollari birbirine baglamasin
    for y in Y:
        for q in duz[y.no][1:]:
            kok[bul(q)] = bul(duz[y.no][0])
    for p in P:                                                   # kavsaksiz ardisik parcalar ayni yoldur
        d = [q for q in p.sonra if not P[q].kavsak]
        if not p.kavsak and len(p.sonra) == 1 and d and len(P[d[0]].once) == 1:
            kok[bul(d[0])] = bul(p.no)
    grup = {}
    for y in Y:
        grup.setdefault(bul(duz[y.no][0]), []).append(y)
    no, n = np.zeros(len(Y), int), 0
    for r, L in grup.items():
        S = [p for p in P if not p.kavsak and bul(p.no) == r] or [P[r]]
        bas = max(S, key=lambda p: p.uz)
        zin, q = [bas.no], bas                                    # tek yondeki zincir
        while [z for z in q.once if bul(z) == r and z not in zin and not P[z].kavsak]:
            q = P[[z for z in q.once if bul(z) == r and z not in zin and not P[z].kavsak][0]]
            zin.insert(0, q.no)
        q = bas
        while [z for z in q.sonra if bul(z) == r and z not in zin and not P[z].kavsak]:
            q = P[[z for z in q.sonra if bul(z) == r and z not in zin and not P[z].kavsak][0]]
            zin.append(q.no)
        xy = np.vstack([P[z].xy for z in zin])
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
        k = max(1, int(math.ceil(s[-1] / YOL_M - 1e-6)))
        yer = [min(k - 1, int(s[np.hypot(*(xy - (y.x, y.y)).T).argmin()] / (s[-1] + 1e-9) * k)) for y in L]
        for a in sorted(set(yer)):
            for y, b in zip(L, yer):
                if b == a:
                    no[y.no] = n
            n += 1
    return no


def _kapat_yol(r, yikik, pi):
    """Yol basina tek zar. r: tohumlu uretec (zarlar pi'den bagimsiz: ayni tohumda pi buyudukce kapali yollar yalniz artar)."""
    Y, no = yerler(), yol_no()
    n = int(no.max()) + 1
    u, sec = r.random(n), r.random(n)
    var, sert = np.array([yikik[y.bina] for y in Y]), np.array([y.sinif == "kapat" for y in Y])
    kapali = np.zeros(len(Y), bool)
    for k in range(n):
        m = no == k
        for s, q in ((m & var & sert, pi), (m & var & ~sert, PI["belirsiz"])):
            i = np.nonzero(s)[0]
            if len(i):
                if u[k] < q:
                    kapali[i[int(sec[k] * len(i))]] = True
                break
    return kapali


@dataclass
class Dunya:
    tohum: int
    yikik: np.ndarray                 # bool, bina basina (GERCEK)
    isaret: np.ndarray                # 0 yok, 1 belirsiz, 2 kapat (UYDU)
    kapali: np.ndarray                # bool, yer basina (GERCEK)
    kesinlik: float
    bulma: float
    ek: dict = field(default_factory=dict)


@functools.lru_cache(maxsize=1)
def _alan():
    B = binalar()
    a = np.array([b.area for b in B])
    return np.array([(b.centroid.x, b.centroid.y) for b in B]), np.array([next(o for s, o in ALAN_ORAN if q < s) for q in a])


def uret(tohum, kesinlik, bulma, pi_gercek=None, yol_pi=None):
    """pi_gercek: yikik binanin 'kapat' sinifindaki yolu GERCEKTE kapatma orani (verilmezse kamyonun da bildigi 0,50).
    yol_pi: verilirse kapanma YOL basina tek zarla olur (tur 3); verilmezse ikinci turdaki gibi bina basina."""
    r = np.random.default_rng(tohum * 7919 + 13)
    C, w = _alan()
    M = r.uniform(-450, 450, (int(r.integers(3, 7)), 2))         # yikim kumeleri
    yog = 0.25 + sum(r.uniform(0.5, 1.5) * np.exp(-((C - m) ** 2).sum(1) / (2 * r.uniform(70, 150) ** 2)) for m in M)
    q = w * yog
    q = np.minimum(q * YIKIK_ORT / q.sum(), 0.8)
    yikik = r.random(len(C)) < q
    bulunan = yikik & (r.random(len(C)) < bulma)
    nfp = int(round(bulunan.sum() * (1 - kesinlik) / max(kesinlik, 1e-6))) if bulma > 0 else 0
    nfp = min(nfp, int((~yikik).sum()))
    s = np.where(yikik, 0.0, w * (0.5 * yog / yog.mean() + 0.5))  # yanlis isaret: yarisi yikimin yogun oldugu yerde
    yanlis = np.zeros(len(C), bool)
    if nfp:
        yanlis[r.choice(len(C), nfp, replace=False, p=s / s.sum())] = True
    isaret = np.zeros(len(C), int)
    isaret[bulunan] = np.where(r.random(bulunan.sum()) < KAPAT_TP, 2, 1)
    isaret[yanlis] = np.where(r.random(yanlis.sum()) < KAPAT_FP, 2, 1)
    if yol_pi is not None:
        return Dunya(tohum, yikik, isaret, _kapat_yol(np.random.default_rng(tohum * 104729 + 7), yikik, yol_pi), kesinlik, bulma)
    Y = yerler()
    u = r.random(len(Y))
    kapali = np.array([yikik[y.bina] and u[y.no] < (PI[y.sinif] if pi_gercek is None or y.sinif != "kapat" else pi_gercek) for y in Y])
    return Dunya(tohum, yikik, isaret, kapali, kesinlik, bulma)


def bina_olasiligi(isaret, kesinlik, bulma):
    """Kamyonun inanci: P(yikik | isaret), modelin olculmus oranlarindan. Isaretsiz binada kacirma orani, isaretlerin yogun oldugu yerde daha yuksek."""
    C, w = _alan()
    P = np.zeros(len(isaret))
    n1, k = (isaret > 0).sum(), kesinlik
    P[isaret == 2] = k * KAPAT_TP / max(1e-9, k * KAPAT_TP + (1 - k) * KAPAT_FP)
    P[isaret == 1] = k * (1 - KAPAT_TP) / max(1e-9, k * (1 - KAPAT_TP) + (1 - k) * (1 - KAPAT_FP))
    kacan = n1 * k * (1 - bulma) / max(bulma, 0.05) if n1 else YIKIK_ORT       # beklenen kacirilmis yikik sayisi
    z = isaret == 0
    s = 0.25 * np.ones(len(C))
    if n1:
        F = C[isaret > 0]
        s = s + sum(np.exp(-((C - f) ** 2).sum(1) / (2 * 110.0 ** 2)) for f in F) / n1 * 6
    s = s * w * z
    P[z] = np.minimum(s[z] / s.sum() * min(kacan, 2.0 * YIKIK_ORT), 0.5)
    return P


def inanc(dunya, kesinlik=None, bulma=None, yol_pi=None):
    """Kamyona verilecek inanc: yalniz isaretlerden ve (sanilan) oranlardan. yol_pi: kamyonun sandigi yol basina kapanma orani (tur 3)."""
    if yol_pi is not None:
        return YolInanci(yerler(), bina_olasiligi(dunya.isaret, dunya.kesinlik if kesinlik is None else kesinlik, dunya.bulma if bulma is None else bulma), yol_no(), yol_pi)
    return Inanc(yerler(), bina_olasiligi(dunya.isaret, dunya.kesinlik if kesinlik is None else kesinlik, dunya.bulma if bulma is None else bulma))
