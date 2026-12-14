"""Adim 5: Sivilasma katmani. Esik duyarliligi tablosu (0.05 / 0.10 / 0.20).

Kullanim: LC_ALL=C python -m scripts.run_sivilasma AOI17 [--carpan 1.0] [--tarih 2023-02-05]
Cikti: ekrana tablo + outputs/sivilasma_<AOI>.csv
"""
import argparse
import os

from dr.aoi import emsr_uygula, gercek_uzunluk, hasar_bloklari, kutu_ve_noktalar, rota_ozeti
from dr.katmanlar import sivilasma_degerleri, sivilasma_geciktir
from dr.routing import load_graph

ap = argparse.ArgumentParser()
ap.add_argument("aoi", nargs="*", default=["AOI17"])
ap.add_argument("--carpan", type=float, default=1.0)
ap.add_argument("--tarih", default=None)
ap.add_argument("--veri", default="data/emsr648")
a = ap.parse_args()


def riskli_km(G, path, esik):
    top = 0.0
    for u, v in zip(path[:-1], path[1:]):
        d = min(G[u][v].values(), key=lambda x: x["length"])
        if d.get("liq", 0) > esik:
            top += d["length"]
    return top / 1000


for aoi in a.aoi:
    (W, S, E, N), A, B = kutu_ve_noktalar(aoi, a.veri)
    G0 = load_graph(W, S, E, N, tarih=a.tarih)
    deg = sivilasma_degerleri(G0)
    toplam_km = sum(d["length"] for *_, d in G0.edges(data=True)) / 1000
    bloklar = hasar_bloklari(aoi, G0.graph["crs"], a.veri)
    print("{} | kenar {} | toplam {:.1f} km | carpan {}".format(aoi, len(G0.edges), toplam_km, a.carpan))
    satir = ["senaryo,esik,etkilenen_kenar,etkilenen_yuzde,etkilenen_km,durum,rota_m,rota_riskli_km_(esik_0.10)"]
    for ad, emsr in (("sivilasma", False), ("emsr_R25+sivilasma", True)):
        G = G0.copy()
        sivilasma_geciktir(G, deg, esik=1.1)  # sadece 'liq' yaz
        if emsr:
            emsr_uygula(G, bloklar, R=25)
        d, L, p = rota_ozeti(G, A, B)
        satir.append("{}_yok,-,0,0.0,0.0,{},{},{:.2f}".format(ad, d, L, riskli_km(G, p, 0.10)))
        for esik in (0.05, 0.10, 0.20):
            G = G0.copy()
            if emsr:
                emsr_uygula(G, bloklar, R=25)
            n = sivilasma_geciktir(G, deg, esik=esik, carpan=a.carpan)
            km = sum(x["length"] for *_, x in G.edges(data=True) if x.get("liq", 0) > esik) / 1000
            d, L, p = rota_ozeti(G, A, B)
            satir.append("{},{},{},{:.1f},{:.1f},{},{},{:.2f}".format(
                ad, esik, n, 100 * n / len(G.edges), km, d, L, riskli_km(G, p, 0.10)))
    # 100 rastgele dugum cifti (tohum 0): tek rotaya bagli kalmamak icin ortalama etki
    import random
    import networkx as nx
    from dr.routing import edge_cost
    rnd = random.Random(0)
    dugum = sorted(G0.nodes)
    ciftler = [tuple(rnd.sample(dugum, 2)) for _ in range(100)]

    def rota_listesi(G):
        out = []
        for s_, t_ in ciftler:
            p = nx.shortest_path(G, s_, t_, weight=edge_cost)
            out.append((gercek_uzunluk(G, p), riskli_km(G, p, 0.10)))
        return out
    G = G0.copy()
    sivilasma_geciktir(G, deg, esik=1.1)
    taban = rota_listesi(G)
    satir.append("")
    satir.append("rastgele_100_cift,esik,ort_uzama_yuzde,ort_riskli_km_once,ort_riskli_km_sonra,degisen_rota_sayisi")
    for esik in (0.05, 0.10, 0.20):
        G = G0.copy()
        sivilasma_geciktir(G, deg, esik=esik, carpan=a.carpan)
        yeni = rota_listesi(G)
        uz = sum(100 * (b[0] - t[0]) / t[0] for t, b in zip(taban, yeni)) / len(yeni)
        r0 = sum(t[1] for t in taban) / len(taban)
        r1 = sum(b[1] for b in yeni) / len(yeni)
        deg_n = sum(1 for t, b in zip(taban, yeni) if abs(b[0] - t[0]) > 0.5)
        satir.append("rastgele_100_cift,{},{:.2f},{:.3f},{:.3f},{}".format(esik, uz, r0, r1, deg_n))
    os.makedirs("outputs", exist_ok=True)
    ek = "" if a.tarih is None else "_osm" + a.tarih[:10]
    open("outputs/sivilasma_{}{}.csv".format(aoi, ek), "w").write("\n".join(satir) + "\n")
    print("\n".join(satir))
