"""Adim 6: 3 kanal (sadece deprem sonrasi) U-Net'i KATE-CD + EBD + enkazsiz Maxar ile yeniden egitir.

Kullanim: LC_ALL=C python -m scripts.train_ebd --seed 1 [--epochs 40] [--out checkpoints/ebd_post_seed1.pth]
Eski checkpoint'lerin (post_best.pth, best_model.pth) uzerine YAZMAZ; adi "ebd_" ile baslamak zorunda.

Egitim verisi (her epoch 'ornek' kadar agirlikli rastgele ornek):
  KATE-CD train post   (etiket: KATE-CD ikili hasar etiketi)                      %30
  EBD post, egitim karolari (data/splits/ebd_tr_egitim_karolar.txt; etiket: sinif 3-4) %30
  Enkazsiz (etiket tamamen 0):
    EBD pre (egitim karolari)                                                     %15
    KATE-CD train pre                                                             %10
    Maxar Kilis deprem oncesi karolari (data/maxar_tiles/*_pre_*, 512 kirpma)       %15
Dogrulama: KATE-CD validation + EBD test karolari (post). Model secimi: iki dogrulama kaybinin ortalamasi.
Test sahasi (Kahramanmaras 36.92-36.94 E, 37.575-37.585 N) goruntuleri egitime GIRMEZ: Maxar karolari Kilis'ten.
"""
import argparse
import csv
import glob
import random
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

from dr.unet import UNet

ROOT = Path(__file__).resolve().parents[1]
EBD = ROOT / "data" / "ebd_turkey" / "EARTHQUAKE-TURKEY"
HASAR_SINIFLARI = (3, 4)  # xBD olcegi: 1 hasarsiz, 2 az, 3 buyuk, 4 yikilmis


def ebd_ids(ad):
    return [s.strip() for s in open(ROOT / "data" / "splits" / ad) if s.strip()]


def ebd_yukle(ids, tur):
    X, Y = [], []
    for i in ids:
        X.append(np.array(Image.open(EBD / "images" / "EARTHQUAKE-TURKEY_{}_{}_disaster.png".format(i, tur)).convert("RGB")))
        if tur == "post":
            m = np.array(Image.open(EBD / "masks" / "EARTHQUAKE-TURKEY_{}_post_disaster.png".format(i)))
            Y.append(np.isin(m, HASAR_SINIFLARI).astype(np.uint8))
        else:
            Y.append(np.zeros(X[-1].shape[:2], np.uint8))
    return np.stack(X), np.stack(Y)


def kate_yukle(split):
    from datasets import load_from_disk
    ds = load_from_disk(str(ROOT / "data" / "kate_cd"))[split]
    post = np.stack([np.array(s["post_image"]) for s in ds])
    pre = np.stack([np.array(s["pre_image"]) for s in ds])
    y = np.stack([(np.array(s["label"]) > 127).astype(np.uint8) for s in ds])
    return post, pre, y


def maxar_negatifler(rnd, kirpma_sayisi=2, boyut=512):
    X = []
    for f in sorted(glob.glob(str(ROOT / "data" / "maxar_tiles" / "*_pre_*.png"))):
        a = np.array(Image.open(f).convert("RGB"))
        for _ in range(kirpma_sayisi):
            r, c = rnd.randrange(0, a.shape[0] - boyut + 1), rnd.randrange(0, a.shape[1] - boyut + 1)
            X.append(a[r:r + boyut, c:c + boyut])
    X = np.stack(X)
    return X, np.zeros(X.shape[:3], np.uint8)


