"""Adim 7: "Emin degilim" katmani, en kisa ve en guvenli rota karsilastirmasi.

Kullanim:
  LC_ALL=C python -m scripts.run_belirsiz AOI17                 # EMSR: "Possibly damaged" = belirsiz
  LC_ALL=C python -m scripts.run_belirsiz AOI17 --kalibrasyon   # + model olasilik kutulari (KATE-CD test)
Cikti: ekrana tablo + outputs/belirsiz_<AOI>.csv
"""
import argparse
import os

from dr.aoi import emsr_uygula, hasar_bloklari, kutu_ve_noktalar
from dr.belirsiz import belirsiz_isaretle, iki_rota
from dr.routing import load_graph

ap = argparse.ArgumentParser()
ap.add_argument("aoi", nargs="?", default="AOI17")
ap.add_argument("--R", type=float, default=25.0)
ap.add_argument("--veri", default="data/emsr648")
ap.add_argument("--tarih", default=None)
ap.add_argument("--kalibrasyon", action="store_true")
ap.add_argument("--ckpt", default="checkpoints/post_best.pth")
a = ap.parse_args()

(W, S, E, N), A, B = kutu_ve_noktalar(a.aoi, a.veri)
G = load_graph(W, S, E, N, tarih=a.tarih)
bloklar = hasar_bloklari(a.aoi, G.graph["crs"], a.veri)
emsr_uygula(G, bloklar, R=a.R)  # run_emsr ile ayni: Destroyed kapali, Damaged +100, Possibly +50
belirsiz = list(bloklar[bloklar["damage_gra"] == "Possibly damaged"].geometry)
n = belirsiz_isaretle(G, belirsiz, R=a.R)
print("{} | R={} | 'Possibly damaged' blok {} -> belirsiz kenar {} / {}".format(a.aoi, a.R, len(belirsiz), n, len(G.edges)))

satir = ["kappa,rota,uzunluk_m,belirsiz_kenar,belirsiz_m,gecikmeli_kenar,gecikmeli_m,kapali_kenar"]
for kappa in (1.0, 3.0, 10.0):
    r = iki_rota(G, A, B, kappa=kappa)
    for ad in ("en_kisa", "en_guvenli"):
        p, k = r[ad]
        if k is None:
            satir.append("{},{},YOK,,,,,".format(kappa, ad))
            continue
        satir.append("{},{},{:.0f},{},{:.0f},{},{:.0f},{}".format(
            kappa, ad, k["uzunluk_m"], k["belirsiz_kenar"], k["belirsiz_m"], k["gecikmeli_kenar"],
            k["gecikmeli_m"], k["kapali_kenar"]))
# 100 rastgele dugum cifti (tohum 0), kappa=3: tek A-B ciftine bagli kalmamak icin
import random
import networkx as nx
from dr.belirsiz import guvenli_graf, rota_riski
from dr.routing import edge_cost
rnd = random.Random(0)
dugum = sorted(G.nodes)
H = guvenli_graf(G, 3.0)
farkli, uz, bel0, bel1, ornek = 0, [], [], [], None
for _ in range(100):
    s_, t_ = rnd.sample(dugum, 2)
    r0 = rota_riski(G, nx.shortest_path(G, s_, t_, weight=edge_cost))
    r1 = rota_riski(G, nx.shortest_path(H, s_, t_, weight=edge_cost))
    uz.append(r1["uzunluk_m"] - r0["uzunluk_m"])
    bel0.append(r0["belirsiz_m"])
    bel1.append(r1["belirsiz_m"])
    if abs(uz[-1]) > 0.5 or r0["belirsiz_m"] != r1["belirsiz_m"]:
        farkli += 1
    kazanc = r0["belirsiz_m"] - r1["belirsiz_m"]
    if ornek is None or kazanc > ornek[0]:
        ornek = (kazanc, s_, t_, r0, r1)
satir.append("")
satir.append("rastgele_100_cift_kappa3,farkli_rota,ort_ek_uzunluk_m,ort_belirsiz_m_en_kisa,ort_belirsiz_m_en_guvenli,belirsizli_cift_en_kisa,belirsizli_cift_en_guvenli")
satir.append("rastgele_100_cift_kappa3,{},{:.1f},{:.1f},{:.1f},{},{}".format(
    farkli, sum(uz) / len(uz), sum(bel0) / len(bel0), sum(bel1) / len(bel1),
    sum(1 for x in bel0 if x > 0), sum(1 for x in bel1 if x > 0)))
k, s_, t_, r0, r1 = ornek
satir.append("ornek_cift(en_buyuk_kazanc),dugum {}->{},en_kisa {:.0f} m / belirsiz {:.0f} m,en_guvenli {:.0f} m / belirsiz {:.0f} m".format(
    s_, t_, r0["uzunluk_m"], r0["belirsiz_m"], r1["uzunluk_m"], r1["belirsiz_m"]))
os.makedirs("outputs", exist_ok=True)
ek = "" if a.tarih is None else "_osm" + a.tarih[:10]
open("outputs/belirsiz_{}{}.csv".format(a.aoi, ek), "w").write("\n".join(satir) + "\n")
print("\n".join(satir))

if a.kalibrasyon:
    import numpy as np
    from dr.belirsiz import kalibrasyon
    from dr.data import KATECDDataset
    from dr.infer import load_model, predict_prob
    model = load_model(a.ckpt, 3)
    ds = KATECDDataset("test", mode="post").dataset
    P = np.concatenate([predict_prob(model, np.array(s["post_image"])).ravel() for s in ds])
    Y = np.concatenate([(np.array(s["label"]) > 127).ravel() for s in ds])
    print("\nKalibrasyon ({}; KATE-CD test, {} piksel)".format(a.ckpt, len(P)))
    print("olasilik_kutusu,piksel,piksel_yuzde,gercek_hasar_orani")
    for lo, hi, m, r in kalibrasyon(P, Y):
        print("[{:.2f},{:.2f}),{},{:.2f},{:.3f}".format(lo, hi, m, 100 * m / len(P), r))
