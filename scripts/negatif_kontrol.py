"""Adim 6: Negatif kontrol. Ayni model ve ayni parametrelerle enkazsiz (2022-07-26) ve enkazli (2023-02-11)
Maxar goruntulerinde tespit sayisi (toplam ve guclu). Yol agi gerekmez (internetsiz).

Kullanim: LC_ALL=C python -m scripts.negatif_kontrol [--ckpt checkpoints/post_best.pth] [--thr 0.5]
Kabul olcutu (otonom gorev): guclu(2022) < 0.5 * guclu(2023-02-11).
"""
import argparse

import numpy as np
import rasterio

from dr.georef import classify, detections
from dr.infer import load_model, predict_prob

GORUNTULER = {"2022-07-26 (enkazsiz)": "inputs/maxar_2022-07-26_10300100D797E100.tif",
              "2023-02-11 (enkazli)": "inputs/maxar_2023-02-11_10300100E19A4400.tif"}
UTM = "EPSG:32637"


def say(model, yol, thr=0.5):
    with rasterio.open(yol) as src:
        img = np.moveaxis(src.read([1, 2, 3]), 0, -1)
        T, crs = src.transform, src.crs
    prob = predict_prob(model, img)
    dets = detections(prob, T, crs, UTM, thr=thr)
    guclu, zayif = classify(dets)
    return {"tespit": len(dets), "guclu": len(guclu), "zayif": len(zayif),
            "piksel_yuzde": float(100 * (prob > thr).mean())}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", default="checkpoints/post_best.pth")
    ap.add_argument("--thr", type=float, default=0.5)
    a = ap.parse_args(argv)
    model = load_model(a.ckpt, 3)
    sonuc = {ad: say(model, yol, a.thr) for ad, yol in GORUNTULER.items()}
    for ad, s in sonuc.items():
        print("{} | {} | tespit {} (guclu {}, zayif {}) | esik ustu piksel %{:.2f}".format(
            a.ckpt, ad, s["tespit"], s["guclu"], s["zayif"], s["piksel_yuzde"]))
    g22, g23 = (sonuc[k]["guclu"] for k in GORUNTULER)
    print("OLCUT guclu(2022) < 0.5*guclu(2023): {} < {} -> {}".format(g22, 0.5 * g23, "GECTI" if g22 < 0.5 * g23 else "KALDI"))
    return sonuc


if __name__ == "__main__":
    main()
