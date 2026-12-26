"""Tur 3, A3: kapanma orani %30-70 iken rota yarisi. Kapanma YOL basina (dunya.uret yol_pi); kamyon orani dogru ya da yanlis bilir.

  ./py -m araclar.oran_yarisi gelistirme 0 40
  ./py -m araclar.oran_yarisi sinav 40000 200 --sinav 1    -> sonuclar/oran_yarisi.csv
  ./py -m araclar.oran_yarisi tablo                        kayitli sonuctan tablolari yeniden yazar
"""
import argparse
import csv
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from araclar import dunya as W
from araclar.istatistik import ortalama_ga
from araclar.uydu_yarisi import cift, graf, servis_yap, surus
from beyin.haritalar import KOK

ORANLAR = (0.3, 0.4, 0.5, 0.6, 0.7)
SINAV = os.path.join(KOK, "sonuclar", "oran_yarisi.csv")
ALAN = ["sinav", "isaret", "oran", "sanilan", "tohum", "yontem", "vardi", "sure_sn", "yol_m", "cikmaz", "neden", "en_kisa_m"]


def tek(a):
    tohum, ad, pi = a
    d = W.uret(tohum, *W.ORAN[ad], yol_pi=pi)
    A, H, uz = cift(d, tohum)
    R = []
    for y, sanilan in [("a_uydu_yok", pi), ("b2_s7_yedekli", pi), ("d_gercegi_bilen", pi)] + [("c1_beklenen", q) for q in ORANLAR]:
        r = surus(servis_yap(y, d, yol_pi=sanilan), d.kapali, A, H)
        R.append(dict(isaret=ad, oran=pi, sanilan=sanilan, tohum=tohum, yontem=y, vardi=r["vardi"], sure_sn=round(r["sure"], 1), yol_m=round(r["yol"]), cikmaz=r["cikmaz"], neden=r["neden"], en_kisa_m=round(uz)))
    return R


def tablo(R):
    """-> {isaret: kesinlesme orani ya da None}. Fark = c1 - a (eksi: daha hizli)."""
    son = {}
    f = lambda x: "%+.0f (%+.0f … %+.0f)" % ortalama_ga(x)
    for ad in dict.fromkeys(r["isaret"] for r in R):
        S, V = {}, {}
        for r in R:
            if r["isaret"] == ad:
                k = (float(r["oran"]), r["yontem"], float(r["sanilan"]))
                S.setdefault(k, {})[int(r["tohum"])] = float(r["sure_sn"])
                V[k] = V.get(k, 0) + int(r["vardi"])
        D = lambda *k: np.array([S[k][t] for t in sorted(S[k])])
        n = len(D(0.5, "a_uydu_yok", 0.5))
        print("\n**%s işaret oranları** (her satır %d yolculuk; süre sn; fark = yeni yöntem − rakip, %%95 aralık)\n" % ("Kahramanmaraş" if ad == "maras" else "İslahiye", n))
        print("| Gerçek oran | Uydu yok | S7 yedekli | Yeni yöntem (doğru bilir) | Gerçeği bilen | Uydusuza göre fark | S7 yedekliye göre fark | Vardı (yeni) |\n|---|---|---|---|---|---|---|---|")
        kesin = {}
        for p in ORANLAR:
            a, b, c, d = D(p, "a_uydu_yok", p), D(p, "b2_s7_yedekli", p), D(p, "c1_beklenen", p), D(p, "d_gercegi_bilen", p)
            kesin[p] = ortalama_ga(c - a)[2] < 0
            print("| %%%.0f | %.0f | %.0f | %.0f | %.0f | %s%s | %s | %d/%d |" % (100 * p, a.mean(), b.mean(), c.mean(), d.mean(), f(c - a), " **kesin**" if kesin[p] else "", f(c - b), V[(p, "c1_beklenen", p)], n))
        print("\nKamyon oranı yanlış bilirse (uydusuza göre fark):\n\n| Gerçek \\ kamyonun sandığı | %s |\n|---|%s" % (" | ".join("%%%.0f" % (100 * q) for q in ORANLAR), "---|" * len(ORANLAR)))
        for p in ORANLAR:
            print("| %%%.0f | %s |" % (100 * p, " | ".join(f(D(p, "c1_beklenen", q) - D(p, "a_uydu_yok", p)) for q in ORANLAR)))
        o = [p for p in ORANLAR if all(kesin[q] for q in ORANLAR if q >= p)]
        son[ad] = min(o) if o else None
        print("\nKazancın kesinleştiği oran: %s" % ("%%%.0f ve üstü" % (100 * son[ad]) if o else "taranan aralıkta (%30–%70) kesinleşmiyor"))
    return son


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ne", choices=["gelistirme", "sinav", "tablo"])
    ap.add_argument("ilk", type=int, nargs="?", default=0)
    ap.add_argument("adet", type=int, nargs="?", default=40)
    ap.add_argument("--sinav", type=int, default=0)
    a = ap.parse_args()
    if a.ne == "tablo":
        return tablo(list(csv.DictReader(open(SINAV, encoding="utf-8"))))
    if (a.ilk >= 1000) != bool(a.sinav):
        sys.exit("Tohum 1000+ yalniz --sinav ile")
    W.yerler(), W.yol_no(), graf()
    t0 = time.time()
    is_ = [(t, ad, p) for ad in W.ORAN for p in ORANLAR for t in range(a.ilk, a.ilk + a.adet)]
    with ProcessPoolExecutor(int(os.environ.get("SUREC", 14))) as e:
        R = [r for q in e.map(tek, is_, chunksize=4) for r in q]
    yol = SINAV if a.sinav else os.path.join(KOK, "logs", "oran_gelistirme.csv")
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ALAN)
        w.writeheader()
        w.writerows({**r, "sinav": a.sinav or ""} for r in R)
    tablo(R)
    print("%.0f sn | %s" % (time.time() - t0, yol))


if __name__ == "__main__":
    main()
