"""Kahramanmaras: uydu modelinin hasar isaretleri, S7 ile kapanan yollar ve varsayilan enkaz, serit haritasina yerlestirilir.

  ./py -m araclar.maras        -> sonuclar/maras_esleme.csv, videolar/maras_harita.png
Isaretler MODEL SONUCUDUR, kesin degildir. Enkaz yigini VARSAYIMDIR: yikik binadan her yone 9,4 m (S7 kuralindaki deger).
"""
import csv
import functools
import json
import math
import os
import subprocess
import sys
import numpy as np
from beyin.haritalar import KOK, yukle

VERI = os.path.join(KOK, "veri", "afet-rota")
CIKTI = os.path.join(KOK, "veri", "harita", "maras_yollar.json")
ENKAZ_M = 9.4

UYDU = r'''
import json, sys
sys.path.insert(0, ".")
from pyproj import Transformer
from dr.senaryo import senaryo_kur, kenar_sinifi, _kenar_xy
G, ozet = senaryo_kur("MARAS_MODEL", tarih="2023-02-05")
tr = Transformer.from_crs(G.graph["crs"], 4326, always_xy=True)
K, gor = [], set()
for u, v, d in G.edges(data=True):
    a = (min(u, v), max(u, v), round(d["length"], 1))
    if a in gor:
        continue
    gor.add(a)
    K.append({"xy": [tr.transform(x, y) for x, y in _kenar_xy(G, u, v, d)], "sinif": kenar_sinifi(d), "saha_disi": bool(d.get("saha_disi")),
              "gecikme": float(d.get("delay", 0) or 0), "uz": float(d["length"]), "neden": d.get("neden"), "tur": d.get("highway")})
json.dump({"ozet": ozet, "A": G.graph["varsayilan_A"], "B": G.graph["varsayilan_B"], "kenar": K}, open(sys.argv[1], "w"), default=str)
'''


def uydu_yollari():
    """Biten projenin (disaster-routing) kendi koduyla kapali / belirsiz yollar. Bir kez hesaplanir."""
    if not os.path.exists(CIKTI):
        subprocess.run([sys.executable, "-c", UYDU, CIKTI], cwd=VERI, check=True, timeout=300)
    return json.load(open(CIKTI))


@functools.lru_cache(maxsize=1)
def _cevir():
    from pyproj import Transformer
    return Transformer.from_crs(4326, yukle("maras").izdusum, always_xy=True)


def metre(lonlat):
    x, y = _cevir().transform(*np.asarray(lonlat, float).reshape(-1, 2).T)
    return np.c_[x, y]


@functools.lru_cache(maxsize=1)
def binalar():
    """[(poligon, seviye, olasilik)] harita ekseninde."""
    from shapely.geometry import Polygon, shape
    B = []
    for f in json.load(open(os.path.join(VERI, "data", "model_isaret", "maras.geojson")))["features"]:
        g = shape(f["geometry"])
        for p in getattr(g, "geoms", [g]):
            B.append((Polygon(metre(np.array(p.exterior.coords)[:, :2])), f["properties"]["seviye"], f["properties"]["olasilik"]))
    return B


