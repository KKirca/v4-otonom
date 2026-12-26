"""Tur 3 C6: 7,9 m'lik kamyon Kahramanmaras merkezinde, TEK HAMLEDE ULASILAMAYAN hedeflere manevrayla varabiliyor mu? (hafif simulator, engelsiz)

  ./py -m araclar.dar_yolculuk 0 10                  gelistirme
  ./py -m araclar.dar_yolculuk 43000 20 --sinav 1    -> sonuclar/dar_yolculuk.csv
Yolculuk: 200-700 m; tek hamlelik rota YOK, manevrayla gecilebilen baglantilarla VAR (araclar/dar_sokak_manevra ayni aramasi). Hakem: carpma, govde yol disi, varis 6 m.
"""
import argparse
import csv
import os
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from araclar.dar_sokak import BUYUK
from beyin.haritalar import KOK, yukle


def tek(a):
    t, ayar = a
    import math
    from araclar.senaryo import _yer
    from beyin import ayar as AY
    from beyin.karar import Beyin
    from beyin.rota import RotaServisi
    from sim_hafif.sim import HafifSim
    h, rng = yukle("maras"), np.random.default_rng(t * 1000 + 6)
    for _ in range(3000):
        A, B = _yer(h, rng, True), _yer(h, rng)
        if not 120 < math.dist(A[:2], B[:2]) < 500:
            continue
        s = RotaServisi(h)
        r = s.rota(h.bul(*A), s.hedefler(*B))
        if not r or not 200 < r["uz"] < 700:
            continue
        b = Beyin(h, BUYUK, B, ayar=getattr(AY, ayar))
        if b.servis.rota(h.bul(*A), b.hedefler) is None:
            break
    sim = HafifSim(BUYUK, *A, tohum=t)
    P, disari, kot = BUYUK.cevre(0.5), 0.0, 0.0
    w = BUYUK.genislik / 2 - 0.2
    T = np.array([(0, w), (0, -w), (BUYUK.dingil, w), (BUYUK.dingil, -w)])
    while True:
        g = sim.gozlem()
        sim.uygula(b.adim(g))
        c, q = math.cos(g.aci), math.sin(g.aci)
        d = lambda K: float(h.disari(np.c_[g.x + K[:, 0] * c - K[:, 1] * q, g.y + K[:, 0] * q + K[:, 1] * c]).max())
        disari, kot = max(disari, d(P)), max(kot, d(T))
        if b.bitti and abs(g.hiz) < 0.05 or g.t > 900:
            break
    m = math.dist((g.x, g.y), B[:2])
    return dict(tohum=t, ayar=ayar, vardi=int(b.durum == "BITTI" and m < 6), bitis=b.durum if g.t <= 900 else "süre doldu", sure_sn=round(g.t), rota_m=round(r["uz"]), manevra=sum(o["olay"] == "manevra" for o in b.olay), teker_disi=round(max(0, kot), 2), govde_disi=round(max(0, disari), 2), hesap_sn=round(b.man_hesap))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ilk", type=int)
    ap.add_argument("adet", type=int)
    ap.add_argument("--sinav", type=int, default=0)
    ap.add_argument("--ayar", default="TUR4,C6")
    a = ap.parse_args()
    if (a.ilk >= 1000) != bool(a.sinav):
        sys.exit("Tohum 1000+ yalniz --sinav ile")
    with ProcessPoolExecutor(int(os.environ.get("SUREC", 10))) as e:
        R = list(e.map(tek, [(t, y) for y in a.ayar.split(",") for t in range(a.ilk, a.ilk + a.adet)]))
    for r in R:
        if r["ayar"] != "TUR4":
            print(r)
    for y in a.ayar.split(","):
        q = [r for r in R if r["ayar"] == y]
        print("%s: vardı %d/%d, temiz (teker ≤ 0,30) %d" % (y, sum(r["vardi"] for r in q), len(q), sum(r["vardi"] and r["teker_disi"] <= 0.3 for r in q)))
    if a.sinav:
        with open(os.path.join(KOK, "sonuclar", "dar_yolculuk.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, R[0])
            w.writeheader()
            w.writerows(R)


if __name__ == "__main__":
    main()
