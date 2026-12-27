"""Yatan insan kac metreden gorunur? Ortak lidar benzetimi + iki surucunun kendi zemin/engel ayrimi (kod degismeden cagrilir).   ./py -m yaya_sinavi.gorme
Kamyon duz yolda DURUR; onundeki insan (1,7 x 0,5 m, yola dik) her uzaklikta 60 kez taranir. Tablo: insandan en az bir engel noktasi kalan taramalarin yuzdesi."""
import numpy as np
from shapely.geometry import box
import ortak.cekirdek as C


def main():
    from beyin.zemin import zemin_ayir
    from ortak.bizim import duzlestir
    from sim.algi import zemin_ayir as kuzey_ayir
    from sim.dunya import Dunya, Engel
    from sim.lidar import Lidar
    U = (4, 5, 6, 7, 8, 10, 12, 15, 20)
    print("| Boy (cm) | Sürücü | " + " | ".join("%d m" % u for u in U) + " |\n|" + "---|" * (len(U) + 2))
    for h in (0.25, 0.30, 0.45):
        S = {"T4": [], "kuzey": []}
        for u in U:
            x = C.ON + u
            D = Dunya(box(-20, -4, 90, 4), [Engel(box(x, -0.85, x + 0.5, 0.85), h, "yatan")])
            L, n = Lidar(tohum=u), {"T4": 0, "kuzey": 0}
            for _ in range(60):
                p = L.tara(D, 0.0, 0.0, 0.0)
                yak = lambda q: int(((np.abs(q[:, 0] - x - 0.25) < 0.45) & (np.abs(q[:, 1]) < 1.05)).any())
                n["T4"] += yak(duzlestir(p, zemin_ayir(p))[0])
                n["kuzey"] += yak(p[kuzey_ayir(p)[0]])
            for k in S:
                S[k].append(round(100 * n[k] / 60))
        for k in S:
            print("| %d | %s | " % (round(h * 100), k) + " | ".join("%%%d" % q for q in S[k]) + " |")


if __name__ == "__main__":
    main()
