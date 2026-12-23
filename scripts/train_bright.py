"""Adim 6b/6c (K-10): 3 kanal U-Net'i BRIGHT etiketleri + Maxar deprem sonrasi goruntuleriyle egitir.

train_ebd.py'den turetildi (o dosya degismedi). Farklar:
  - Yeni havuz: BRIGHT-Maxar sonra (Antakya, Osmaniye, Gaziantep). Etiket 3 = enkaz, 2 = kayipta yok sayilir.
  - Dice kaybi butun grup (batch) uzerinden; BCE yalniz gecerli piksellerde (dice_kaybi_grup, bce_gecerli).
  - Her 8'lik grupta en az 3 enkazli karo.
  - Model secimi: Islahiye Dice + KATE dogrulama Dice ortalamasi (en yuksek). EBD test ve Kahramanmaras secimde YOK.
  - Cokus alarmi: dogrulamada en buyuk olasilik art arda 3 epoch 0,05'in altindaysa egitim durur (cikis kodu 3).
  - Kilis havuzu kaldirildi; enkazsiz Maxar ornegi Gaziantep'ten (BRIGHT-Maxar havuzunun icinde) geliyor.
  - Piksel boyu karo basina: test Maxar 0,3052 m. Farki %10'dan buyuk karolar (yalniz Gaziantep, 0,35 m, %14,7)
    res/0,3052 kat buyutulur (446 px kirpma -> 512 px). Antakya, Osmaniye, Islahiye 0,3052 m: olcekleme yok.

Havuz agirliklari (K-10 baslangic): BRIGHT-Maxar sonra 0,45 | KATE sonra 0,25 | EBD sonra 0,10 |
  "once" goruntuleri toplam 0,20 (BRIGHT once, KATE once, EBD once esit pay).

Kullanim:
  LC_ALL=C python -m scripts.train_bright --seed 1 [--epochs 40] [--baslangic checkpoints/post_best.pth --lr 1e-5]
  Duman testi (model kaydedilmez): LC_ALL=C python -m scripts.train_bright --adim 20 --kaydetme
Cikti adi "bright_" ile baslamak zorunda (eski checkpoint'ler korunur).
"""
import argparse
import csv
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from dr.bright import etiket_ve_gecerli
from dr.unet import UNet
from scripts.train_ebd import artir, ebd_ids, ebd_yukle, kate_yukle

ROOT = Path(__file__).resolve().parents[1]
DIS = Path.home() / "dis_repolar" / "quake-damage-tr"
TEST_PIKSEL = 0.30517578125  # inputs/ Maxar test goruntulerinin piksel boyu (m)
EN_AZ_ENKAZLI = 3
COKUS_ESIK, COKUS_EPOCH = 0.05, 3


# ---------------------------------------------------------------- kayip
def dice_kaybi_grup(logits, y, gecerli, e=1.0):
    p = torch.sigmoid(logits) * gecerli
    y = y * gecerli
    kesisim = (p * y).sum()
    return 1 - (2 * kesisim + e) / (p.sum() + y.sum() + e)


def bce_gecerli(logits, y, gecerli):
    k = F.binary_cross_entropy_with_logits(logits, y, reduction="none")
    return (k * gecerli).sum() / gecerli.sum().clamp(min=1.0)


def toplam_kayip(logits, y, gecerli):
    return bce_gecerli(logits, y, gecerli) + dice_kaybi_grup(logits, y, gecerli)


# ---------------------------------------------------------------- veri
def karo_olcegi(res, test=TEST_PIKSEL, sinir=0.10):
    """Karonun test piksel boyuna getirilmesi icin buyutme orani; fark sinirin altindaysa 1."""
    r = float(res) / test
    return r if abs(r - 1) > sinir else 1.0


def bright_listeleri(karolar_csv):
    """karolar.csv (scripts.bright_hazirla) -> (egitim, dogrulama) satirlari.
    Yalniz Maxar goruntusu olan ve hizalamasi reddedilmemis karolar. Kahramanmaras hicbir listeye girmez."""
    with open(karolar_csv) as f:
        satirlar = list(csv.DictReader(f))
    uygun = [r for r in satirlar if r["post_var"] == "1" and r["hizalama"] not in ("rejected", "getirilmedi")]
    egitim = [r for r in uygun if r["rol"] == "egitim"]
    dogrulama = [r for r in uygun if r["rol"] == "dogrulama"]
    for r in egitim + dogrulama:
        if r["sehir"] == "Kahramanmaras" or r["rol"] == "test":
            raise RuntimeError("Kahramanmaras karosu egitim/dogrulama listesinde: " + r["tile"])
    return egitim, dogrulama


