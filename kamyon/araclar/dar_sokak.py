"""Asama 11: hangi sokaga hangi kamyon girer? Kamyonun geometri olarak donemedigi kavsak baglantilari ve bu yuzden ulasamadigi yollar.

  ./py -m araclar.dar_sokak       -> sonuclar/dar_sokak.csv, videolar/dar_sokak_<harita>.png
Kendi olculeriyle: 5,2 x 2,63 m (carlacola) ve 7,94 x 2,89 m (european_hgv). Yol genisligi OSM turunden varsayilir; park etmis arac hesaba katilmaz.
"""
import csv
import os
import numpy as np
from beyin.arac import AracOlcu
from beyin.haritalar import KOK, yukle

KUCUK, BUYUK = AracOlcu(5.204, 2.627, 2.665, 1.396), AracOlcu(7.936, 2.891, 4.411, 1.861)


def ulasim(h, yasak):
    """En buyuk karsilikli ulasilabilir parca kumesi: buradan girip cikilabilen yollar."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    P = h.parcalar
    q = [(p.no, z) for p in P for z in p.sonra if z not in yasak and p.no not in yasak]
    n = len(P)
    a = np.array(q)
    k, L = connected_components(coo_matrix((np.ones(len(a)), (a[:, 0], a[:, 1])), shape=(n, n)), directed=True, connection="strong")
    b = np.bincount(L, weights=[p.uz * (not p.kavsak) for p in P]).argmax()
    return L == b


def main():
    from PIL import Image, ImageDraw
    from araclar.ciz import Cizer, font
    from beyin.karar import donus_yasaklari
    R = []
    for ad, baslik in (("maras", "Kahramanmaraş"), ("turkoglu", "Türkoğlu")):
        h = yukle(ad)
        kav = [p.no for p in h.parcalar if p.kavsak]
        top = sum(p.uz for p in h.parcalar if not p.kavsak)
        U = {}
        for k, a in (("5,2 m", KUCUK), ("7,9 m", BUYUK)):
            y = donus_yasaklari(h, a)
            U[k] = ulasim(h, y)
            m = sum(p.uz for p in h.parcalar if not p.kavsak and U[k][p.no])
            R.append({"harita": ad, "kamyon": k, "kavsak_baglantisi": len(kav), "donulemeyen": len(y), "donulemeyen_yuzde": round(100 * len(y) / len(kav), 1), "serit_m": round(top), "girip_cikilabilen_m": round(m), "girip_cikilabilen_yuzde": round(100 * m / top, 1)})
        tam = ulasim(h, set())
        m = sum(p.uz for p in h.parcalar if not p.kavsak and tam[p.no])
        R.append({"harita": ad, "kamyon": "kısıtsız (her yerde döner)", "kavsak_baglantisi": len(kav), "donulemeyen": 0, "donulemeyen_yuzde": 0.0, "serit_m": round(top), "girip_cikilabilen_m": round(m), "girip_cikilabilen_yuzde": round(100 * m / top, 1)})
        c = Cizer(h, (h.N.min(0) + h.N.max(0)) / 2, float(np.ptp(h.N, axis=0).max()) * 1.04, (1400, 1400))
        im = Image.fromarray(c.zemin.copy())
        d = ImageDraw.Draw(im)
        for p in h.parcalar:
            if p.kavsak or len(p.xy) < 2:
                continue
            r = (120, 120, 120) if not tam[p.no] else (30, 130, 60) if U["7,9 m"][p.no] else (217, 130, 0) if U["5,2 m"][p.no] else (198, 40, 40)
            d.line([tuple(q) for q in c.p(p.xy)], fill=r, width=5)
        d.rectangle((0, 0, 1400, 74), fill="white")
        d.text((12, 8), "%s: hangi sokağa hangi kamyon girip çıkabilir?" % baslik, fill=(0, 0, 0), font=font(24))
        x = 12
        for t, r in (("7,9 m'lik de girer", (30, 130, 60)), ("yalnız 5,2 m'lik girer", (217, 130, 0)), ("ikisi de giremez", (198, 40, 40)), ("haritada zaten çıkışı yok (tek yön / sınır)", (120, 120, 120))):
            d.rectangle((x, 46, x + 22, 62), fill=r)
            d.text((x + 28, 43), t, fill=(0, 0, 0), font=font(18))
            x += 48 + int(d.textlength(t, font=font(18)))
        im.save(os.path.join(KOK, "videolar", "dar_sokak_%s.png" % ad))
    with open(os.path.join(KOK, "sonuclar", "dar_sokak.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, R[0])
        w.writeheader()
        w.writerows(R)
    for r in R:
        print(r)


if __name__ == "__main__":
    main()
