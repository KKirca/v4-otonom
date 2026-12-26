"""Asama 13: ayni gun 5 ardisik sefer; oncekilerin gordukleri paylasilinca ne kazanilir? (graf benzetimi)

  ./py -m araclar.bildirim_degeri 0 20
  ./py -m araclar.bildirim_degeri 24000 50 --sinav 1       -> sonuclar/bildirim_degeri.csv
"""
import argparse
import csv
import os
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from araclar import dunya as W, uydu_yarisi as U
from araclar.istatistik import ortalama_ga
from beyin.haritalar import KOK

SEFER = 5


def gun(a):
    tohum, uydu = a
    d = W.uret(tohum, *W.ORAN["maras"])
    y, R = "c1_beklenen" if uydu else "a_uydu_yok", []
    ortak = U.servis_yap(y, d)
    for k in range(SEFER):
        A, H, uz = U.cift(d, tohum * 10 + k)
        for grup, s in (("paylasan", ortak), ("paylasmayan", U.servis_yap(y, d))):
            if grup == "paylasan":
                s.sayac += 1
            bilinen = int((s.I.gor == 1).sum()), int((s.I.gor == 0).sum())
            r = U.surus(s, d.kapali, A, H)
            R.append(dict(gun=tohum, uydu="var" if uydu else "yok", sefer=k + 1, grup=grup, vardi=r["vardi"], sure_sn=round(r["sure"], 1), yol_m=round(r["yol"]), cikmaz=r["cikmaz"], bilinen_kapali=bilinen[0], bilinen_acik=bilinen[1], en_kisa_m=round(uz)))
    return R


def tablo(R):
    for u in ("var", "yok"):
        q = [r for r in R if r["uydu"] == u]
        print("\n**Uydu bilgisi %s** (%d gün × %d sefer)\n\n| Sefer | Paylaşmayan (sn) | Paylaşan (sn) | Kazanılan süre (sn, %%95) | Çıkmaz: paylaşmayan → paylaşan | Önlenen çıkmaz (%%95) | Bilinen kapalı yer |\n|---|---|---|---|---|---|---|" % (u, len({r["gun"] for r in q}), SEFER))
        for k in [1, 2, 3, 4, 5, 0]:
            f = lambda g, z: np.array([float(r[z]) for r in q if r["grup"] == g and (k == 0 or int(r["sefer"]) == k)])
            a, b, ca, cb = f("paylasmayan", "sure_sn"), f("paylasan", "sure_sn"), f("paylasmayan", "cikmaz"), f("paylasan", "cikmaz")
            if k == 0:                                            # gun toplamı: gunler bagimsiz birim
                a, b, ca, cb = (v.reshape(-1, SEFER).sum(1) for v in (a, b, ca, cb))
            print("| %s | %.0f | %.0f | %+.0f (%+.0f … %+.0f) | %.2f → %.2f | %+.2f (%+.2f … %+.2f) | %s |" % (k or "gün toplamı", a.mean(), b.mean(), *ortalama_ga(a - b), ca.mean(), cb.mean(), *ortalama_ga(ca - cb), "%.1f" % f("paylasan", "bilinen_kapali").mean() if k else "–"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ilk", type=int)
    ap.add_argument("adet", type=int)
    ap.add_argument("--sinav", type=int, default=0)
    a = ap.parse_args()
    if (a.ilk >= 1000) != bool(a.sinav):
        sys.exit("Tohum 1000+ yalniz --sinav ile")
    W.yerler(), U.graf()
    with ProcessPoolExecutor(int(os.environ.get("SUREC", 10))) as e:
        R = [r for q in e.map(gun, [(t, u) for u in (True, False) for t in range(a.ilk, a.ilk + a.adet)]) for r in q]
    yol = os.path.join(KOK, "sonuclar", "bildirim_degeri.csv") if a.sinav else os.path.join(KOK, "logs", "bildirim_degeri.csv")
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, R[0])
        w.writeheader()
        w.writerows(R)
    tablo(R)
    print(yol)


if __name__ == "__main__":
    main()
