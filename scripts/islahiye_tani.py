"""Adim 6c tani: modelleri YALNIZ Islahiye dogrulama karolarinda olcer (Dice, precision, recall; esik 0,5).

Kahramanmaras, KATE test ve inputs/ Maxar goruntuleri KULLANILMAZ (resim onayi bekleniyor).
Kullanim: LC_ALL=C python -m scripts.islahiye_tani checkpoints/post_best.pth checkpoints/bright_post_deneme_devam_seed1.pth
"""
import argparse
from pathlib import Path

import numpy as np
import torch

from dr.unet import UNet
from scripts.train_bright import DIS, bright_listeleri, bright_yukle

ROOT = Path(__file__).resolve().parents[1]


def olc(model, X, Y, G, dev, esikler=(0.5,)):
    sonuc = {e: [0.0, 0.0, 0.0] for e in esikler}
    pozitif_olasilik = []
    with torch.no_grad(), torch.autocast(dev, enabled=dev == "cuda"):
        for i in range(len(X)):
            x = torch.from_numpy(X[i:i + 1]).to(dev).permute(0, 3, 1, 2).float() / 255.0
            pr = torch.sigmoid(model(x).float())[0, 0].cpu().numpy()
            g = G[i].astype(bool)
            y = Y[i].astype(bool) & g
            if y.any():
                pozitif_olasilik.append(float(pr[y].mean()))
            for e in esikler:
                p = (pr > e) & g
                sonuc[e][0] += (p & y).sum(); sonuc[e][1] += (p & ~y).sum(); sonuc[e][2] += (~p & y).sum()
    return sonuc, float(np.mean(pozitif_olasilik)) if pozitif_olasilik else float("nan")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("ckpt", nargs="+")
    a = ap.parse_args(argv)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    _, dogr = bright_listeleri(ROOT / "data/bright/karolar.csv")
    X, _, Y, G, _ = bright_yukle(dogr, DIS)
    print("Islahiye: {} karo | gecerli piksellerde enkaz orani %{:.3f}".format(
        len(X), 100 * (Y * G).sum() / G.sum()))
    print("model,esik,dice,precision,recall,enkaz_piksellerinde_ort_olasilik")
    for c in a.ckpt:
        m = UNet(in_channels=3, out_channels=1).to(dev)
        m.load_state_dict(torch.load(ROOT / c, map_location=dev, weights_only=True))
        m.eval()
        s, po = olc(m, X, Y, G, dev, esikler=(0.2, 0.5))
        for e, (tp, fp, fn) in s.items():
            print("{},{},{:.4f},{:.4f},{:.4f},{:.3f}".format(
                Path(c).name, e, 2 * tp / (2 * tp + fp + fn + 1e-6), tp / (tp + fp + 1e-6), tp / (tp + fn + 1e-6), po))


if __name__ == "__main__":
    main()
