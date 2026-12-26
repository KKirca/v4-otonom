"""Deneme sehirleri ve enkaz senaryolari. Yol agi dr'nin graf bicimindedir (MultiDiGraph; x, y, length, geometry, highway, width)."""
import networkx as nx
import numpy as np
import shapely
from shapely.geometry import LineString, MultiPoint, Point, Polygon
from shapely.ops import unary_union

from sim.dunya import Dunya, Engel, Hareketli


def kenar_ekle(G, u, v, w=6.4, orta=None, tek_yon=False):
    a, b = (G.nodes[u]["x"], G.nodes[u]["y"]), (G.nodes[v]["x"], G.nodes[v]["y"])
    g = LineString([a, *(orta or []), b])
    ozellik = {"length": g.length, "highway": "residential", "width": str(w)}
    G.add_edge(u, v, geometry=g, **ozellik)
    if not tek_yon:
        G.add_edge(v, u, geometry=LineString(list(g.coords)[::-1]), **ozellik)


def izgara_sehir(rng, nx_=4, ny_=4, aralik=(60, 95), oynama=6.0, egri=0.35, eksik=0.08, genislik=(6.4, 7.0, 7.5)):
    """Bozuk izgara: kavsaklar kaydirilir, bazi sokaklar kivrilir, bir kismi yoktur."""
    G = nx.MultiDiGraph(crs="EPSG:32637")
    X, Y = np.r_[0, np.cumsum(rng.uniform(*aralik, nx_ - 1))], np.r_[0, np.cumsum(rng.uniform(*aralik, ny_ - 1))]
    for i in range(nx_):
        for j in range(ny_):
            G.add_node(i * ny_ + j, x=float(X[i] + rng.uniform(-oynama, oynama)), y=float(Y[j] + rng.uniform(-oynama, oynama)))
    aday = [(i * ny_ + j, (i + 1) * ny_ + j) for i in range(nx_ - 1) for j in range(ny_)] + [(i * ny_ + j, i * ny_ + j + 1) for i in range(nx_) for j in range(ny_ - 1)]
    for u, v in aday:
        a, b = np.array([G.nodes[u]["x"], G.nodes[u]["y"]]), np.array([G.nodes[v]["x"], G.nodes[v]["y"]])
        orta = None
        if rng.random() < egri:
            n = np.array([-(b - a)[1], (b - a)[0]]) / np.hypot(*(b - a))
            s = rng.uniform(-7, 7)
            orta = [tuple(a + (b - a) * q + n * s * np.sin(np.pi * q)) for q in (0.2, 0.35, 0.5, 0.65, 0.8)]
        kenar_ekle(G, u, v, float(rng.choice(genislik)), orta)
    for u, v in aday:                       # kopmayacak sekilde birkac sokagi cikar
        if rng.random() < eksik:
            H = G.copy(); H.remove_edges_from([(u, v), (v, u)])
            if nx.is_strongly_connected(H) and min(d for _, d in H.out_degree()) >= 2:
                G = H
    return G


def genislik(d):
    from sim.rota import yol_genisligi
    return yol_genisligi(d)


def yol_alani(G, kose_r=4.0):
    """Yollarin alani; ic koseler kaldirim yuvarlagi gibi `kose_r` ile yumusatilir."""
    p = [d["geometry"].buffer(genislik(d) / 2, cap_style="round", join_style="round") for *_, d in G.edges(data=True)]
    return unary_union(p).buffer(kose_r, 8).buffer(-kose_r, 8)


def binalar(rng, G, alan, geri=(1.0, 3.0), doluluk=0.85):
    """Yol boyunca bina sirasi; yol kenarindan 1-3 m geride."""
    out, agac = [], []
    for u, v, d in G.edges(data=True):
        if (v, u) in G.edges and u > v:
            continue
        c, w = d["geometry"], genislik(d)
        for yan in (-1, 1):
            s = 4.0
            while s < c.length - 14:
                en, der = rng.uniform(9, 18), rng.uniform(8, 13)
                if rng.random() < doluluk:
                    a, b = np.array(c.interpolate(s).coords[0]), np.array(c.interpolate(min(s + en, c.length)).coords[0])
                    t = (b - a) / np.hypot(*(b - a)); n = np.array([-t[1], t[0]]) * yan
                    g = w / 2 + rng.uniform(*geri)
                    out.append(Polygon([a + n * g, b + n * g, b + n * (g + der), a + n * (g + der)]))
                s += en + rng.uniform(1, 5)
    yasak = alan.buffer(0.8)
    out = [b for b in out if not b.intersects(yasak)]
    tut = []
    for b in out:
        if not any(b.intersects(k) for k in tut):
            tut.append(b)
    return [Engel(b, float(rng.uniform(6, 15)), "bina") for b in tut]


