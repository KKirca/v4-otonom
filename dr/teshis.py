"""Adim 6 teshis: ortak olcum (yalniz numpy/scipy/rasterio; torch ve onnxruntime ortamlarinda ayni kod).

Etiketler (BRIGHT): 0 bina disi, 1 saglam, 2 hasarli, 3 enkaz (yikilmis).
Piksel Dice: pozitif = 3, negatif = 0 ve 1, 2 sayilmaz (egitimdeki kayipla ayni); Maxar'in kapsamadigi pikseller
de sayilmaz. Tahmin "p > esik".
"""
import csv
from pathlib import Path

import numpy as np

ESIKLER = np.round(np.arange(0.10, 0.951, 0.05), 2)  # 0,10 ... 0,95 (18 esik)
ETIKETLER = 4  # 0 bina disi, 1 saglam, 2 hasarli, 3 enkaz
BINA_KAPSAMA = 0.5  # bina alaninin en az yarisi Maxar goruntusunde degilse bina olcume girmez


def islahiye_satirlari(karolar_csv):
    """scripts.train_bright.bright_listeleri ile ayni filtre, yalniz dogrulama (Islahiye) satirlari."""
    with open(karolar_csv) as f:
        satirlar = list(csv.DictReader(f))
    out = [r for r in satirlar if r["post_var"] == "1" and r["hizalama"] not in ("rejected", "getirilmedi")
           and r["rol"] == "dogrulama"]
    for r in out:
        if r["sehir"] != "Islahiye":
            raise RuntimeError("dogrulama listesinde Islahiye disi karo: " + r["tile"])
    return out


def karo_yukle(r, dis):
    """-> post (H,W,3 uint8, hizali Maxar), pre (H,W,3 uint8, BRIGHT optik), etiket (H,W uint8 0-3), kapsama (H,W bool)."""
    import rasterio
    with rasterio.open(dis / "data/processed/turkey_optical/post-event-optical/{}_post_disaster.tif".format(r["tile"])) as s:
        post = np.moveaxis(s.read([1, 2, 3]), 0, -1)
    with rasterio.open(dis / "data/raw/bright/pre-event/{}_pre_disaster.tif".format(r["tile"])) as s:
        pre = np.moveaxis(s.read([1, 2, 3]), 0, -1)
    with rasterio.open(dis / "data/raw/bright/target/{}_building_damage.tif".format(r["tile"])) as s:
        etiket = s.read(1).astype(np.uint8)
    return post, pre, etiket, post.max(-1) > 0


def karo_sayimlari(p, etiket, kapsama, esikler=ESIKLER):
    """-> (sayim[4, E]: etiket l ve p > esik olan kapsanan piksel sayisi, toplam[4]: etiket l olan kapsanan piksel)."""
    sayim = np.zeros((ETIKETLER, len(esikler)), np.int64)
    toplam = np.zeros(ETIKETLER, np.int64)
    for l in range(ETIKETLER):
        m = (etiket == l) & kapsama
        toplam[l] = m.sum()
        if toplam[l]:
            v = p[m]
            sayim[l] = [(v > e).sum() for e in esikler]
    return sayim, toplam


def binalar(p, etiket, kapsama):
    """Bina = etiket > 0 piksellerinin 4-komsu bilesenleri (dis projenin degerlendirmesiyle ayni).
    Sinif: bilesendeki 1-3 etiketlerinin cogunlugu. -> dizi [N, 4]: sinif (1-3), kapsanan piksellerde ort. p,
    kapsama orani, alan (piksel)."""
    from scipy import ndimage
    comp, n = ndimage.label(etiket > 0)
    if n == 0:
        return np.zeros((0, 4))
    idx = np.arange(1, n + 1)
    alan = ndimage.sum(np.ones_like(comp), comp, idx)
    kap = ndimage.sum(kapsama, comp, idx)
    psum = ndimage.sum(np.where(kapsama, p, 0.0), comp, idx)
    oy =np.stack([ndimage.sum(etiket == k, comp, idx) for k in (1, 2, 3)], 1)
    sinif = oy.argmax(1) + 1  # esitlikte kucuk sinif (dis projedeki bincount().argmax ile ayni)
    ort = np.where(kap > 0, psum / np.maximum(kap, 1), np.nan)
    return np.stack([sinif, ort, kap / alan, alan], 1)


def piksel_puan(sayim, toplam, maskeli=False):
    """sayim [.., 4, E], toplam [.., 4] (son eksenlerden once toplanmis olmali) -> dice, precision, recall [E].
    maskeli: tahmin BRIGHT bina sinirlariyla maskelenir, bina disi yanlis alarmlar duser (ust sinir)."""
    tp = sayim[3].astype(float)
    fp = sayim[1].astype(float) + (0 if maskeli else sayim[0])
    fn = toplam[3] - tp
    dice = 2 * tp / np.maximum(2 * tp + fp + fn, 1)
    prec = tp / np.maximum(tp + fp, 1)
    rec = tp / np.maximum(tp + fn, 1)
    return dice, prec, rec


def bina_puan(b, esikler=ESIKLER):
    """b: binalar() satirlari (kapsamasi yetersizler cikarilmis). Enkaz denilen = ort. p > esik.
    Pozitif sinif 3, negatif sinif 1; sinif 2 (hasarli) ayrica sayilir. -> dict of [E] diziler."""
    s, p = b[:, 0], b[:, 1]
    out = {k: [] for k in ("tp", "fp", "fn", "hasarli_enkaz", "precision", "recall", "f1")}
    for e in esikler:
        tp = int(((s == 3) & (p > e)).sum()); fp = int(((s == 1) & (p > e)).sum())
        fn = int(((s == 3) & ~(p > e)).sum()); h = int(((s == 2) & (p > e)).sum())
        pr = tp / max(tp + fp, 1); rc = tp / max(tp + fn, 1)
        for k, v in zip(out, (tp, fp, fn, h, pr, rc, 2 * pr * rc / max(pr + rc, 1e-12))):
            out[k].append(v)
    return {k: np.array(v) for k, v in out.items()}


def kaydet(yol, tiles, sayim, toplam, bina, bina_karo, kate_sayim=None, kate_toplam=None):
    yol = Path(yol); yol.parent.mkdir(parents=True, exist_ok=True)
    ek = {} if kate_sayim is None else dict(kate_sayim=kate_sayim, kate_toplam=kate_toplam)
    np.savez_compressed(yol, tiles=np.array(tiles), esikler=ESIKLER, sayim=sayim, toplam=toplam, bina=bina,
                        bina_karo=bina_karo, **ek)
