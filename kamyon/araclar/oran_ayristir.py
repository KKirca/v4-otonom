"""Tur 3 A: ikinci turun 34 sn'si neden kuculdu? Ayni yarisin dort hali (yalniz a ve c1; %50): eski/yeni tohum x bina/yol basina kapanma. -> sonuclar/oran_ayristir.csv"""
import csv
import os
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from araclar import dunya as W
from araclar.istatistik import ortalama_ga
from araclar.uydu_yarisi import cift, graf, servis_yap, surus
from beyin.haritalar import KOK


def tek(a):
    ad, t, yol = a
    d = W.uret(t, *W.ORAN[ad], yol_pi=0.5 if yol else None)
    A, H, _ = cift(d, t)
    x, y = (surus(servis_yap(m, d, yol_pi=0.5 if yol else None), d.kapali, A, H)["sure"] for m in ("a_uydu_yok", "c1_beklenen"))
    return dict(isaret=ad, tohum=t, kapanma="yol başına" if yol else "bina başına", uydusuz_sn=round(x, 1), yeni_sn=round(y, 1))


if __name__ == "__main__":
    W.yerler(), W.yol_no(), graf()
    L = [(ad, t, y) for ad in W.ORAN for b in (23000, 40000) for t in range(b, b + 200) for y in (False, True)]
    with ProcessPoolExecutor(int(os.environ.get("SUREC", 8))) as e:
        R = list(e.map(tek, L, chunksize=8))
    with open(os.path.join(KOK, "sonuclar", "oran_ayristir.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, R[0])
        w.writeheader()
        w.writerows(R)
    print("| İşaret oranları | Tohumlar | Kapanma | Yeni − uydusuz (sn) |\n|---|---|---|---|")
    for ad in W.ORAN:
        for y in ("bina başına", "yol başına"):
            for b in (23000, 40000, 0):
                q = [r["yeni_sn"] - r["uydusuz_sn"] for r in R if r["isaret"] == ad and r["kapanma"] == y and (not b or b <= r["tohum"] < b + 200)]
                print("| %s | %s | %s | %+.0f (%+.0f … %+.0f) |" % (ad, b or "ikisi (400)", y, *ortalama_ga(np.array(q))))
