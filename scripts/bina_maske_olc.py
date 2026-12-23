"""Adim 6 bina maskesi olcumu (egitim yok): YALNIZ Islahiye.

Her karo icin 4 U-Net modelinin olasiligi hesaplanir, maskesiz / 4 gercek harita / BRIGHT (ust sinir) maskeleriyle
(pay 0, 3, 5 m) dr.teshis sayimlari cikarilir. Ayrica haritalarin BRIGHT ile ortusmesi ve kaymasi olculur.
Kahramanmaras, KATE test ve inputs/ KULLANILMAZ.
Kullanim: LC_ALL=C python -m scripts.bina_maske_olc
Cikti: outputs/bina_maske/olcum.npz, outputs/bina_maske/harita.npz
"""
import json
from pathlib import Path

import numpy as np
import rasterio
import torch

from dr import bina_maske as B
from dr import teshis as T
from scripts.teshis import DIS, model_yukle, olasilik, sahne_bilgisi

ROOT = Path(__file__).resolve().parents[1]
HARITA_DIR = ROOT / "data" / "bina_haritalari"
CIKTI = ROOT / "outputs" / "bina_maske"
MODELLER = ["post_best", "bright_post_seed1", "bright_post_uzun_seed2", "bright_post_seed3"]
HARITALAR = ["osm_20230205", "osm_20230220", "osm_bugun", "ms"]
PAYLAR = [0.0, 3.0, 5.0]
VARYANTLAR = ["maskesiz"] + ["{}_{:g}".format(h, p) for h in HARITALAR + ["bright"] for p in PAYLAR]


def main():
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    satirlar = T.islahiye_satirlari(ROOT / "data/bright/karolar.csv")
    bilgi = sahne_bilgisi(satirlar)
    haritalar = {h: B.harita_oku(HARITA_DIR / (h + ".geojson")) for h in HARITALAR}
    for h, g in haritalar.items():
        print(h, len(g), "poligon", flush=True)
    modeller = {m: model_yukle("checkpoints/{}.pth".format(m), dev) for m in MODELLER}
    M, V, E = len(MODELLER), len(VARYANTLAR), len(T.ESIKLER)
    sayim = np.zeros((M, V, len(satirlar), 4, E), np.int64)
    toplam = np.zeros((len(satirlar), 4), np.int64)
    bina_sabit, bina_p, bina_karo = [], [], []
    ortusme = {(h, p): [] for h in HARITALAR for p in (0.0, 3.0)}
    kimlik0, merkez_uzak, kaymalar = {h: [] for h in HARITALAR}, {h: [] for h in HARITALAR}, {h: [] for h in HARITALAR}
    harita_px = np.zeros((len(HARITALAR) + 1, 4), np.int64)  # haritanin kapladigi kapsanan piksel, etikete gore
    for i, r in enumerate(satirlar):
        post, _, etiket, kap = T.karo_yukle(r, DIS)
        with rasterio.open(DIS / "data/raw/bright/target/{}_building_damage.tif".format(r["tile"])) as s:
            tr, px = s.transform, abs(s.transform.a)
        mask = {"maskesiz": np.ones(etiket.shape, bool)}
        for h, g in haritalar.items():
            for p in PAYLAR:
                k = B.kimlik_raster(g, tr, etiket.shape, p)
                mask["{}_{:g}".format(h, p)] = k > 0
                if p in (0.0, 3.0):
                    o = B.bina_ortusme(etiket, kap, k > 0, k)
                    ortusme[(h, p)].append(o)
                if p == 0.0:
                    kimlik0[h].append(o[:, 6].copy())
                    # bina merkezi ile en cok ortusen poligonun merkezi arasi uzaklik (m)
                    d = np.full(len(o), np.nan)
                    for j in np.flatnonzero(o[:, 6] > 0):
                        x, y = tr * (o[j, 5] + 0.5, o[j, 4] + 0.5)
                        c = g.geometry.iloc[int(o[j, 6]) - 1].centroid
                        d[j] = np.hypot(c.x - x, c.y - y)
                    merkez_uzak[h].append(d)
                    ky = B.kayma(etiket, k > 0)
                    kaymalar[h].append((np.nan, np.nan) if ky is None else (ky[0] * px, ky[1] * px))
                    for l in range(4):
                        harita_px[HARITALAR.index(h), l] += ((k > 0) & kap & (etiket == l)).sum()
        for p in PAYLAR:
            mask["bright_{:g}".format(p)] = B.bright_maske(etiket, p, px)
        for l in range(4):
            harita_px[-1, l] += (mask["bright_0"] & kap & (etiket == l)).sum()
        b0 = None
        pk = np.zeros((M, V, 0))
        for mi, (mad, model) in enumerate(modeller.items()):
            prob = olasilik(model, post, dev)
            for vi, v in enumerate(VARYANTLAR):
                q = B.uygula(prob, mask[v])
                s_, t_ = T.karo_sayimlari(q, etiket, kap)
                sayim[mi, vi, i] = s_
                b = T.binalar(q, etiket, kap)
                if b0 is None:
                    b0 = b; pk = np.zeros((M, V, len(b)))
                pk[mi, vi] = b[:, 1]
        toplam[i] = t_
        bina_sabit.append(b0); bina_p.append(pk); bina_karo.append(np.full(len(b0), i))
        if i % 10 == 0:
            print("karo {}/{}".format(i + 1, len(satirlar)), flush=True)
    CIKTI.mkdir(parents=True, exist_ok=True)
    tiles = [r["tile"] for r in satirlar]
    np.savez_compressed(CIKTI / "olcum.npz", modeller=np.array(MODELLER), varyantlar=np.array(VARYANTLAR),
                        esikler=T.ESIKLER, tiles=np.array(tiles), sahne=np.array([bilgi[t][0] for t in tiles]),
                        sayim=sayim, toplam=toplam, bina=np.concatenate(bina_sabit),
                        bina_p=np.concatenate(bina_p, axis=2), bina_karo=np.concatenate(bina_karo))
    osm_kimlik = {h: np.array([str(x) for x in haritalar[h].get("osm", [""] * len(haritalar[h]))])
                  for h in HARITALAR}
    ek = {}
    for h in HARITALAR:
        ek["ort0_" + h] = np.concatenate(ortusme[(h, 0.0)]); ek["ort3_" + h] = np.concatenate(ortusme[(h, 3.0)])
        k = np.concatenate(kimlik0[h]).astype(int)
        ek["osmid_" + h] = np.where(k > 0, osm_kimlik[h][np.maximum(k - 1, 0)], "")
        ek["uzak_" + h] = np.concatenate(merkez_uzak[h]); ek["kayma_" + h] = np.array(kaymalar[h])
    np.savez_compressed(CIKTI / "harita.npz", haritalar=np.array(HARITALAR), harita_px=harita_px,
                        bina_karo=np.concatenate(bina_karo), **ek)
    print("yazildi:", CIKTI, flush=True)


if __name__ == "__main__":
    main()
