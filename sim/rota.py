"""Kamyon rotasi: yol agi uzerinde, dr/routing.py'nin edge_cost'uyla (kapali yol yok, gecikme eklenir) ve donus kisitiyla A*.

dr'nin A*'i kavsak uzerinden arar; burada durum (gelinen kenar) oldugu icin kamyonun donemeyecegi keskin donus ve U donusu
elenebilir. dr'nin kodu degismez."""
import heapq

import numpy as np
from shapely.geometry import LineString

MAKS_DONUS = 118.0            # derece; daha keskin donus tek hamlede donulemez (sim/TASARIM.md)


def yol_genisligi(d):
    from dr.yol_kapatma import genislik
    return genislik(d)


def cizgi(G, u, v, d):
    """u'dan v'ye dogru cizgi."""
    g = d.get("geometry")
    if g is None:
        return LineString([(G.nodes[u]["x"], G.nodes[u]["y"]), (G.nodes[v]["x"], G.nodes[v]["y"])])
    b = g.coords[0]
    ters = np.hypot(b[0] - G.nodes[u]["x"], b[1] - G.nodes[u]["y"]) > np.hypot(b[0] - G.nodes[v]["x"], b[1] - G.nodes[v]["y"])
    return LineString(list(g.coords)[::-1]) if ters else g


def secilen(G, u, v):
    """Paralel kenarlardan acik ve en ucuz olan: (anahtar, ozellik) ya da None."""
    a = [(d["length"] + d.get("delay", 0.0), k) for k, d in G[u][v].items() if not d.get("closed", False)]
    if not a:
        return None
    k = min(a)[1]
    return k, G[u][v][k]


def uc_yonleri(c, m=6.0):
    """Cizginin ilk ve son `m` metredeki yonu (radyan)."""
    m = min(m, c.length)
    a, b, p, q = c.coords[0], c.interpolate(m).coords[0], c.interpolate(c.length - m).coords[0], c.coords[-1]
    return np.arctan2(b[1] - a[1], b[0] - a[0]), np.arctan2(q[1] - p[1], q[0] - p[0])


def kamyon_rotasi(G, bas, hedef, gelen=None, gelen_yon=None, maks_donus=MAKS_DONUS):
    """bas -> hedef kavsagi. gelen: bas'a hangi kavsaktan gelindi (U donusu yasak). -> (kavsak listesi, maliyet) ya da (None, None)"""
    from dr.routing import edge_cost
    if bas == hedef:
        return [bas], 0.0
    hx, hy = G.nodes[hedef]["x"], G.nodes[hedef]["y"]

    def h(n):
        return float(np.hypot(G.nodes[n]["x"] - hx, G.nodes[n]["y"] - hy))

    onbellek = G.graph.setdefault("_yonler", {})

    def yonler(u, v, k, d):
        if (u, v, k) not in onbellek:
            onbellek[(u, v, k)] = uc_yonleri(cizgi(G, u, v, d))
        return onbellek[(u, v, k)]

    bas_durum = (gelen, bas)
    if gelen is not None and gelen_yon is None and G.has_edge(gelen, bas):
        gelen_yon = yonler(gelen, bas, *min(G[gelen][bas].items()))[1]
    acik, g, ata, yon, bitti, sira = [(h(bas), 0, bas_durum)], {bas_durum: 0.0}, {}, {bas_durum: gelen_yon}, set(), 1
    while acik:
        _, _, q = heapq.heappop(acik)
        if q in bitti:
            continue
        bitti.add(q)
        o, n = q
        if n == hedef:
            yol = [n]
            while q in ata:
                q = ata[q]; yol.append(q[1])
            return yol[::-1], g[(o, n)]
        for v in G[n]:
            m = edge_cost(n, v, G[n][v])
            if m is None or v == o or v == n:
                continue
            k, d = secilen(G, n, v)
            giris, cikis = yonler(n, v, k, d)
            if yon[q] is not None and abs(np.degrees((giris - yon[q] + np.pi) % (2 * np.pi) - np.pi)) > maks_donus:
                continue
            r, yeni = (n, v), g[q] + m
            if yeni < g.get(r, np.inf):
                g[r], ata[r], yon[r] = yeni, q, cikis
                heapq.heappush(acik, (yeni + h(v), sira, r)); sira += 1
    return None, None


def rota_cizgisi(G, yol):
    """-> (nokta dizisi (N, 2), [(u, v, k, s_bas, s_son), ...])."""
    xy, kenar, s = [], [], 0.0
    for u, v in zip(yol[:-1], yol[1:]):
        k, d = secilen(G, u, v)
        c = cizgi(G, u, v, d)
        xy += list(c.coords)[1 if xy else 0:]
        kenar.append((u, v, k, s, s + c.length)); s += c.length
    return np.array(xy)[:, :2], kenar


def isaretleri_ac(G, gecikme=500.0):
    """Yalniz modelin kapattigi (sahada gorulmemis) yollari `gecikme` m cezayla acar; kamyonun ya da haritanin kapattiklarina dokunmaz. -> kenar sayisi"""
    n = 0
    for *_, d in G.edges(data=True):
        if d.get("closed") and d.get("neden") == "model":
            d["closed"], d["delay"], n = False, d.get("delay", 0.0) + gecikme, n + 1
    return n


def yolu_kapat(G, u, v, k, neden="kamyon", **bilgi):
    """Kamyonun bildirdigi yolu iki yonde kapatir (ayni yolun karsi kenari: uzunlugu esit olan). -> kapanan kenar sayisi"""
    L, n = G[u][v][k]["length"], 0
    for a, b in ((u, v), (v, u)):
        for d in (G[a][b].values() if G.has_edge(a, b) else ()):
            if abs(d["length"] - L) < 0.5 and not d.get("closed", False):
                d.update(closed=True, neden=neden, **bilgi); n += 1
    return n