def bright_yukle(satirlar, dis=DIS):
    import rasterio
    post_dir = dis / "data/processed/turkey_optical/post-event-optical"
    X, PRE, Y, G = [], [], [], []
    olcek = np.array([karo_olcegi(r["res_x"]) for r in satirlar])
    for r in satirlar:
        with rasterio.open(post_dir / "{}_post_disaster.tif".format(r["tile"])) as s:
            post = np.moveaxis(s.read([1, 2, 3]), 0, -1)
        with rasterio.open(dis / "data/raw/bright/pre-event/{}_pre_disaster.tif".format(r["tile"])) as s:
            pre = np.moveaxis(s.read([1, 2, 3]), 0, -1)
        with rasterio.open(dis / "data/raw/bright/target/{}_building_damage.tif".format(r["tile"])) as s:
            y, g = etiket_ve_gecerli(s.read(1))
        g = g & (post.max(-1) > 0)  # Maxar'in kapsamadigi (nodata) pikseller de sayilmaz
        X.append(post); PRE.append(pre); Y.append(y); G.append(g.astype(np.uint8))
    return np.stack(X), np.stack(PRE), np.stack(Y), np.stack(G), olcek


class Havuz:
    """Bir veri havuzu. Karonun olcegi != 1 ise round(512/olcek) px kirpilir ve 512'ye buyutulur.
    olcek: tek sayi ya da karo basina dizi."""

    def __init__(self, ad, X, Y, G, agirlik, olcek=1.0):
        self.ad, self.X, self.Y, self.G, self.agirlik = ad, X, Y, G, agirlik
        self.olcek = np.broadcast_to(np.asarray(olcek, float), (len(X),))
        self.kirp = np.where(self.olcek != 1.0, np.round(512 / self.olcek), 512).astype(int)
        self.pozitif = np.flatnonzero(Y.reshape(len(Y), -1).max(1) > 0)

    def ornek(self, rnd, dev, pozitif=False):
        j = int(rnd.choice(self.pozitif)) if pozitif else int(rnd.integers(len(self.X)))
        H, W = self.X.shape[1:3]
        k = int(self.kirp[j])
        if pozitif:  # kirpma rastgele bir enkaz pikselini icersin
            rr, cc = np.nonzero(self.Y[j])
            i = int(rnd.integers(len(rr)))
            r0 = int(np.clip(rr[i] - rnd.integers(k), 0, H - k))
            c0 = int(np.clip(cc[i] - rnd.integers(k), 0, W - k))
        else:
            r0, c0 = int(rnd.integers(H - k + 1)), int(rnd.integers(W - k + 1))
        sl = (j, slice(r0, r0 + k), slice(c0, c0 + k))
        x = torch.from_numpy(np.ascontiguousarray(self.X[sl])).to(dev).permute(2, 0, 1)[None].float() / 255.0
        y = torch.from_numpy(np.ascontiguousarray(self.Y[sl])).to(dev)[None, None].float()
        g = torch.from_numpy(np.ascontiguousarray(self.G[sl])).to(dev)[None, None].float()
        if k != 512:
            x = F.interpolate(x, size=(512, 512), mode="bilinear", align_corners=False)
            y = F.interpolate(y, size=(512, 512), mode="nearest")
            g = F.interpolate(g, size=(512, 512), mode="nearest")
        return x, y, g


def grup_olustur(havuzlar, rnd, g_torch, dev, batch=8, en_az=EN_AZ_ENKAZLI, deneme=20):
    """En az `en_az` karosunda (artirmadan SONRA) enkaz pikseli olan bir grup. Donus: x, y, gecerli, enkazli_sayisi."""
    agirlik = np.array([h.agirlik for h in havuzlar], float)
    agirlik /= agirlik.sum()
    poz_h = [i for i, h in enumerate(havuzlar) if len(h.pozitif)]
    poz_w = agirlik[poz_h] / agirlik[poz_h].sum()
    for _ in range(deneme):
        secim = [(int(rnd.choice(poz_h, p=poz_w)), True) for _ in range(en_az)]
        secim += [(int(rnd.choice(len(havuzlar), p=agirlik)), False) for _ in range(batch - en_az)]
        parca = [havuzlar[h].ornek(rnd, dev, pozitif=p) for h, p in secim]
        x = torch.cat([p[0] for p in parca])
        yg = torch.cat([torch.cat([p[1], p[2]], 1) for p in parca])  # y ve gecerli ayni geometrik artirmayi gorsun
        x, yg = artir(x, yg, g_torch)
        y, g = (yg[:, :1] > 0.5).float(), (yg[:, 1:] > 0.5).float()
        n = int(((y * g).flatten(1).sum(1) > 0).sum())
        if n >= en_az:
            return x, y, g, n
    raise RuntimeError("{} denemede {} enkazli karo iceren grup kurulamadi".format(deneme, en_az))


