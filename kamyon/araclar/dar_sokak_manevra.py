"""Tur 3 C: ileri-geri manevra acikken kamyon Kahramanmaras'ta hangi yollara girip cikabilir? (yalniz geometri; engel ve park etmis arac yok)

  ./py -m araclar.dar_sokak_manevra     -> sonuclar/dar_sokak_manevra.csv
Tek hamlede donulemeyen her kavsak baglantisinda Hibrit A* (beyin/manevra.py) gelen seritten cikan seride ileri-geri yol arar. Govdenin yol disina izni iki olcumde de ayni: 0,30 m.
"""
import csv
import os
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from araclar.dar_sokak import BUYUK, KUCUK, ulasim
from beyin import manevra as M
from beyin.haritalar import KOK, yukle
from beyin.karar import DISARI_SINIR, donus_yasaklari


def dene(a):
    ad, arac, p = a
    h = yukle(ad)
    P = h.parcalar

    def uzat(p, yon, m):
        L, top = [], 0.0
        while top < m:
            q = P[p].once if yon < 0 else P[p].sonra
            if not q:
                break
            p = min(q, key=lambda z: P[z].kavsak)
            z = np.c_[P[p].xy, np.unwrap(P[p].aci)]
            L.append(z[::-1] if yon < 0 else z)
            top += P[p].uz
        return np.vstack(L) if L else np.zeros((0, 3))
    G, C = uzat(p, -1, 25.0), uzat(p, 1, 28.0)
    if len(G) < 3 or len(C) < 4:
        return p, None
    H = np.vstack([np.c_[C[:28, 0] - np.sin(C[:28, 2]) * d, C[:28, 1] + np.cos(C[:28, 2]) * d, C[:28, 2]] for d in (0.0, 0.8, 1.6, -0.6)])
    for k in (4, 10, 16):                                         # kavsaktan bu kadar once dur, oradan ara
        if k >= len(G):
            break
        bas = tuple(float(q) for q in G[k])
        yer = M.Yer(h, arac, np.zeros((0, 2)), bas[0], bas[1])
        u = yer.uygun(H[:, 0], H[:, 1], H[:, 2])[1]
        if (u < DISARI_SINIR).any():
            r = M.hibrit(bas, H[u < DISARI_SINIR], yer, sinir=6000, tasma=DISARI_SINIR)
            if r:
                return p, len(r)
    return p, None


def main():
    R = []
    with ProcessPoolExecutor(int(os.environ.get("SUREC", 12))) as e:
        for ad in ("maras", "turkoglu"):
            h = yukle(ad)
            top = sum(p.uz for p in h.parcalar if not p.kavsak)
            U = ulasim(h, set())
            tam = round(100 * sum(p.uz for p in h.parcalar if not p.kavsak and U[p.no]) / top, 1)
            for ad_a, a in (("5,2 m", KUCUK), ("7,9 m", BUYUK)):
                y = donus_yasaklari(h, a)
                S = dict(e.map(dene, [(ad, a, p) for p in sorted(y)], chunksize=4))
                kalan = {p for p, n in S.items() if n is None}
                U = ulasim(h, y)
                once = round(100 * sum(p.uz for p in h.parcalar if not p.kavsak and U[p.no]) / top, 1)
                U = ulasim(h, kalan)
                sonra = round(100 * sum(p.uz for p in h.parcalar if not p.kavsak and U[p.no]) / top, 1)
                n = [q for q in S.values() if q]
                R.append({"harita": ad, "kamyon": ad_a, "kavsak_baglantisi": sum(p.kavsak for p in h.parcalar), "tek_hamlede_donulemeyen": len(y), "manevrayla_donulen": len(n), "ortanca_parca": float(np.median(n)) if n else 0,
                          "girip_cikilabilen_yuzde_once": once, "girip_cikilabilen_yuzde_manevrayla": sonra, "kisitsiz_ust_sinir_yuzde": tam})
                print(R[-1], flush=True)
    with open(os.path.join(KOK, "sonuclar", "dar_sokak_manevra.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, R[0])
        w.writeheader()
        w.writerows(R)


if __name__ == "__main__":
    main()
