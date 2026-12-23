"""Adim 6: Microsoft bina haritasindan yikilan binalar silinmis mi? (model calistirmaz)

Islahiye, Antakya, Osmaniye: BRIGHT'a gore enkaz (3), hasarli (2) ve saglam (1) binalarin yuzde kaci haritada var?
"Var" = bina piksellerinin en az %30'u haritanin icinde (docs/ADIM6_BINA_MASKESI.md bolum 0 ile ayni); pay 0 ve 3 m.
confidence = -1: footprint 2023-12-01 oncesi surumden (README, "Building confidence scores"). Kahramanmaras'a bakilmaz.
Kullanim: LC_ALL=C python -m scripts.ms_silinme
"""
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from dr import bina_maske as B
from dr import teshis as T

ROOT = Path(__file__).resolve().parents[1]
DIS = Path.home() / "dis_repolar" / "quake-damage-tr"
SEHIRLER = ("Islahiye", "Antakya", "Osmaniye")
G = {}


def karolar(sehir):
    with open(ROOT / "data/bright/karolar.csv") as f:
        return [r for r in csv.DictReader(f) if r["sehir"] == sehir and r["post_var"] == "1"
                and r["hizalama"] not in ("rejected", "getirilmedi")]


def harita(sehir):
    yol = ROOT / "data/bina_haritalari" / ("ms.geojson" if sehir == "Islahiye" else "ms_{}.geojson".format(sehir.lower()))
    if not yol.exists():
        from scripts.bina_haritalari import PAY_DERECE, ms_indir
        r = karolar(sehir)
        f = lambda k, fn: fn(float(x[k]) for x in r)
        yol.write_text(json.dumps(ms_indir((f("west", min) - PAY_DERECE, f("south", min) - PAY_DERECE,
                                            f("east", max) + PAY_DERECE, f("north", max) + PAY_DERECE))))
    return yol


def bir_karo(is_):
    import rasterio
    sehir, r = is_
    if sehir not in G:
        G[sehir] = B.harita_oku(harita(sehir))
    g = G[sehir]
    _, _, e, kap = T.karo_yukle(r, DIS)
    with rasterio.open(DIS / "data/raw/bright/target/{}_building_damage.tif".format(r["tile"])) as s:
        tr = s.transform
    k0 = B.kimlik_raster(g, tr, e.shape, 0.0)
    o0, o3 = B.bina_ortusme(e, kap, k0 > 0, k0), B.bina_ortusme(e, kap, B.maske(g, tr, e.shape, 3.0))
    eski = np.array([k > 0 and float(g["confidence"].iloc[int(k) - 1]) < 0 for k in o0[:, 6]], bool)
    return np.c_[o0[:, :2], o0[:, 3], o3[:, 3], eski]


def main():
    print("| sehir | harita (bina; 2023-12 oncesi surumden) | BRIGHT sinifi | bina | haritada (0 m) | haritada (3 m) |")
    print("|---|---|---|---|---|---|")
    with ProcessPoolExecutor(6) as ex:
        for s in SEHIRLER:
            c = [f["properties"].get("confidence", -1) for f in json.load(open(harita(s)))["features"]]
            b = np.concatenate(list(ex.map(bir_karo, [(s, r) for r in karolar(s)], chunksize=8)))
            b = b[b[:, 1] >= T.BINA_KAPSAMA]
            for ad, k in (("enkaz", 3), ("hasarli", 2), ("saglam", 1)):
                m = b[b[:, 0] == k]
                yz = lambda j: "%{:.1f}".format(100 * (m[:, j] >= 0.30).mean()) if len(m) else "-"
                print("| {} | {} ; %{:.0f} | {} | {} | {} | {} |".format(s, len(c), 100 * np.mean(np.array(c, float) < 0), ad, len(m), yz(2), yz(3)))


if __name__ == "__main__":
    main()