def artir(x, y, g):
    """GPU'da toplu veri artirma. x: B,3,H,W (0-1), y: B,1,H,W. g: torch.Generator (cpu)."""
    B = x.shape[0]
    out_x, out_y = [], []
    for i in range(B):
        xi, yi = x[i], y[i]
        if torch.rand(1, generator=g) < 0.5:
            xi, yi = xi.flip(-1), yi.flip(-1)
        if torch.rand(1, generator=g) < 0.5:
            xi, yi = xi.flip(-2), yi.flip(-2)
        k = int(torch.randint(0, 4, (1,), generator=g))
        xi, yi = torch.rot90(xi, k, (-2, -1)), torch.rot90(yi, k, (-2, -1))
        # olcek (GSD farki): 0.8-1.25 kat buyut/kucult, sonra 512'ye kirp/doldur
        s = float(torch.empty(1).uniform_(0.8, 1.25, generator=g))
        H = xi.shape[-1]
        n = int(round(H * s))
        if n != H:
            xi = F.interpolate(xi[None], size=(n, n), mode="bilinear", align_corners=False)[0]
            yi = F.interpolate(yi[None], size=(n, n), mode="nearest")[0]
            if n > H:
                r = int(torch.randint(0, n - H + 1, (1,), generator=g))
                c = int(torch.randint(0, n - H + 1, (1,), generator=g))
                xi, yi = xi[:, r:r + H, c:c + H], yi[:, r:r + H, c:c + H]
            else:
                p = H - n
                xi = F.pad(xi[None], (0, p, 0, p), mode="reflect")[0]
                yi = F.pad(yi, (0, p, 0, p))
        # renk: parlaklik, kontrast, doygunluk, kanal kaymasi (sensor/mevsim farki), gamma
        b = float(torch.empty(1).uniform_(-0.15, 0.15, generator=g))
        c_ = float(torch.empty(1).uniform_(0.75, 1.3, generator=g))
        sat = float(torch.empty(1).uniform_(0.6, 1.4, generator=g))
        kay = torch.empty(3, 1, 1).uniform_(-0.06, 0.06, generator=g).to(xi.device)
        gam = float(torch.empty(1).uniform_(0.7, 1.4, generator=g))
        gri = xi.mean(0, keepdim=True)
        xi = gri + (xi - gri) * sat
        xi = (xi - xi.mean()) * c_ + xi.mean() + b + kay
        xi = xi.clamp(1e-4, 1) ** gam
        if torch.rand(1, generator=g) < 0.3:  # bulaniklik (cozunurluk farki)
            xi = F.avg_pool2d(xi[None], 3, stride=1, padding=1, count_include_pad=False)[0]
        out_x.append(xi.clamp(0, 1))
        out_y.append(yi)
    return torch.stack(out_x), torch.stack(out_y)


def dice_kaybi(logits, y, e=1.0):
    p = torch.sigmoid(logits)
    inter = (p * y).sum((1, 2, 3))
    return 1 - ((2 * inter + e) / (p.sum((1, 2, 3)) + y.sum((1, 2, 3)) + e)).mean()