@functools.lru_cache(maxsize=1)
def enkaz():
    """Yikik isaretli (seviye=kapat) binalardan yola tasan yiginlar: harita eksenli poligonlar. Kenari hafif girintili (9,4 m'yi asmaz)."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    h, E = yukle("maras"), []
    rng = np.random.default_rng(6)
    for p, sev, _ in binalar():
        if sev != "kapat":
            continue
        q = p.buffer(ENKAZ_M, quad_segs=3)
        c = np.array(q.exterior.coords)[:-1]
        en = np.array([p.exterior.distance(__import__("shapely").Point(z)) for z in c])
        ic = np.array([p.exterior.interpolate(p.exterior.project(__import__("shapely").Point(z))).coords[0] for z in c])
        c = ic + (c - ic) * rng.uniform(0.93, 1.0, len(c))[:, None]
        q = Polygon(c).buffer(0).union(p)
        E.append(q)
    U = unary_union(E)
    return [np.array(g.exterior.simplify(0.15).coords)[:-1] for g in getattr(U, "geoms", [U]) if h.disari(np.array(g.exterior.segmentize(1.0).coords)).min() < 0.5]


def esle(h, D, yari=6.0):
    """Serit noktalarini uydu graf kenarlarina geometriyle esler (en yakin, ayni dogrultuda). -> nokta basina kenar no (-1: yok)"""
    from shapely import LineString, STRtree, points
    L = [LineString(metre(k["xy"])) for k in D["kenar"]]
    T = STRtree(L)
    es = np.full(len(h.N), -1)
    ix, jx = T.query(points(h.N), predicate="dwithin", distance=yari)
    en = {}
    for i, j in zip(ix, jx):
        p = points(h.N[i])
        s = L[j].project(p)
        a, b = L[j].interpolate(max(0, s - 1)), L[j].interpolate(min(L[j].length, s + 1))
        ac = math.atan2(b.y - a.y, b.x - a.x)
        if abs(math.cos(ac - h.Naci[i])) < 0.85:
            continue
        d = L[j].distance(p)
        if d < en.get(i, (9e9,))[0]:
            en[i] = (d, j)
    for i, (_, j) in en.items():
        es[i] = j
    return es, L


@functools.lru_cache(maxsize=1)
def uydu_bilgisi():
    """-> kapali {parca: [sira]}, ceza {parca: carpan}, sinif (nokta basina), ozet"""
    h, D = yukle("maras"), uydu_yollari()
    es, L = esle(h, D)
    kapali, ceza = {}, {}
    sinif = np.array([None if j < 0 else D["kenar"][j]["sinif"] for j in es], dtype=object)
    kv = ~h.Nk
    for p in h.parcalar:
        m = (h.Np == p.no)
        e = es[m]
        if p.kavsak:
            continue
        k = [int(i) for i, j in enumerate(e) if j >= 0 and D["kenar"][j]["sinif"] in ("model", "kapali", "fay")]
        if k:
            kapali[p.no] = k
        g = sum(D["kenar"][j]["gecikme"] / max(D["kenar"][j]["uz"], 1.0) for j in e if j >= 0 and np.isfinite(D["kenar"][j]["gecikme"]))
        if g > 0 and p.no not in kapali:
            ceza[p.no] = 1.0 + g / len(e)
    # kapali kenarlarin ne kadari serit haritasinda karsilik buldu?
    from shapely.geometry import box
    kutu = box(*h.N.min(0), *h.N.max(0))
    kap = [j for j, k in enumerate(D["kenar"]) if k["sinif"] in ("model", "kapali", "fay") and kutu.contains(L[j])]
    bulunan = [j for j in kap if (es[kv] == j).any()]
    from beyin.haritalar import donusturucu
    ox = donusturucu()
    arac_yolu = [j for j in kap if set(np.atleast_1d(D["kenar"][j]["tur"]).tolist()) & set(ox.YOLLAR)]
    ozet = {"serit_noktasi": int(kv.sum()), "eslesen_nokta_orani": round(float((es[kv] >= 0).mean()), 3), "kutudaki_kapali_yol": len(kap),
            "bunlardan_arac_yolu (serit haritasina giren turler)": len(arac_yolu),
            "arac_yolundan_karsiligi_olan": len(set(arac_yolu) & set(bulunan)), "serit_haritasinda_karsiligi_olan": len(bulunan), "kapali_yol_m": round(sum(L[j].length for j in kap)),
            "karsiligi_olan_m": round(sum(L[j].length for j in bulunan)), "bina": len(binalar()), "kapat_bina": sum(b[1] == "kapat" for b in binalar()),
            "yola_tasan_enkaz": len(enkaz()), "uydu_ozeti": json.dumps(D["ozet"], ensure_ascii=False)}
    return kapali, ceza, sinif, ozet


def servis(bildirim_yolu=None, arac=None):
    """Uydunun bildigi kapali / belirsiz yollarla rota servisi."""
    from beyin.arac import AracOlcu
    from beyin.karar import donus_yasaklari
    from beyin.rota import RotaServisi
    h = yukle("maras")
    k, c, _, _ = uydu_bilgisi()
    s = RotaServisi(h, bildirim_yolu, donus_yasaklari(h, arac or AracOlcu()))
    s.kapali = {p: list(i) for p, i in k.items()}
    s.ceza = dict(c)
    return s


def ciz(yol, rota=None, engeller=(), genislik=1040, boy=(1400, 1400)):
    from PIL import Image, ImageDraw
    from araclar.ciz import Cizer, font
    h = yukle("maras")
    _, _, sinif, oz = uydu_bilgisi()
    c = Cizer(h, (h.N.min(0) + h.N.max(0)) / 2, genislik, boy)
    im = Image.fromarray(c.zemin.copy())
    d = ImageDraw.Draw(im)
    for e in enkaz():
        d.polygon(c.p(e), fill=(214, 186, 150))
    for p, sev, _ in binalar():
        d.polygon(c.p(np.array(p.exterior.coords)), fill=(190, 40, 40) if sev == "kapat" else (240, 170, 60))
    R = {"model": (200, 0, 0), "kapali": (200, 0, 0), "fay": (120, 0, 160), "belirsiz": (240, 150, 0)}
    for q, s in zip(h.N[~h.Nk], sinif[~h.Nk]):
        if s in R:
            x, y = c.p(q)[0]
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=R[s])
    if rota is not None:
        d.line(c.p(rota), fill=(20, 110, 220), width=4)
    for e in engeller:
        d.polygon(c.p(e), fill=(0, 0, 0))
    d.rectangle((0, 0, boy[0], 44), fill="white")
    d.text((10, 10), "Kahramanmaraş 1 km: kırmızı bina = model 'yıkık' dedi, bej = varsayılan enkaz, kırmızı yol = kapalı (S7), turuncu = belirsiz", fill=(0, 0, 0), font=font(18))
    im.save(yol)


if __name__ == "__main__":
    k, c, s, oz = uydu_bilgisi()
    with open(os.path.join(KOK, "sonuclar", "maras_esleme.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["olcu", "deger"])
        w.writerows(oz.items())
    for q in oz.items():
        print(*q)
    print("kapali parca", len(k), "cezali parca", len(c))
    ciz(os.path.join(KOK, "videolar", "maras_harita.png"))
