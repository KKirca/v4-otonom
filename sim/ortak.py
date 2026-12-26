"""Ortak düzen: iki bilgisayarda aynı olan koşullar (sim/PLAN_FARK.md) ve iki harita. Eski ayar (kosu.kos'un varsayılanları) değişmedi.

Koordinat: haritanın merkezi (0, 0), x doğu, y kuzey, metre. Türkoğlu: `+proj=tmerc` merkezde (PLAN_KUZEY.md'deki yerel izdüşüm)."""
from dataclasses import replace

import networkx as nx
import numpy as np
from shapely.geometry import LineString, box

from sim.arac import ORTAK as KAMYON
from sim.lidar import LIDAR

HIZ, YAVAS = 25 / 3.6, 10 / 3.6
LIDAR_ORTAK = replace(LIDAR, menzil=40.0, yatay=720, gurultu=0.03)
YOL_DISI = 0.5                 # m; ortak başarısızlık sınırı
SURE = 600.0
SURUCU = {"hiz": HIZ, "yavas_hiz": YAVAS}
TURKOGLU = (37.387, 36.848)    # enlem, boylam
TARIH = "2023-02-05"

# Elle yapılmış 4 × 4 ızgara: kavşak yerleri, yol genişliği 7 m, dört sokak hafif kıvrık. (sütun, satır) -> (x, y)
_X, _Y = (-123.0, -45.0, 40.0, 121.0), (-118.0, -38.0, 42.0, 120.0)
_KAYMA = {(0, 1): (3, 2), (1, 0): (-2, 4), (1, 2): (4, -3), (2, 1): (-3, 3), (2, 3): (5, -2), (3, 2): (2, 4)}
_KIVRIK = {((0, 0), (1, 0)): 5, ((1, 1), (1, 2)): -5, ((2, 2), (3, 2)): 6, ((2, 0), (2, 1)): -4}
GENISLIK = 7.0


def izgara():
    G = nx.MultiDiGraph()
    no = {(i, j): i * 4 + j for i in range(4) for j in range(4)}
    for (i, j), n in no.items():
        a, b = _KAYMA.get((i, j), (0, 0))
        G.add_node(n, x=_X[i] + a, y=_Y[j] + b)
    for (i, j), n in no.items():
        for k in ((i + 1, j), (i, j + 1)):
            if k in no:
                _kenar(G, n, no[k], _KIVRIK.get(((i, j), k), 0))
    return G


def _kenar(G, u, v, bel):
    a, b = (np.array([G.nodes[n]["x"], G.nodes[n]["y"]]) for n in (u, v))
    n = np.array([-(b - a)[1], (b - a)[0]]) / np.hypot(*(b - a))
    g = LineString([a + (b - a) * q + n * bel * np.sin(np.pi * q) for q in (np.linspace(0, 1, 9) if bel else (0, 1))])
    for p, q, c in ((u, v, g), (v, u, g.reverse())):
        G.add_edge(p, q, geometry=c, length=g.length, highway="residential", width=str(GENISLIK))


def yerel_crs(enlem, boylam):
    return "+proj=tmerc +lat_0={} +lon_0={} +k=1 +x_0=0 +y_0=0 +datum=WGS84 +units=m +no_defs".format(enlem, boylam)


def turkoglu(yari=350.0, pay=120.0):
    """OSM (deprem günü) yol ağı, 700 m kare. İlk seferde internetten iner, sonra cache/ içinden okunur."""
    import pyproj
    from shapely.ops import transform

    from dr.routing import load_graph
    m = yerel_crs(*TURKOGLU)
    k = pyproj.Transformer.from_crs(m, 4326, always_xy=True).transform_bounds(*[-yari - pay] * 2, *[yari + pay] * 2)
    G = load_graph(*k, tarih=TARIH)
    t = pyproj.Transformer.from_crs(G.graph["crs"], m, always_xy=True).transform
    for _, d in G.nodes(data=True):
        d["x"], d["y"] = t(d["x"], d["y"])
    for *_, d in G.edges(data=True):
        if "geometry" in d:
            d["geometry"] = transform(t, d["geometry"])
            d["length"] = d["geometry"].length
    kare = box(-yari, -yari, yari, yari)
    ic = [n for n, d in G.nodes(data=True) if kare.covers(box(d["x"], d["y"], d["x"], d["y"]))]
    G = G.subgraph(max(nx.strongly_connected_components(G.subgraph(ic)), key=len)).copy()
    for u, v, d in G.edges(data=True):
        d.setdefault("geometry", LineString([(G.nodes[u]["x"], G.nodes[u]["y"]), (G.nodes[v]["x"], G.nodes[v]["y"])]))
    G.graph["crs"] = m
    return G


HARITALAR = {"izgara": izgara, "turkoglu": turkoglu}
_hazir = {}


def harita(ad):
    """-> (yol ağı, yol alanı, Alan)"""
    if ad not in _hazir:
        from sim.referans import Alan
        from sim.sehir import yol_alani
        if ad not in HARITALAR:
            raise SystemExit("bilinmeyen harita: {} (basit ortamda: {})".format(ad, ", ".join(HARITALAR)))
        G = HARITALAR[ad]()
        a = yol_alani(G)
        _hazir[ad] = G, a, Alan(a)
    return _hazir[ad]


def enlem_boylam(crs):
    """-> (x, y) metre -> (enlem, boylam); hayalî haritada None."""
    if crs is None:
        return None
    import pyproj
    t = pyproj.Transformer.from_crs(crs, 4326, always_xy=True).transform
    return lambda x, y: t(x, y)[::-1]
