"""Adim 6: hotosm_hazirla olcumunden kullanilabilir karolari secer (model calistirmaz).

Kurallar: cekim acisi < 30 derece (11 Subat, 30 derece: poligonlar gozle ve olcumle 5-6 m kayik, kullanilmaz);
hucre basina en dik cekim; bina haritasi kaymasi cekimin ortancasindan <= 3 m sapmali ve tepe z >= 4, yoksa karo atilir;
bulut pikselleri (+10 m) bilinmiyor (255) yapilir; enkazinin yarisindan cogu bulutta kalan poligon sayilmaz.
Bulut golgesi yuzunden karanlik karolar tek carpanla aydinlatilir (bulutsuz piksellerin %99,5'i 235 olur).
Kullanim: LC_ALL=C python -m scripts.hotosm_sec  -> data/hotosm/{karolar.csv, secilen/*.npz}, outputs/hotosm_kontrol.png/.jpg
"""
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data/hotosm"
PX, AZAMI_ACI, SAPMA_M, EN_AZ_Z = 0.305, 30.0, 3.0, 4.0


def bulut(x):
    """Genis, parlak, renksiz ve dokusuz alan (kucuk beyaz catilar 12 m'lik acma ile elenir), 10 m genisletilmis."""
    y = cv2.GaussianBlur(x, (0, 0), 6)
    h = cv2.cvtColor(y, cv2.COLOR_RGB2HSV)
    g = cv2.cvtColor(x, cv2.COLOR_RGB2GRAY).astype(np.float32)
    doku = cv2.blur(np.abs(g - cv2.GaussianBlur(g, (0, 0), 3)), (31, 31))
    m = ((h[..., 2] > 75) & (h[..., 1] < 45) & (doku < 5)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (81, 81)))
    return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (67, 67))) > 0


def aydinlat(x, gecerli):
    p = np.percentile(x[gecerli].max(-1), 99.5) if gecerli.any() else 235
    k = float(np.clip(235 / max(p, 1), 1, 4))
    return np.clip(x.astype(np.float32) * k, 0, 255).astype(np.uint8), k


def sec(d):
    """Olcum tablosu -> hucre basina en dik, guvenilir cekim."""
    d = d[(d.aci < AZAMI_ACI) & (d.dolu > 0.95)].copy()
    for c in ("bina_dy", "bina_dx"):
        d["o" + c] = d.groupby("catalog_id")[c].transform("median")
    d["sapma_m"] = np.hypot(d.bina_dy - d.obina_dy, d.bina_dx - d.obina_dx) * PX
    d["guvenilir"] = (d.sapma_m <= SAPMA_M) & (d.bina_z >= EN_AZ_Z)
    d["hucre"] = d.karo.str.split("_").str[1:3].str.join("_")
    return d, d[d.guvenilir].sort_values("aci").groupby("hucre").head(1)


def main():
    olc = pd.read_csv(D / "olcum.csv")
    d, s = sec(olc)
    (D / "secilen").mkdir(exist_ok=True)
    out, resim = [], []
    for r in s.itertuples():
        z = np.load(D / "karo" / (r.karo + ".npz"))
        x, e, b = z["x"], z["etiket"].copy(), z["bina"].copy()
        bl = bulut(x) | (x.max(-1) == 0)
        n, comp = cv2.connectedComponents((e == 1).astype(np.uint8), connectivity=4)
        say = sum(1 for i in range(1, n) if (comp == i).sum() * PX ** 2 >= 20 and bl[comp == i].mean() < 0.5)
        e[bl] = 255; b[bl] = 0
        x2, k = aydinlat(x, ~bl)
        if bl.mean() > 0.7 or not (e != 255).any():
            continue
        np.savez_compressed(D / "secilen" / (r.karo + ".npz"), x=x2, etiket=e, bina=b)
        bn = cv2.connectedComponents(b, connectivity=4)[0] - 1
        out.append(dict(karo=r.karo, sehir=r.sehir, catalog_id=r.catalog_id, tarih=r.tarih, aci=r.aci, gsd=r.gsd, yikik=say,
                        isaretsiz_bina=bn, bulut=round(float(bl.mean()), 3), carpan=round(k, 2), sapma_m=round(r.sapma_m, 2),
                        zemin_orani=round(float((e == 0).mean()), 3)))
        resim.append((say, r.karo, x2, e, b, bl))
    k = pd.DataFrame(out); k.to_csv(D / "karolar.csv", index=False)
    print("acisi uygun karo-cekim {}, guvenilir {}, atilan {}".format(len(d), int(d.guvenilir.sum()), int((~d.guvenilir).sum())))
    print("secilen {} karo | yikik {} | isaretsiz bina {}".format(len(k), k.yikik.sum(), k.isaretsiz_bina.sum()))
    print(k.groupby("catalog_id").agg(karo=("karo", "size"), yikik=("yikik", "sum"), carpan=("carpan", "median"), bulut=("bulut", "mean")))
    resim.sort(key=lambda t: -t[0])
    P = []
    for say, ad, x, e, b, bl in [resim[i] for i in (0, 3, 8, 14)]:
        x = x.copy()
        for m, c, w in (((e == 0), (0, 200, 0), 1), (b, (0, 255, 255), 1), ((e == 1), (255, 0, 0), 2), (bl, (255, 0, 255), 3)):
            kk, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); cv2.drawContours(x, kk, -1, c, w)
        cv2.putText(x, ad, (10, 30), 0, 0.8, (255, 255, 0), 2); P.append(x)
    R = cv2.cvtColor(np.vstack([np.hstack(P[:2]), np.hstack(P[2:])]), cv2.COLOR_RGB2BGR)
    cv2.imwrite(str(ROOT / "outputs/hotosm_kontrol.png"), R); cv2.imwrite(str(ROOT / "outputs/hotosm_kontrol.jpg"), R, [1, 85])


if __name__ == "__main__":
    main()