# ---------------------------------------------------------------- dogrulama
def dogrula(model, X, Y, G, dev, boy=None, parca=4):
    """Global piksel Dice (esik 0,5, yalniz gecerli pikseller) ve en buyuk olasilik."""
    model.eval()
    tp = fp = fn = 0.0
    pmax = 0.0
    with torch.no_grad(), torch.autocast(dev, enabled=dev == "cuda"):
        for i in range(0, len(X), parca):
            x = torch.from_numpy(X[i:i + parca]).to(dev).permute(0, 3, 1, 2).float() / 255.0
            y = torch.from_numpy(Y[i:i + parca]).to(dev)[:, None].float()
            g = torch.from_numpy(G[i:i + parca]).to(dev)[:, None].float()
            if boy:
                x = F.interpolate(x, size=(boy, boy), mode="bilinear", align_corners=False)
                y = F.interpolate(y, size=(boy, boy), mode="nearest")
                g = F.interpolate(g, size=(boy, boy), mode="nearest")
            pr = torch.sigmoid(model(x).float())
            pmax = max(pmax, float((pr * g).max()))
            p = (pr > 0.5).float() * g
            yy = y * g
            tp += float((p * yy).sum()); fp += float((p * (1 - yy)).sum()); fn += float(((1 - p) * yy).sum())
    return 2 * tp / (2 * tp + fp + fn + 1e-6), pmax


