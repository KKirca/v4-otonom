"""K-18: hasar modelinin isaretledigi binalar (dosya) -> yol agi. Model kurulumu (PyTorch) GEREKMEZ.

Dosya data/model_isaret/<saha>.geojson'dir; scripts/model_isaret.py yazar. Her bina: poligon (EPSG:4326),
ortalama olasilik, seviye:
  "kapat"    olasilik >= T        -> R=25 m icindeki kenar kapanir (d["model"] = True, d["neden"] = "model")
  "belirsiz" 0,5 <= olasilik < T  -> kenar belirsiz + 50 m (kenar basina bir kez)
T yalniz Islahiye'de secilir (docs/model_esik.json). T yoksa hicbir bina "kapat" olmaz.
"""
import json
from pathlib import Path

KLASOR = "data/model_isaret"
ALT, R_M, GECIKME_M = 0.5, 25.0, 50.0
T_ADAYLARI = tuple(round(0.50 + 0.05 * i, 2) for i in range(10))  # 0,50 ... 0,95
EN_AZ_ORAN, EN_AZ_YIKIK = 0.80, 10


def seviye(p, T):
    """Bina ortalama olasiligi -> "kapat" / "belirsiz" / None. T None ise model yol kapatmaz."""
    if T is not None and p >= T:
        return "kapat"
    return "belirsiz" if p >= ALT else None


def esik_tablosu(p, sinif):
    """p: ortalama olasilik, sinif: BRIGHT (1 saglam, 3 yikik; digerleri sayilmaz). -> [(T, yikik, saglam, oran, uygun)]"""
    out = []
    for T in T_ADAYLARI:
        y = sum(1 for a, s in zip(p, sinif) if s == 3 and a >= T)
        g = sum(1 for a, s in zip(p, sinif) if s == 1 and a >= T)
        oran = y / (y + g) if y + g else 0.0
        # tam sayiyla karsilastir: 0,80 sinirinda kayan nokta hatasi olmasin
        out.append((T, y, g, oran, y >= EN_AZ_YIKIK and 100 * y >= round(100 * EN_AZ_ORAN) * (y + g)))
    return out


def esik_sec(tablo):
    """Kurala uyan EN DUSUK T; yoksa None."""
    return next((s[0] for s in tablo if s[4]), None)


def dosya(saha, klasor=KLASOR):
    return Path(klasor) / (saha + ".geojson")


def yaz(yol, poligonlar, olasilik, T, bilgi=None):
    """poligonlar: EPSG:4326 (boylam, enlem). Yalniz isaretli binalar (olasilik >= 0,5) yazilir. -> seviye sayilari"""
    from shapely.geometry import mapping
    ozellik, say = [], {"kapat": 0, "belirsiz": 0}
    for g, p in zip(poligonlar, olasilik):
        s = seviye(float(p), T)
        if s is None:
            continue
        say[s] += 1
        ozellik.append({"type": "Feature", "geometry": mapping(g),
                        "properties": {"olasilik": round(float(p), 4), "seviye": s}})
    yol = Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps({"type": "FeatureCollection", "bilgi": {**(bilgi or {}), "T": T}, "features": ozellik},
                              ensure_ascii=False), encoding="utf-8")
    return say


def oku(yol, crs):
    """-> {"kapat": [poligon], "belirsiz": [poligon]} (crs'te, metre)."""
    from pyproj import Transformer
    from shapely.geometry import shape
    from shapely.ops import transform
    f = Transformer.from_crs("EPSG:4326", crs, always_xy=True).transform
    out = {"kapat": [], "belirsiz": []}
    for o in json.loads(Path(yol).read_text(encoding="utf-8"))["features"]:
        out[o["properties"]["seviye"]].append(transform(f, shape(o["geometry"])))
    return out


def uygula(G, isaret, R=R_M, gecikme=GECIKME_M):
    """Isaretleri grafa uygular. Kapali, belirsizden once gelir: kapali kenara belirsiz/gecikme yazilmaz.

    EMSR ya da fay zaten kapattiysa neden degismez. Gecikme bir kenara en cok bir kez eklenir; kenarda EMSR'nin
    hasar gecikmesi varsa (d["delay"] > 0; sivilasma bundan SONRA uygulanmali) model gecikmesi eklenmez.
    -> (modelin kapattigi kenar, belirsiz yaptigi kenar)"""
    import osmnx as ox
    from shapely.ops import unary_union

    from dr.routing import close_edges_near
    once = {(u, v, k) for u, v, k, d in G.edges(keys=True, data=True) if d.get("closed", False)}
    close_edges_near(G, isaret["kapat"], R=R)
    kapanan = 0
    for u, v, k, d in G.edges(keys=True, data=True):
        if d.get("closed", False) and (u, v, k) not in once:
            d["model"], d["neden"] = True, "model"
            kapanan += 1
    belirsiz = 0
    if isaret["belirsiz"]:
        kenar = ox.graph_to_gdfs(G, nodes=False)
        alan = unary_union([p.buffer(R) for p in isaret["belirsiz"]])
        for u, v, k in kenar.index[kenar.intersects(alan)]:
            d = G[u][v][k]
            if d.get("closed", False):
                continue
            d["uncertain"] = d["model_belirsiz"] = True
            if not d.get("delay", 0.0) > 0:
                d["delay"] = gecikme
            belirsiz += 1
    return kapanan, belirsiz
