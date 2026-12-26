"""S0: 10 dakika (gercek zaman) araliksiz surus. Kare/sn, sunucu bellegi ve ekran karti bellegi -> sonuclar/S0_carla.csv

  ./py -m sim_carla.s0 [dakika]
"""
import csv
import os
import sys
import time
import numpy as np
from beyin.haritalar import KOK, yukle
from beyin.karar import Beyin
from sim_carla import sim as S
from sim_carla.maras import bellek


def main(dk=10.0):
    c = S.baglan()
    w = S.kasaba(c, "Town02_Opt")
    S.senkron(w)
    S.temizle(w)
    h, rng = yukle("Town02_Opt"), np.random.default_rng(0)
    kv = [p for p in h.parcalar if not p.kavsak and p.uz > 40]
    s = S.CarlaSim(w, *kv[0].xy[12], kv[0].aci[12])
    R, bas, b, hedef, yol, son = [], time.time(), None, 0, 0.0, None
    kare, t1, k1 = 0, time.time(), 0
    try:
        while time.time() - bas < dk * 60:
            g = s.gozlem()
            if b is None or b.bitti:
                hedef += b is not None and b.durum == "BITTI"
                p = kv[int(rng.integers(len(kv)))]
                b = Beyin(h, s.arac, (*p.xy[len(p.xy) // 2], p.aci[len(p.xy) // 2]))
            s.uygula(b.adim(g))
            yol += np.hypot(g.x - son[0], g.y - son[1]) if son else 0.0
            son = (g.x, g.y)
            kare += 1
            if time.time() - t1 >= 10:
                rss, gpu = bellek()
                R.append({"gecen_sn": round(time.time() - bas), "kare_sn": round((kare - k1) / (time.time() - t1), 1), "sunucu_bellek_gb": rss, "ekran_karti_mb": gpu,
                          "simulasyon_sn": round(kare * S.DT), "yol_m": round(yol), "varilan_hedef": hedef, "carpma": int(s.carpti)})
                t1, k1 = time.time(), kare
    finally:
        s.kapat()
        S.senkron(w, False)
        with open(os.path.join(KOK, "sonuclar", "S0_carla.csv"), "w", newline="") as f:
            y = csv.DictWriter(f, R[0])
            y.writeheader()
            y.writerows(R)
    k = [r["kare_sn"] for r in R]
    print("S0: %d sn, kare/sn ortanca %.0f en dusuk %.0f | bellek %s -> %s GB | ekran karti %s -> %s MB | %d hedef, %d m, carpma %d" % (
        R[-1]["gecen_sn"], np.median(k), min(k), R[0]["sunucu_bellek_gb"], R[-1]["sunucu_bellek_gb"], R[0]["ekran_karti_mb"], R[-1]["ekran_karti_mb"], hedef, yol, R[-1]["carpma"]))


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 10.0)
