"""Adim 6 teshis, madde 6: envanter (model calistirmaz, yalniz dosya sayilari ve kunye).

- data/xbd: once/sonra ciftleri, etiket (json) ve hedef (png) sayilari, olay basina; yikilmis (4) iceren cift sayisi.
- data/xbd_patches: dosya turleri ve boyutlari.
- Kahramanmaras BRIGHT "once" karolarinin kunyesi ile inputs/maxar_2022-07-26 goruntusunun kunyesi (piksel okunmaz,
  yalniz rasterio metadata).
Kullanim: LC_ALL=C python -m scripts.teshis_envanter
"""
import collections
import csv
import os
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DIS = Path.home() / "dis_repolar" / "quake-damage-tr"


def xbd():
    from PIL import Image
    d = ROOT / "data/xbd/train"
    ad = lambda n: n.rsplit("_", 2)[0]  # olay_00000000
    olay = lambda b: b.rsplit("_", 1)[0]
    goruntu = collections.defaultdict(set)
    for n in os.listdir(d / "images"):
        goruntu[ad(n)].add("pre" if "_pre_" in n else "post")
    cift = sorted(b for b, v in goruntu.items() if v == {"pre", "post"})
    etiket = set(os.listdir(d / "labels")); hedef = set(os.listdir(d / "targets"))
    print("xbd/train: goruntu dosyasi {}, cift {}, tek {}".format(sum(len(v) for v in goruntu.values()), len(cift),
                                                               len(goruntu) - len(cift)))
    print("  post json {}, pre json {}, post hedef png {}".format(
        sum(b + "_post_disaster.json" in etiket for b in cift), sum(b + "_pre_disaster.json" in etiket for b in cift),
        sum(b + "_post_disaster_target.png" in hedef for b in cift)))
    say = collections.Counter(); yik = collections.Counter(); px = collections.Counter()
    for b in cift:
        a = np.array(Image.open(d / "targets" / (b + "_post_disaster_target.png")))
        say[olay(b)] += 1
        u, k = np.unique(a, return_counts=True)
        for x, y in zip(u, k):
            px[int(x)] += int(y)
        if (a == 4).any():
            yik[olay(b)] += 1
    print("  hedef piksel degerleri (0 arka plan, 1 hasarsiz, 2 az, 3 cok, 4 yikilmis):", dict(sorted(px.items())))
    print("  olay,cift,yikilmis_iceren_cift")
    for o in sorted(say):
        print("  {},{},{}".format(o, say[o], yik[o]))
    print("  toplam,{},{}".format(sum(say.values()), sum(yik.values())))


def patches():
    d = ROOT / "data/xbd_patches"
    tur = collections.Counter(n.rsplit("_", 1)[-1] for n in os.listdir(d))
    print("xbd_patches: dosya turleri", dict(tur))
    for t in sorted(tur):
        n = next(x for x in sorted(os.listdir(d)) if x.endswith("_" + t))
        a = np.load(d / n, mmap_mode="r")
        print("  {}: ornek {} sekil {} {}".format(t, n, a.shape, a.dtype))


def kahramanmaras():
    import rasterio
    with open(ROOT / "data/bright/karolar.csv") as f:
        km = [r for r in csv.DictReader(f) if r["sehir"] == "Kahramanmaras"]
    with rasterio.open(ROOT / "inputs/maxar_2022-07-26_10300100D797E100.tif") as s:
        ib, icrs, ires, itags = s.bounds, s.crs, s.res, s.tags()
    print("inputs/maxar_2022-07-26_10300100D797E100.tif: crs {}, piksel {}, sinir {}, etiketler {}".format(
        icrs, ires, tuple(round(v, 1) for v in ib), itags))
    res = collections.Counter(); etk = collections.Counter(); kesisen = 0; crs = collections.Counter()
    for r in km:
        with rasterio.open(DIS / "data/raw/bright/pre-event/{}_pre_disaster.tif".format(r["tile"])) as s:
            res[tuple(round(v, 4) for v in s.res)] += 1
            crs[str(s.crs)] += 1
            etk[tuple(sorted(s.tags().items()))] += 1
            b = s.bounds
            if s.crs == icrs and b.left < ib.right and b.right > ib.left and b.bottom < ib.top and b.top > ib.bottom:
                kesisen += 1
    print("Kahramanmaras BRIGHT once karolari: {} karo, crs {}, piksel boylari {}, kunye etiketleri {}".format(
        len(km), dict(crs), dict(res), dict(etk)))
    print("  2022-07-26 goruntusunun sinirlariyla kesisen karo: {}".format(kesisen))


if __name__ == "__main__":
    xbd(); patches(); kahramanmaras()
