"""Adim 2: Bugunku OSM ile deprem gunu (2023-02-05) OSM grafini ayni AOI icin karsilastirir.

Kullanim: LC_ALL=C python -m scripts.graf_karsilastir AOI17 [--veri data/emsr648] [--tarih 2023-02-05]
Cikti: ekrana tablo + outputs/graf_karsilastir_<AOI>.csv
"""
import argparse
import glob
import os

import geopandas as gpd

from dr.routing import load_graph, shortest_route

ap = argparse.ArgumentParser()
ap.add_argument("aoi", nargs="?", default="AOI17")
ap.add_argument("--veri", default="data/emsr648")
ap.add_argument("--tarih", default="2023-02-05T00:00:00Z")
a = ap.parse_args()

f = glob.glob("{}/*{}*/*areaOfInterestA*.shp".format(a.veri, a.aoi))[0]
W, S, E, N = gpd.read_file(f).to_crs("EPSG:4326").total_bounds
A = (S + 0.15 * (N - S), W + 0.15 * (E - W))
B = (N - 0.15 * (N - S), E - 0.15 * (E - W))


def ozet(G):
    p, L = shortest_route(G, A, B)
    km = sum(d["length"] for _, _, d in G.edges(data=True)) / 1000
    return len(G.nodes), len(G.edges), km, L


bugun = ozet(load_graph(W, S, E, N))
eski = ozet(load_graph(W, S, E, N, tarih=a.tarih))
satirlar = ["harita,dugum,kenar,toplam_yol_km,hasarsiz_rota_m"]
for ad, (n, m, km, L) in [("bugun", bugun), (a.tarih, eski)]:
    satirlar.append("{},{},{},{:.2f},{}".format(ad, n, m, km, "YOK" if L is None else round(L)))
satirlar.append("fark(bugun-eski),{},{},{:.2f},{}".format(
    bugun[0] - eski[0], bugun[1] - eski[1], bugun[2] - eski[2],
    "-" if None in (bugun[3], eski[3]) else round(bugun[3] - eski[3])))
os.makedirs("outputs", exist_ok=True)
open("outputs/graf_karsilastir_{}.csv".format(a.aoi), "w").write("\n".join(satirlar) + "\n")
print("\n".join(satirlar))