def moloz(rng, x, y, rx, ry, yon=0.0, n=9, tepe=1.8):
    """Dagilmis enkaz: merkezde yuksek, kenarda alcak bloklar. (rx, ry) yaricapinin DISINA tasmaz."""
    out = []
    R = np.array([[np.cos(yon), np.sin(yon)], [-np.sin(yon), np.cos(yon)]])
    for _ in range(n):
        q = np.sqrt(rng.random()) * 0.8; f = rng.uniform(0, 2 * np.pi)
        m = np.array([q * np.cos(f), q * np.sin(f)])
        b = rng.uniform(0.15, 0.45)
        k = m + b * rng.uniform(0.5, 1.0, (7, 1)) * np.column_stack([np.cos(a := np.sort(rng.uniform(0, 2 * np.pi, 7))), np.sin(a)])
        r = np.hypot(*k.T); k *= np.minimum(1.0, 0.98 / np.maximum(r, 1e-9))[:, None]
        p = MultiPoint(k * [rx, ry] @ R + [x, y]).convex_hull
        if p.geom_type == "Polygon" and p.area > 0.02:
            out.append(Engel(p, float(max(0.35, tepe * (1 - 0.6 * q) * rng.uniform(0.6, 1.1)))))
    return out


def yandan_enkaz(rng, c, s, w, bosluk, yan, boy=6.0):
    """Yolun `yan` tarafindan (+1 sol, -1 sag) tasan enkaz; karsi yanda tam `bosluk` metre kalir.

    c: yol ortasi cizgisi, s: yeri, w: yol genisligi. Enkaz ucunun yerini bir blok kesin belirler."""
    x, y = c.interpolate(s).coords[0]
    a, b = c.interpolate(max(s - 1, 0)).coords[0], c.interpolate(min(s + 1, c.length)).coords[0]
    yon = np.arctan2(b[1] - a[1], b[0] - a[0])
    t, n = np.array([np.cos(yon), np.sin(yon)]), np.array([-np.sin(yon), np.cos(yon)]) * yan
    uc = -w / 2 + bosluk                    # yanal eksen: +yan yonunde; uc: enkazin karsiya en cok uzandigi yer
    dis = w / 2 + 1.0
    m = (uc + dis) / 2
    e = moloz(rng, *(np.array([x, y]) + n * m), boy / 2, (dis - uc) / 2, yon, n=12)
    kose_ = [np.array([x, y]) + t * p + n * q for p, q in ((-0.5, uc + 0.8), (0.0, uc), (0.6, uc + 0.9), (0.2, uc + 1.6))]
    return e + [Engel(MultiPoint(kose_).convex_hull, float(rng.uniform(0.5, 1.2)))]


def tam_kapat(rng, c, s, w, boy=7.0, delik=None):
    """Yolu enine kapatan enkaz. delik: (yanal yer, genislik) verilirse o kadar acik kalir (kamyona dar)."""
    x, y = c.interpolate(s).coords[0]
    a, b = c.interpolate(max(s - 1, 0)).coords[0], c.interpolate(min(s + 1, c.length)).coords[0]
    yon = np.arctan2(b[1] - a[1], b[0] - a[0])
    n = np.array([-np.sin(yon), np.cos(yon)])
    kenar = w / 2 + 1.2
    dilim = [(-kenar, kenar)] if delik is None else [(-kenar, delik[0] - delik[1] / 2), (delik[0] + delik[1] / 2, kenar)]
    out = []
    for p, q in dilim:
        if q - p < 0.3:
            continue
        for u in np.arange(p, q, 0.9):      # sik bloklar: arada kamyona yer kalmaz
            g = min(0.9, q - u) / 2
            r = np.array([x, y]) + n * (u + g) + np.array([np.cos(yon), np.sin(yon)]) * rng.uniform(-boy / 4, boy / 4)
            k = [r + n * i + np.array([np.cos(yon), np.sin(yon)]) * j for i, j in ((-g, -0.8), (g, -0.8), (g, 0.8), (-g, 0.8))]
            out.append(Engel(Polygon(k), float(rng.uniform(0.6, 2.2))))
        out += moloz(rng, *(np.array([x, y]) + n * (p + q) / 2), boy / 2, (q - p) / 2, yon, n=8)
    return out


def park_araci(c, s, w, yan, tasma=1.9):
    """Yol kenarina park etmis araba: 4,3 x 1,8 m; yola `tasma` kadar girer."""
    x, y = c.interpolate(s).coords[0]
    a, b = c.interpolate(max(s - 1, 0)).coords[0], c.interpolate(min(s + 1, c.length)).coords[0]
    yon = np.arctan2(b[1] - a[1], b[0] - a[0])
    t, n = np.array([np.cos(yon), np.sin(yon)]), np.array([-np.sin(yon), np.cos(yon)]) * yan
    m = np.array([x, y]) + n * (w / 2 - tasma + 0.9)
    return Engel(Polygon([m + t * i + n * j for i, j in ((-2.15, -0.9), (2.15, -0.9), (2.15, 0.9), (-2.15, 0.9))]), 1.5, "arac")