def tensor(X, Y, idx, device):
    x = torch.from_numpy(X[idx]).to(device).permute(0, 3, 1, 2).float() / 255.0
    y = torch.from_numpy(Y[idx]).to(device).unsqueeze(1).float()
    return x, y


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--ornek", type=int, default=2000, help="epoch basina ornek")
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--sabir", type=int, default=10)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    out = Path(a.out or ROOT / "checkpoints" / "ebd_post_seed{}.pth".format(a.seed))
    if not out.name.startswith("ebd_"):
        raise SystemExit("Eski checkpoint'leri korumak icin cikti adi 'ebd_' ile baslamali: " + out.name)
    random.seed(a.seed)
    np.random.seed(a.seed)
    torch.manual_seed(a.seed)
    rnd = random.Random(a.seed)
    g = torch.Generator().manual_seed(a.seed)
    dev = "cuda" if torch.cuda.is_available() else "cpu"

    t0 = time.time()
    kp, kpre, ky = kate_yukle("train")
    ep_, ey = ebd_yukle(ebd_ids("ebd_tr_egitim_karolar.txt"), "post")
    epre, epy = ebd_yukle(ebd_ids("ebd_tr_egitim_karolar.txt"), "pre")
    mx, my = maxar_negatifler(rnd)
    kvp, _, kvy = kate_yukle("validation")
    evp, evy = ebd_yukle(ebd_ids("ebd_tr_test_karolar.txt"), "post")
    havuzlar = [("kate_post", kp, ky, 0.30), ("ebd_post", ep_, ey, 0.30), ("ebd_pre", epre, epy, 0.15),
                ("kate_pre", kpre, np.zeros_like(ky), 0.10), ("maxar_pre_kilis", mx, my, 0.15)]
    for ad, X, Y, w in havuzlar:
        print("havuz {:16s} {:5d} ornek | pozitif piksel %{:.3f} | agirlik {}".format(ad, len(X), 100 * Y.mean(), w))
    print("dogrulama: KATE val {} | EBD test {} | yukleme {:.0f} sn".format(len(kvp), len(evp), time.time() - t0), flush=True)

    model = UNet(in_channels=3, out_channels=1).to(dev)
    opt = torch.optim.Adam(model.parameters(), lr=a.lr)
    scaler = torch.amp.GradScaler(enabled=dev == "cuda")
    bce = torch.nn.BCEWithLogitsLoss()

    def dogrula(X, Y):
        model.eval()
        kayip, tp, fp, fn = 0.0, 0.0, 0.0, 0.0
        with torch.no_grad(), torch.autocast(dev, enabled=dev == "cuda"):
            for i in range(0, len(X), 8):
                x, y = tensor(X, Y, np.arange(i, min(i + 8, len(X))), dev)
                lo = model(x).float()
                kayip += (bce(lo, y) + dice_kaybi(lo, y)).item() * len(x)
                p = (torch.sigmoid(lo) > 0.5).float()
                tp += (p * y).sum().item()
                fp += (p * (1 - y)).sum().item()
                fn += ((1 - p) * y).sum().item()
        return kayip / len(X), 2 * tp / (2 * tp + fp + fn + 1e-6)

    log = ROOT / "logs" / "train_ebd_seed{}.csv".format(a.seed)
    log.parent.mkdir(exist_ok=True)
    out.parent.mkdir(exist_ok=True)
    agirlik = np.array([w for *_, w in havuzlar])
    en_iyi, bekle = float("inf"), 0
    with open(log, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["epoch", "train_loss", "kate_val_loss", "kate_val_dice", "ebd_val_loss", "ebd_val_dice", "sure_s"])
        for ep in range(1, a.epochs + 1):
            t1 = time.time()
            model.train()
            secim = np.random.choice(len(havuzlar), size=a.ornek, p=agirlik)
            top = 0.0
            for i in range(0, a.ornek, a.batch):
                xs, ys = [], []
                for h in secim[i:i + a.batch]:
                    _, X, Y, _ = havuzlar[h]
                    j = np.random.randint(len(X))
                    x, y = tensor(X, Y, [j], dev)
                    xs.append(x)
                    ys.append(y)
                x, y = artir(torch.cat(xs), torch.cat(ys), g)
                with torch.autocast(dev, enabled=dev == "cuda"):
                    lo = model(x)
                loss = bce(lo.float(), y) + dice_kaybi(lo.float(), y)
                opt.zero_grad()
                scaler.scale(loss).backward()
                scaler.step(opt)
                scaler.update()
                top += loss.item() * len(x)
            kl, kd = dogrula(kvp, kvy)
            el, ed = dogrula(evp, evy)
            secim_kaybi = (kl + el) / 2
            w.writerow([ep, top / a.ornek, kl, kd, el, ed, round(time.time() - t1, 1)])
            f.flush()
            isaret = ""
            if secim_kaybi < en_iyi:
                en_iyi, bekle = secim_kaybi, 0
                torch.save(model.state_dict(), out)
                isaret = "  <- en iyi"
            else:
                bekle += 1
            print("ep {:2d} | train {:.4f} | KATE val {:.4f} dice {:.3f} | EBD val {:.4f} dice {:.3f} | {:.0f} sn{}".format(
                ep, top / a.ornek, kl, kd, el, ed, time.time() - t1, isaret), flush=True)
            if bekle >= a.sabir:
                print("Erken durma: {} epoch iyilesme yok".format(a.sabir))
                break
    print("Kaydedildi:", out, "| en iyi secim kaybi {:.4f}".format(en_iyi))


if __name__ == "__main__":
    main()
