"""Ek tehlike katmanlari: fay kirigi (Adim 4), sivilasma (Adim 5)."""
import geopandas as gpd
import numpy as np
import osmnx as ox
from shapely.geometry import box

from dr.routing import close_edges_near

FAY_DOSYASI = "data/fay/surface_rupture_lines_v1.1_202402.geojson"
SIVILASMA_DOSYASI = "data/sivilasma/zhu_2017_general_model.tif"


def _graf_kutusu(G, pay):
    n = ox.graph_to_gdfs(G, edges=False)
    x0, y0, x1, y1 = n.total_bounds
    return box(x0 - pay, y0 - pay, x1 + pay, y1 + pay)


def fay_cizgileri(G, dosya=FAY_DOSYASI, pay=1000.0):
    """Fay kirigi cizgilerini grafin CRS'ine (UTM, metre) cevirir; graf kutusu + pay disini atar."""
    f = gpd.read_file(dosya).to_crs(G.graph["crs"])
    f = f[f.intersects(_graf_kutusu(G, pay))]
    return [g for g in f.geometry if g is not None and not g.is_empty]


def fay_kapat(G, cizgiler, R=20.0):
    """Kirik cizgisine R metreden yakin her yol kenari kapanir ('fault'=True ile isaretlenir).

    close_edges_near ile ayni geometri kurali (mesafe <= R). Donus: yeni kapanan kenar sayisi.
    """
    once = {(u, v, k) for u, v, k, d in G.edges(keys=True, data=True) if d.get("closed", False)}
    close_edges_near(G, cizgiler, R=R)
    yeni = 0
    for u, v, k, d in G.edges(keys=True, data=True):
        if d.get("closed", False) and (u, v, k) not in once:
            d["fault"] = True
            yeni += 1
    return yeni


def fay_mesafesi(G, cizgiler):
    """Grafin en yakin kenarinin en yakin fay cizgisine uzakligi (m). Cizgi yoksa inf."""
    if not cizgiler:
        return float("inf")
    from shapely.ops import unary_union
    e = ox.graph_to_gdfs(G, nodes=False)
    return float(e.distance(unary_union(cizgiler)).min())


def sivilasma_degerleri(G, dosya=SIVILASMA_DOSYASI, adim=25.0):
    """Her kenar icin sivilasma degeri: kenar boyunca her 'adim' metrede rasterdan okunan en buyuk deger.

    Zhu 2017 (USGS Ground Failure): pikselde sivilasan alan orani (0-1). Raster EPSG:4326, ~460 m piksel.
    En buyuk deger kullanilir (ihtiyatli): kenarin herhangi bir parcasi riskli piksele giriyorsa kenar risklidir.
    Donus: {(u, v, k): deger}. Raster disi / NaN -> 0.
    """
    import rasterio
    from pyproj import Transformer
    tr = Transformer.from_crs(G.graph["crs"], "EPSG:4326", always_xy=True).transform
    anahtar, xs, ys = [], [], []
    for u, v, k, d in G.edges(keys=True, data=True):
        geom = d.get("geometry")
        if geom is None:
            from shapely.geometry import LineString
            geom = LineString([(G.nodes[u]["x"], G.nodes[u]["y"]), (G.nodes[v]["x"], G.nodes[v]["y"])])
        n = max(2, int(np.ceil(geom.length / adim)) + 1)
        for t in np.linspace(0, 1, n):
            p = geom.interpolate(t, normalized=True)
            anahtar.append((u, v, k))
            xs.append(p.x)
            ys.append(p.y)
    lon, lat = tr(np.array(xs), np.array(ys))
    with rasterio.open(dosya) as r:
        x = r.read(1)
        sat, sut = rasterio.transform.rowcol(r.transform, lon, lat)
        sat, sut = np.asarray(sat), np.asarray(sut)
        ic = (sat >= 0) & (sat < r.height) & (sut >= 0) & (sut < r.width)
        deg = np.zeros(len(xs))
        deg[ic] = x[sat[ic], sut[ic]]
    deg = np.nan_to_num(deg, nan=0.0)
    out = {}
    for a, dv in zip(anahtar, deg):
        if dv > out.get(a, -1.0):
            out[a] = float(dv)
    return out


def sivilasma_geciktir(G, degerler, esik=0.10, carpan=1.0):
    """Degeri esigi asan kenara 'carpan * uzunluk' metre esdeger gecikme ekler (kapatmaz).

    carpan=1.0: arac o kenarda yari hizla gider (gecis suresi 2 kat -> ek maliyet = uzunluk).
    Kenara 'liq' (deger) yazilir. Donus: etkilenen kenar sayisi.
    """
    n = 0
    for (u, v, k), p in degerler.items():
        d = G[u][v][k]
        d["liq"] = p
        if p > esik:
            d["delay"] = d.get("delay", 0.0) + carpan * d["length"]
            n += 1
    return n
