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
