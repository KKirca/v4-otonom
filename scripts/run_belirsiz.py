"""Adim 7: "Emin degilim" katmani, en kisa ve en guvenli rota karsilastirmasi.

Kullanim:
  LC_ALL=C python -m scripts.run_belirsiz AOI17                 # EMSR: "Possibly damaged" = belirsiz
  LC_ALL=C python -m scripts.run_belirsiz AOI17 --kalibrasyon   # + model olasilik kutulari (KATE-CD test)
Cikti: ekrana tablo + outputs/belirsiz_<AOI>.csv
"""
import argparse
import os

from dr.aoi import emsr_uygula, hasar_bloklari, kutu_ve_noktalar
from dr.belirsiz import belirsiz_isaretle, iki_rota, rastgele_ciftler, rota_farki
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

satir = ["kappa,rota,uzunluk_m,belirsiz_kenar,belirsiz_m,gecikmeli_kenar,gecikmeli_m,kapali_kenar_ya_da_aciklama"]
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
    f = rota_farki(r["en_kisa"][1], r["en_guvenli"][1])
    satir.append("{},fark,{}".format(kappa, "-,,,,,,A-B icin acik rota yok" if f is None else "{},,{},,,,{}".format(
        f["uzunluk_m"], f["belirsiz_m"], f["metin"].replace(",", ";"))))
# 100 rastgele dugum cifti (tohum 0), kappa=3: tek A-B ciftine bagli kalmamak icin. Acik rotasi olmayan cift atlanir.
ciftler, yok = rastgele_ciftler(G, kappa=3.0)
satir.append("")
satir.append("rastgele_100_cift_kappa3,farkli_rota,ort_ek_uzunluk_m,ort_belirsiz_m_en_kisa,ort_belirsiz_m_en_guvenli,belirsizli_cift_en_kisa,belirsizli_cift_en_guvenli,acik_rotasi_olmayan_cift")
if ciftler:
    uz = [r1["uzunluk_m"] - r0["uzunluk_m"] for *_, r0, r1 in ciftler]
    bel0, bel1 = [c[2]["belirsiz_m"] for c in ciftler], [c[3]["belirsiz_m"] for c in ciftler]
    farkli = sum(1 for u, b0, b1 in zip(uz, bel0, bel1) if abs(u) > 0.5 or b0 != b1)
    satir.append("rastgele_100_cift_kappa3,{},{:.1f},{:.1f},{:.1f},{},{},{}".format(
        farkli, sum(uz) / len(uz), sum(bel0) / len(bel0), sum(bel1) / len(bel1),
        sum(1 for x in bel0 if x > 0), sum(1 for x in bel1 if x > 0), yok))
    s_, t_, r0, r1 = max(ciftler, key=lambda c: c[2]["belirsiz_m"] - c[3]["belirsiz_m"])
    satir.append("ornek_cift(en_buyuk_kazanc),dugum {}->{},en_kisa {:.0f} m / belirsiz {:.0f} m,en_guvenli {:.0f} m / belirsiz {:.0f} m".format(
        s_, t_, r0["uzunluk_m"], r0["belirsiz_m"], r1["uzunluk_m"], r1["belirsiz_m"]))
else:
    satir.append("rastgele_100_cift_kappa3,-,-,-,-,-,-,{}".format(yok))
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
