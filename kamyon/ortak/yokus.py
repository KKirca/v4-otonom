"""Tur 3 C3: dalgali arazide zemini engel sanma orani. Sabit 0,3 m esigi / isin boyunca yuruyus.   ./py -m ortak.yokus <klasor> -> sonuclar/yokus_zemin.csv"""
import csv
import os
import sys
import numpy as np
import shapely
from beyin.zemin import zemin_ayir
from ortak.cekirdek import KOK, Arac, engebe, yukle


def main():
    from sim.dunya import Dunya, Engel
    from sim.lidar import Lidar
    K, R = sys.argv[1], []
    for f in sorted(os.listdir(K)):
        sn = yukle(os.path.join(K, f))
        if not sn["E"]:
            continue
        D = Dunya(sn["yol_alani"], [Engel(p, h, t) for p, h, t in sn["E"]])
        U = shapely.union_all([p for p, h, _ in sn["E"]])
        k, L = Arac(*sn["A"]), Lidar(tohum=1)
        p0 = L.tara(D, k.x, k.y, k.a)
        c, s = np.cos(k.a), np.sin(k.a)
        W = np.c_[k.x + p0[:, 0] * c - p0[:, 1] * s, k.y + p0[:, 0] * s + p0[:, 1] * c]
        eng = shapely.distance(U, shapely.points(W)) < 0.15
        yak = np.hypot(p0[:, 0], p0[:, 1]) < 35
        for g in (0.0, 0.7, 1.4):
            p = p0.copy()
            p[:, 2] += engebe(g, k, p) if g else 0
            for ad, m in (("sabit 0,3 m", (p[:, 2] > 0.3) & (p[:, 2] < 3.0)), ("ışınsal yürüyüş", zemin_ayir(p))):
                z, e = yak & ~eng & (np.abs(p0[:, 2]) < 0.1), yak & eng & (p0[:, 2] > 0.45) & (p0[:, 2] < 2.5)
                R.append((g, ad, (m & z).sum() / max(z.sum(), 1), (m & e).sum() / max(e.sum(), 1)))
    S = []
    print("| En çok yokuş | Yöntem | Zemini engel sanma | Engeli bulma |\n|---|---|---|---|")
    for g in (0.0, 0.7, 1.4):
        for ad in ("sabit 0,3 m", "ışınsal yürüyüş"):
            q = np.array([r[2:] for r in R if r[:2] == (g, ad)]).mean(0)
            S.append({"yokus_yuzde": round(100 * g * np.pi / 75, 1), "yontem": ad, "zemini_engel_sanma_yuzde": round(100 * q[0], 2), "engeli_bulma_yuzde": round(100 * q[1], 1), "sahne": len(R) // 6})
            print("| %%%.0f | %s | %%%.2f | %%%.1f |" % (S[-1]["yokus_yuzde"], ad, 100 * q[0], 100 * q[1]))
    with open(os.path.join(KOK, "sonuclar", "yokus_zemin.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, S[0])
        w.writeheader()
        w.writerows(S)


main()
