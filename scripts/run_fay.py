"""Adim 4: Fay kirigi katmani. Kirik cizgisinin kestigi yollari kapatir, rota farkini raporlar.

Kullanim: LC_ALL=C python -m scripts.run_fay AOI17 [AOI16 ...] [--tarih 2023-02-05]
Cikti: ekrana tablo + outputs/fay_<AOI>.csv
"""
import argparse
import os

from dr.aoi import emsr_uygula, hasar_bloklari, kutu_ve_noktalar, rota_ozeti
from dr.katmanlar import fay_cizgileri, fay_kapat, fay_mesafesi
from dr.routing import load_graph

ap = argparse.ArgumentParser()
ap.add_argument("aoi", nargs="*", default=["AOI17"])
ap.add_argument("--tarih", default=None)
ap.add_argument("--veri", default="data/emsr648")
a = ap.parse_args()


def rota(G, A, B):
    d, L, _ = rota_ozeti(G, A, B)
    return d, L


for aoi in a.aoi:
    (W, S, E, N), A, B = kutu_ve_noktalar(aoi, a.veri)
    G0 = load_graph(W, S, E, N, tarih=a.tarih)
    cizgi = fay_cizgileri(G0)
    print("{} | dugum {} kenar {} | yakin fay cizgisi {} | en yakin kenar-fay mesafesi {:.0f} m".format(
        aoi, len(G0.nodes), len(G0.edges), len(cizgi), fay_mesafesi(G0, cizgi)))
    satir = ["senaryo,R_fay_m,fay_kapali_kenar,toplam_kapali,rota_durumu,rota_m"]
    d, L = rota(G0, A, B)
    satir.append("hasarsiz,-,0,0,{},{}".format(d, L))
    for R in (1, 20, 50):  # R=0 cizgide anlamsiz: LineString.buffer(0) bos geometri
        G = G0.copy()
        n = fay_kapat(G, cizgi, R=R)
        d, L = rota(G, A, B)
        satir.append("sadece_fay,{},{},{},{},{}".format(R, n, n, d, L))
    bloklar = hasar_bloklari(aoi, G0.graph["crs"], a.veri)
    G = emsr_uygula(G0.copy(), bloklar, R=25)
    k0 = sum(1 for *_, x in G.edges(data=True) if x.get("closed"))
    d, L = rota(G, A, B)
    satir.append("emsr_R25,-,0,{},{},{}".format(k0, d, L))
    n = fay_kapat(G, cizgi, R=20)
    k1 = sum(1 for *_, x in G.edges(data=True) if x.get("closed"))
    d, L = rota(G, A, B)
    satir.append("emsr_R25+fay,20,{},{},{},{}".format(n, k1, d, L))
    # Fayin iki yakasi senaryosu: AOI icindeki en uzun kirik cizgisinin ortasindan, cizgiye dik
    # yonde 400 m bir yana A', diger yana B' konur. Fayi gecmek zorunda kalan bir arac icin etki.
    # Sadece fay yol agina 50 m'den yakinsa anlamli.
    from shapely.geometry import box as _box
    from pyproj import Transformer
    xs = [d["x"] for _, d in G0.nodes(data=True)]
    ys = [d["y"] for _, d in G0.nodes(data=True)]
    kutu = _box(min(xs), min(ys), max(xs), max(ys))
    ic = sorted((c.intersection(kutu) for c in cizgi if c.intersects(kutu)), key=lambda g: -g.length)
    if ic and ic[0].length > 100 and fay_mesafesi(G0, cizgi) < 50:
        c = ic[0] if ic[0].geom_type == "LineString" else max(ic[0].geoms, key=lambda g: g.length)
        m = c.interpolate(0.5, normalized=True)
        p1, p2 = c.interpolate(max(0, c.project(m) - 20)), c.interpolate(min(c.length, c.project(m) + 20))
        dx, dy = p2.x - p1.x, p2.y - p1.y
        nrm = (dx * dx + dy * dy) ** 0.5
        nx_, ny_ = -dy / nrm * 400, dx / nrm * 400
        geri = Transformer.from_crs(G0.graph["crs"], "EPSG:4326", always_xy=True).transform
        lon1, lat1 = geri(m.x + nx_, m.y + ny_)
        lon2, lat2 = geri(m.x - nx_, m.y - ny_)
        A2, B2 = (lat1, lon1), (lat2, lon2)
        d0, L0 = rota(G0, A2, B2)
        satir.append("fay_iki_yaka_hasarsiz,-,0,0,{},{}".format(d0, L0))
        for R in (1, 20, 50):
            G = G0.copy()
            n = fay_kapat(G, cizgi, R=R)
            d, L = rota(G, A2, B2)
            satir.append("fay_iki_yaka,{},{},{},{},{}".format(R, n, n, d, L))
        print("  fayin iki yakasi: A'={} B'={}".format([round(x, 5) for x in A2], [round(x, 5) for x in B2]))
    os.makedirs("outputs", exist_ok=True)
    ek = "" if a.tarih is None else "_osm" + a.tarih[:10]
    open("outputs/fay_{}{}.csv".format(aoi, ek), "w").write("\n".join(satir) + "\n")
    print("\n".join(satir))
