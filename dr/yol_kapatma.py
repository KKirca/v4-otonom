"""Yol kapatma kurali secenekleri (docs/YOL_KAPATMA.md, S0-S7). VARSAYILAN KURAL DEGILDIR: rota programi K-18'i kullanir
(dr/model_isaret.py, R=25 m). S7 rota programinda ve web'de yalniz SECENEKTIR (K-19 taslagi); obur kurallar yalniz karsilastirma
betiklerinde calisir. dr/routing.py degismez.

Akis: bina-yol adaylari -> S2 (cephe) ve S4 (kose) suzgecleri -> mesafe (R) ya da genislik (S3) -> kapali araliklar.
Aralik: yolun basindan metre olarak (a, b). S5 disinda bir aralik butun yolu kapatir.
"""
from dataclasses import dataclass

import numpy as np

D_ENKAZ, GECIS_M, GECIKME_M, UC_PAY_M = 9.4, 3.5, 50.0, 1.0
_SERIT = {"motorway": 15.0, "trunk": 15.0, "primary": 15.0, "secondary": 7.5, "tertiary": 7.0,
          "motorway_link": 7.5, "trunk_link": 7.5, "primary_link": 7.5, "secondary_link": 7.5, "tertiary_link": 7.5}
ARA_SOKAK = 6.4


@dataclass(frozen=True)
class Kural:
    R: float = 25.0          # genislik=True ise kullanilmaz
    cephe: bool = False      # S2: gorulen en yakin TEK yol
    gorus: bool = False      # A1 icin: arada bina olmayan BUTUN yollar (yalniz arka sira ayiklanir)
    genislik: bool = False   # S3
    kose: bool = False       # S4
    parca: bool = False      # S5
    D: float = D_ENKAZ
    belirsiz_R: float = 0.0  # S7: kapanmayan yol, yikik bina bu kadar yakinsa belirsiz (+50 m)


SECENEKLER = {
    "S0": Kural(), "S1-5": Kural(R=5), "S1-10": Kural(R=10), "S1-15": Kural(R=15), "S2": Kural(cephe=True),
    "S3": Kural(genislik=True), "S4": Kural(kose=True), "S5": Kural(parca=True), "S6": Kural(), "S7": Kural(genislik=True, belirsiz_R=15),
    "B1": Kural(R=10, kose=True), "B2": Kural(cephe=True, kose=True), "B3": Kural(genislik=True, kose=True),
    "B4": Kural(cephe=True, genislik=True, kose=True), "B5": Kural(cephe=True, genislik=True, kose=True, parca=True)}
GENIS_AG = {"S6", "B5"}


def _sayi(x):
    """OSM metni -> sayi ("7", "7.5 m", ["2", "3"] -> en kucugu); okunamazsa None."""
    try:
        return min(float(str(s).lower().replace("m", "").replace(",", ".").strip()) for s in (x if isinstance(x, list) else [x]))
    except ValueError:
        return None


def genislik(d):
    """Yolun toplam genisligi (m): width; yoksa lanes x serit; yoksa highway turu. Birden cok turde en dar olan."""
    w = _sayi(d["width"]) if d.get("width") else None
    if w:
        return w
    h = d.get("highway")
    tur = min((_SERIT.get(x, ARA_SOKAK) for x in (h if isinstance(h, list) else [h])))
    n = _sayi(d["lanes"]) if d.get("lanes") else None
    return n * (3.2 if tur == ARA_SOKAK else 3.75 if tur != 7.0 else 3.5) if n else tur


def cizgi(G, u, v, d):
    from shapely.geometry import LineString
    return d.get("geometry") or LineString([(G.nodes[u]["x"], G.nodes[u]["y"]), (G.nodes[v]["x"], G.nodes[v]["y"])])


def yollar(G):
    """Tekil yollar (cift yonlu yol bir kez; K-15 anahtari). -> [{"cizgi", "kenarlar": [(u, v, k, ters_mi)], "d"}]"""
    out = {}
    for u, v, k, d in sorted(G.edges(keys=True, data=True), key=lambda e: e[:3]):
        o = d.get("osmid")
        a = (min(u, v), max(u, v), tuple(sorted(o)) if isinstance(o, list) else o, round(d["length"], 2))
        if a not in out:
            out[a] = {"cizgi": cizgi(G, u, v, d), "kenarlar": [(u, v, k, False)], "d": d}
        else:
            out[a]["kenarlar"].append((u, v, k, (u, v) != out[a]["kenarlar"][0][:2]))
    return list(out.values())


def kol_sayisi(G):
    """Kavsaga bagli tekil yol sayisi."""
    n = dict.fromkeys(G.nodes, 0)
    for y in yollar(G):
        u, v = y["kenarlar"][0][:2]
        n[u] += 1; n[v] += 1
    return n


def _kosede_mi(c, bina, uc_kol):
    """Binaya en yakin nokta yolun kavsak ucunda mi? uc_kol: (bas, son) kavsaklarinin kol sayisi."""
    from shapely.ops import nearest_points
    o = c.project(nearest_points(c, bina)[0])
    return (o <= UC_PAY_M and uc_kol[0] >= 3) or (o >= c.length - UC_PAY_M and uc_kol[1] >= 3)


def _araliklar(c, alan):
    """Cizginin `alan` icindeki kisimlari, (a, b) metre."""
    k = c.intersection(alan)
    out = []
    for g in getattr(k, "geoms", [k]):
        if g.is_empty:
            continue
        s = [c.project(p) for p in _noktalar(g)]
        out.append((min(s), max(s)))
    return birlestir(out)