# ---------------------------------------------------------------- ana
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--ornek", type=int, default=2000, help="epoch basina ornek")
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--sabir", type=int, default=10)
    ap.add_argument("--baslangic", default=None, help="ornegin checkpoints/post_best.pth (salt okunur)")
    ap.add_argument("--karolar", default=str(ROOT / "data/bright/karolar.csv"))
    ap.add_argument("--dis", default=str(DIS))
    ap.add_argument("--adim", type=int, default=None, help="duman testi: toplam en fazla N optimizasyon adimi")
    ap.add_argument("--kaydetme", action="store_true", help="modeli kaydetme (duman testi)")
    ap.add_argument("--etiket", default="", help="cikti/gunluk adina ek, ornegin deneme_sifir")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    ek = "_" + a.etiket if a.etiket else ""
    out = Path(a.out or ROOT / "checkpoints" / "bright_post{}_seed{}.pth".format(ek, a.seed))
    if not out.name.startswith("bright_"):
        raise SystemExit("Eski checkpoint'leri korumak icin cikti adi 'bright_' ile baslamali: " + out.name)
    if out.exists() and not a.kaydetme:
        raise SystemExit("Cikti zaten var, uzerine yazilmaz: {}".format(out))
    torch.manual_seed(a.seed)
    rnd = np.random.default_rng(a.seed)
    g_torch = torch.Generator().manual_seed(a.seed)
    dev = "cuda" if torch.cuda.is_available() else "cpu"

    t0 = time.time()
    egit_s, dogr_s = bright_listeleri(a.karolar)
    bx, bpre, by, bg, bolcek = bright_yukle(egit_s, Path(a.dis))
    ix, _, iy, ig, iolcek = bright_yukle(dogr_s, Path(a.dis))
    if np.any(iolcek != 1.0):
        raise SystemExit("Dogrulama karolarinda olcekleme gerekiyor; bu durum desteklenmiyor")
    kp, kpre, ky = kate_yukle("train")
    kvp, _, kvy = kate_yukle("validation")
    ep_, ey = ebd_yukle(ebd_ids("ebd_tr_egitim_karolar.txt"), "post")
    epre, _ = ebd_yukle(ebd_ids("ebd_tr_egitim_karolar.txt"), "pre")
    bir = np.ones_like
    sifir = np.zeros_like
    havuzlar = [
        Havuz("bright_maxar_post", bx, by, bg, 0.45, bolcek),
        Havuz("kate_post", kp, ky, bir(ky), 0.25),
        Havuz("ebd_post", ep_, ey, bir(ey), 0.10),
        Havuz("bright_pre", bpre, sifir(by), bir(by), 0.20 / 3, bolcek),
        Havuz("kate_pre", kpre, sifir(ky), bir(ky), 0.20 / 3),
        Havuz("ebd_pre", epre, sifir(ey), bir(ey), 0.20 / 3),
    ]
    sehirler = sorted({r["sehir"] for r in egit_s})
    print("BRIGHT egitim: {} karo ({}) | olceklenen karo {} (x{}) | dogrulama Islahiye: {} karo".format(
        len(egit_s), ", ".join(sehirler), int((bolcek != 1).sum()),
        ", ".join("{:.4f}".format(v) for v in sorted(set(bolcek[bolcek != 1]))) or "-", len(dogr_s)))
    for h in havuzlar:
        print("havuz {:18s} {:5d} karo | enkazli karo {:4d} | pozitif piksel %{:.3f} | agirlik {:.3f}".format(
            h.ad, len(h.X), len(h.pozitif), 100 * h.Y.mean(), h.agirlik))
    print("dogrulama: Islahiye {} | KATE val {} | yukleme {:.0f} sn".format(len(ix), len(kvp), time.time() - t0), flush=True)

    model = UNet(in_channels=3, out_channels=1).to(dev)
    if a.baslangic:
        model.load_state_dict(torch.load(ROOT / a.baslangic, map_location=dev, weights_only=True))
        print("baslangic agirliklari:", a.baslangic)
    opt = torch.optim.Adam(model.parameters(), lr=a.lr)
    scaler = torch.amp.GradScaler(enabled=dev == "cuda")

    log = ROOT / "logs" / "train_bright{}_seed{}{}.csv".format(ek, a.seed, "_duman" if a.kaydetme else "")
    log.parent.mkdir(exist_ok=True)
    out.parent.mkdir(exist_ok=True)
    en_iyi, bekle, cokus_sayac, adim = -1.0, 0, 0, 0
    adim_ep = a.ornek // a.batch
    epochs = a.epochs if a.adim is None else int(np.ceil(a.adim / adim_ep))
    durum = 0
    with open(log, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["epoch", "train_loss", "enkazli_ort", "islahiye_dice", "islahiye_pmax", "kate_val_dice",
                    "kate_val_pmax", "secim", "sure_s"])
        for ep in range(1, epochs + 1):
            t1 = time.time()
            model.train()
            top, n_enk, n_adim = 0.0, 0, 0
            for _ in range(adim_ep):
                if a.adim is not None and adim >= a.adim:
                    break
                x, y, g, n = grup_olustur(havuzlar, rnd, g_torch, dev, a.batch)
                with torch.autocast(dev, enabled=dev == "cuda"):
                    lo = model(x)
                loss = toplam_kayip(lo.float(), y, g)
                opt.zero_grad()
                scaler.scale(loss).backward()
                scaler.step(opt)
                scaler.update()
                top += loss.item(); n_enk += n; n_adim += 1; adim += 1
            idice, ipmax = dogrula(model, ix, iy, ig, dev)
            kdice, kpmax = dogrula(model, kvp, kvy, bir(kvy), dev)
            secim = (idice + kdice) / 2
            w.writerow([ep, top / max(n_adim, 1), n_enk / max(n_adim, 1), idice, ipmax, kdice, kpmax, secim,
                        round(time.time() - t1, 1)])
            f.flush()
            isaret = ""
            if secim > en_iyi:
                en_iyi, bekle = secim, 0
                if not a.kaydetme:
                    torch.save(model.state_dict(), out)
                    isaret = "  <- en iyi (kaydedildi)"
                else:
                    isaret = "  <- en iyi (kaydedilmedi, duman testi)"
            else:
                bekle += 1
            print("ep {:2d} | adim {:4d} | train {:.4f} | grup basina enkazli {:.2f} | Islahiye dice {:.4f} pmax {:.3f} | "
                  "KATE val dice {:.4f} pmax {:.3f} | secim {:.4f} | {:.0f} sn{}".format(
                      ep, adim, top / max(n_adim, 1), n_enk / max(n_adim, 1), idice, ipmax, kdice, kpmax, secim,
                      time.time() - t1, isaret), flush=True)
            cokus_sayac = cokus_sayac + 1 if max(ipmax, kpmax) < COKUS_ESIK else 0
            if cokus_sayac >= COKUS_EPOCH:
                print("COKUS ALARMI: dogrulamada en buyuk olasilik {} epoch ust uste {} altinda. Egitim durdu.".format(
                    COKUS_EPOCH, COKUS_ESIK), flush=True)
                durum = 3
                break
            if bekle >= a.sabir:
                print("Erken durma: {} epoch iyilesme yok".format(a.sabir))
                break
    print("Bitti | en iyi secim (Islahiye+KATE val)/2 = {:.4f} | {}".format(
        en_iyi, "model kaydedilmedi" if a.kaydetme else out), flush=True)
    return durum


if __name__ == "__main__":
    sys.exit(main())
