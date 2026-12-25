"""Adim 6 teshis (egitim yok): U-Net modellerini YALNIZ Islahiye ve KATE dogrulama setinde olcer.

Kahramanmaras, KATE test ve inputs/ goruntuleri KULLANILMAZ.
Kullanim:
  LC_ALL=C python -m scripts.teshis checkpoints/post_best.pth checkpoints/bright_post_seed1.pth ...
  LC_ALL=C python -m scripts.teshis --galeri checkpoints/bright_post_seed1.pth   # outputs/yanlis_alarm.png
Cikti: outputs/teshis/<model>.npz (dr.teshis.kaydet bicimi).
"""
import argparse
import csv
from pathlib import Path

import numpy as np
import torch

from dr import teshis as T
from dr.unet import UNet

ROOT = Path(__file__).resolve().parents[1]
DIS = Path.home() / "dis_repolar" / "quake-damage-tr"
CIKTI = ROOT / "outputs" / "teshis"


def model_yukle(yol, dev):
    m = UNet(in_channels=3, out_channels=1).to(dev)
    m.load_state_dict(torch.load(ROOT / yol, map_location=dev, weights_only=True))
    return m.eval()


def olasilik(model, post, dev):
    """Egitimdeki dogrula() ile ayni girdi: post / 255, tam karo, autocast."""
    with torch.no_grad(), torch.autocast(dev, enabled=dev == "cuda"):
        x = torch.from_numpy(post[None]).to(dev).permute(0, 3, 1, 2).float() / 255.0
        return torch.sigmoid(model(x).float())[0, 0].cpu().numpy()


def islahiye(model, satirlar, dev):
    sayim, toplam, bina, bina_karo = [], [], [], []
    for i, r in enumerate(satirlar):
        post, _, etiket, kap = T.karo_yukle(r, DIS)
        p = olasilik(model, post, dev)
        s, t = T.karo_sayimlari(p, etiket, kap)
        sayim.append(s); toplam.append(t)
        b = T.binalar(p, etiket, kap)
        bina.append(b); bina_karo.append(np.full(len(b), i))
    return np.stack(sayim), np.stack(toplam), np.concatenate(bina), np.concatenate(bina_karo)


def kate_val(model, dev):
    from scripts.train_ebd import kate_yukle
    post, _, y = kate_yukle("validation")
    sayim = np.zeros((2, len(T.ESIKLER)), np.int64); toplam = np.zeros(2, np.int64)
    for i in range(len(post)):
        p = olasilik(model, post[i], dev)
        for l in (0, 1):
            v = p[y[i] == l]; toplam[l] += v.size
            sayim[l] += [(v > e).sum() for e in T.ESIKLER]
    return sayim, toplam


def sahne_bilgisi(satirlar):
    """tile -> (catalog_id, tarih, off_nadir) dis projenin STAC tablosundan (karonun kullanilan sahnesi)."""
    with open(DIS / "data/interim/tile_to_maxar_post_adim6.csv") as f:
        tablo = {(r["tile"], r["catalog_id"]): r for r in csv.DictReader(f)}
    out = {}
    for r in satirlar:
        s = tablo[(r["tile"], r["catalog_id"])]
        out[r["tile"]] = (r["catalog_id"], s["datetime"][:10], float(s["off_nadir"]))
    return out


def galeri(ckpt, satirlar, dev, n=12, esik=0.5):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy import ndimage
    d = np.load(CIKTI / (Path(ckpt).stem + ".npz"))
    j = int(np.flatnonzero(np.isclose(d["esikler"], esik))[0])
    fp = d["sayim"][:, 0, j] + d["sayim"][:, 1, j]
    sira = np.argsort(-fp)[:n]
    bilgi = sahne_bilgisi(satirlar)
    model = model_yukle(ckpt, dev)
    fig, ax = plt.subplots(3, 4, figsize=(20, 15.6))
    for a, i in zip(ax.ravel(), sira):
        r = satirlar[i]
        post, _, etiket, kap = T.karo_yukle(r, DIS)
        p = olasilik(model, post, dev) > esik
        img = post.astype(float) / 255.0
        renk = np.zeros_like(img); alfa = np.zeros(img.shape[:2])
        yan = p & kap & (etiket <= 1)
        for m, c in ((yan & (etiket == 0), (1, 0, 0)), (yan & (etiket == 1), (1, 0, 1)),
                     (p & kap & (etiket == 3), (0, 1, 0)), (~p & kap & (etiket == 3), (1, 1, 0)),
                     (p & kap & (etiket == 2), (0, 0.6, 1))):
            renk[m] = c; alfa[m] = 0.55
        out = img * (1 - alfa[..., None]) + renk * alfa[..., None]
        sinir = (etiket > 0) & ~ndimage.binary_erosion(etiket > 0)
        out[sinir] = (1, 1, 1)
        a.imshow(out); a.set_xticks([]); a.set_yticks([])
        cid, tarih, aci = bilgi[r["tile"]]
        a.set_title("{} | {} {} | aci {:.1f}°\nyanlis alarm {:,} px | enkaz {:,} px".format(
            r["tile"].split("_")[-1], cid[:8], tarih, aci, int(fp[i]), int(d["toplam"][i, 3])), fontsize=10)
    fig.suptitle("{}: en cok yanlis alarm ureten 12 Islahiye karosu (esik {})\n"
                 "kirmizi: bina disi yanlis alarm, mor: saglam binada yanlis alarm, yesil: bulunan enkaz, "
                 "sari: kacirilan enkaz, mavi: hasarli binada tahmin (olcume girmez), beyaz: BRIGHT bina siniri\n"
                 "Goruntu: Maxar Open Data (CC BY-NC 4.0); etiket: BRIGHT".format(Path(ckpt).stem, esik), fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    hedef = ROOT / "outputs" / "yanlis_alarm.png"
    fig.savefig(hedef, dpi=70)
    print("yazildi:", hedef, "| karolar:", [satirlar[i]["tile"] for i in sira])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("ckpt", nargs="+")
    ap.add_argument("--galeri", action="store_true")
    a = ap.parse_args(argv)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    satirlar = T.islahiye_satirlari(ROOT / "data/bright/karolar.csv")
    if a.galeri:
        return galeri(a.ckpt[0], satirlar, dev)
    for c in a.ckpt:
        m = model_yukle(c, dev)
        s, t, b, bk = islahiye(m, satirlar, dev)
        ks, kt = kate_val(m, dev)
        T.kaydet(CIKTI / (Path(c).stem + ".npz"), [r["tile"] for r in satirlar], s, t, b, bk, ks, kt)
        j = int(np.flatnonzero(np.isclose(T.ESIKLER, 0.5))[0])
        d, _, _ = T.piksel_puan(s.sum(0), t.sum(0))
        kd = 2 * ks[1, j] / (ks[1, j] + kt[1] + ks[0, j])
        print("{}: Islahiye Dice@0.5 {:.4f} | KATE val Dice@0.5 {:.4f} | bina {}".format(Path(c).name, d[j], kd, len(b)),
              flush=True)


if __name__ == "__main__":
    main()