def _noktalar(g):
    from shapely.geometry import Point
    return [Point(p) for p in g.coords]


def birlestir(araliklar, bosluk=0.5):
    out = []
    for a, b in sorted(araliklar):
        if out and a <= out[-1][1] + bosluk:
            out[-1] = (out[-1][0], max(b, out[-1][1]))
        else:
            out.append((a, b))
    return out


def kalan_genislik(c, w, binalar, D, adim=1.0):
    """Yol boyunca her `adim` metrede enkazdan sonra kalan genislik. Her yandan en cok tasan bina sayilir."""
    n = max(2, int(np.ceil(c.length / adim)) + 1)
    s = np.linspace(0, c.length, n)
    sol, sag = np.zeros(n), np.zeros(n)
    for i, o in enumerate(s):
        p, q0, q1 = c.interpolate(o), c.interpolate(max(o - 0.5, 0)), c.interpolate(min(o + 0.5, c.length))
        tx, ty = q1.x - q0.x, q1.y - q0.y
        for b in binalar:
            uz = b.distance(p)
            if uz >= D + w / 2:
                continue
            m = b.representative_point()
            gir = max(0.0, D - max(uz - w / 2, 0.0))  # cizgi binanin icindeyse harita hatasi: cephe yol kenarinda sayilir
            if tx * (m.y - p.y) - ty * (m.x - p.x) >= 0:
                sol[i] = max(sol[i], gir)
            else:
                sag[i] = max(sag[i], gir)
    return s, np.maximum(w - sol - sag, 0.0)


def _cephe_yollari(bina, adaylar, Y, engel, agac):
    """Aradaki dogruda baska bina olmayan yollarin numaralari, yakindan uzaga."""
    from shapely.geometry import LineString
    from shapely.ops import nearest_points
    out = []
    for i in sorted(adaylar, key=lambda i: Y[i]["cizgi"].distance(bina)):
        L = LineString([*nearest_points(bina, Y[i]["cizgi"])])
        kapatan = [] if L.length < 0.1 else [
            e for e in (engel[j] for j in agac.query(L, predicate="intersects"))
            if e.intersection(bina).area < 0.3 * min(e.area, bina.area) and L.intersection(e).length > 0.5]
        if not kapatan:
            out.append(i)
    return out


def uygula(G, yikik, kural, engel=()):
    """Kurali G'ye UYGULAMAZ; sonucu doner: [{"yol": ..., "kapali": [(a, b)], "gecikme": bool, "belirsiz": bool}] (yollar(G) sirasinda).
    yikik: yikik bina poligonlari; engel: butun binalar (yalniz S2 icin)."""
    from shapely.ops import unary_union
    from shapely.strtree import STRtree
    Y, kol = yollar(G), kol_sayisi(G)
    W = [genislik(y["d"]) for y in Y]
    menzil = [max(kural.D + w / 2 if kural.genislik else kural.R, kural.belirsiz_R) for w in W]
    aday = [[] for _ in Y]
    if len(yikik):
        agac_yol = STRtree([y["cizgi"] for y in Y])
        engel = list(engel)
        agac_bina = STRtree(engel) if kural.cephe or kural.gorus else None
        for b in yikik:
            yakin = [i for i in agac_yol.query(b.buffer(max(menzil)), predicate="intersects")
                     if Y[i]["cizgi"].distance(b) <= menzil[i]]
            if kural.cephe or kural.gorus:
                yakin = _cephe_yollari(b, yakin, Y, engel, agac_bina)[:1 if kural.cephe else None]
            for i in yakin:
                u, v = Y[i]["kenarlar"][0][:2]
                if not (kural.kose and _kosede_mi(Y[i]["cizgi"], b, (kol[u], kol[v]))):
                    aday[i].append(b)
    out = []
    for y, w, B in zip(Y, W, aday):
        c, kapali, gecikme, belirsiz = y["cizgi"], [], False, False
        if B and kural.genislik:
            s, kalan = kalan_genislik(c, w, B, kural.D)
            yarim = (s[1] - s[0]) / 2
            kapali = birlestir([(max(o - yarim, 0), min(o + yarim, c.length)) for o, k in zip(s, kalan) if k < GECIS_M])
            gecikme = not kapali and bool((kalan < w - 1e-9).any())
            if kural.belirsiz_R:  # S7: gecikme yalniz belirsiz yolda
                gecikme = belirsiz = not kapali and min(c.distance(b) for b in B) <= kural.belirsiz_R
        elif B:
            kapali = _araliklar(c, unary_union([b.buffer(kural.R) for b in B]))
        out.append({"yol": y, "kapali": kapali if kural.parca or not kapali else [(0.0, c.length)], "gecikme": gecikme, "belirsiz": belirsiz})
    return out


def grafa_yaz(G, sonuc):
    """Sonucu G'nin KOPYASINA yazar (closed / delay) ve kopyayi doner. Kismi kapali yol da kavsaktan kavsaga gecilmez."""
    H = G.copy()
    for r in sonuc:
        for u, v, k, _ in r["yol"]["kenarlar"]:
            if r["kapali"]:
                H[u][v][k]["closed"] = True
            elif r["gecikme"]:
                H[u][v][k]["delay"] = H[u][v][k].get("delay", 0.0) + GECIKME_M
    return H


def parca_kapali_mi(sonuc_yol, a, b):
    """Yolun (a, b) araligina degen kapali yer var mi?"""
    return any(x <= b and y >= a for x, y in sonuc_yol["kapali"])
