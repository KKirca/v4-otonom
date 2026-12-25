"""KATE-CD'nin deprem oncesi karolarindan Kahramanmaras test sahasinin mozaigi ve "ayni cekim mi" olcumu.

Uretir: outputs/kate_once_mozaik.tif (EPSG:32637, 0,5 m, bos yer 0), outputs/kate_once_mozaik.png
Yazdirir: kapsama, gorunum benzerligi, golge yonu.
Kullanim (proje kokunden): LC_ALL=C python -m scripts.once_mozaik
Gerekir: opencv-python-headless, datasets. Girdi: data/kate_cd, docs/sizinti_kate.csv,
  inputs/kontrol/maras_*.tif (scripts.kontrol_sahasi). Model calistirmaz.

Karolar SIRA NUMARASIYLA degil, resim dosya adiyla (path) bulunur.

Golge yonu: golge maskesi, kirmizi cati maskesinin cevresinde her yonde kaydirilir; en cok ortustugu yon alinir.
Uydu egik baktigi icin catilar da kayar; bu yuzden olculen, catidan golgeye GORUNEN yondur (kuzeyden saat yonunde derece).
Ayni cekimin iki kopyasinda ayni cikmalidir. Mutlak deger katalogdan beklenenden ~15-20 derece sapabilir.
"""
import argparse
import csv

import cv2
import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import transform

PIKSEL, KARO, SAHA = 0.5, 512, 2000  # m, piksel, piksel (1000 m)
ACI = np.arange(0, 360, 2)
# (gunes yonu, gunes yuksekligi, uydu yonu, bakis egimi): opengeos/maxar-open-data katalogu; 28 Subat icin sahadaki egim gece raporundan
GORUNTU = {"2022-07-26": ("inputs/kontrol/maras_2022-07-26_10300100D797E100.tif", (130.7, 65.1, 144.2, 23.1)),
           "2023-02-28": ("inputs/kontrol/maras_2023-02-28_10300100E3154100.tif", (154.9, 41.6, 11.0, 33.3))}


def kate_oku(yol, bolum):
    from datasets import Image, load_from_disk
    ds = load_from_disk(yol)[bolum]
    return {c: {r["path"].replace(".png", ""): r["bytes"] for r in ds.cast_column(c, Image(decode=False))[c]}
            for c in ("pre_image", "post_image")}


def coz(b):
    return cv2.cvtColor(cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)


def mozaik(satirlar, oku, sol, ust, crs):
    """satirlar: docs/sizinti_kate.csv satirlari. Donus: {'pre_image': dizi, 'post_image': dizi}, dolu maskesi."""
    M = {c: np.zeros((SAHA, SAHA, 3), np.uint8) for c in ("pre_image", "post_image")}
    dolu = np.zeros((SAHA, SAHA), bool)
    yari = KARO * PIKSEL / 2
    X, Y = (np.array(q) for q in transform("EPSG:4326", crs, [float(l["merkez_boylam"]) for l in satirlar],
                                           [float(l["merkez_enlem"]) for l in satirlar]))
    X, Y = X - yari, Y + yari
    # Karolar 256 m'lik tek izgarada; listedeki merkezler birkac metre oynar. Ortak izgaraya oturtulur.
    kay = lambda q: float(np.angle(np.exp(2j * np.pi * q / 256).mean()) * 256 / (2 * np.pi))
    kx, ky = kay(X), kay(Y)
    X2, Y2 = np.round((X - kx) / 256) * 256 + kx, np.round((Y - ky) / 256) * 256 + ky
    print("izgaradan en buyuk sapma: {:.1f} m".format(max(np.abs(X - X2).max(), np.abs(Y - Y2).max())))
    for l, s, u in zip(satirlar, X2, Y2):
        c0, r0 = int(round((s - sol) / PIKSEL)), int(round((ust - u) / PIKSEL))
        rr, cc = slice(max(r0, 0), min(r0 + KARO, SAHA)), slice(max(c0, 0), min(c0 + KARO, SAHA))
        for c in M:
            M[c][rr, cc] = oku(l["bolum"], c, l["karo"])[rr.start - r0:rr.stop - r0, cc.start - c0:cc.stop - c0]
        dolu[rr, cc] = True
    return M, dolu


def maskeler(rgb, dolu):
    """Golge: en koyu %15 ve kirmizi/yesil degil. Cati: kirmizi cati ya da en parlak %15."""
    h, s, v = cv2.split(cv2.cvtColor(cv2.GaussianBlur(rgb, (0, 0), 1), cv2.COLOR_RGB2HSV))
    yesil = (h > 32) & (h < 90) & (s > 60)
    kirmizi = ((h < 10) | (h > 168)) & (s > 90) & (v > np.percentile(v[dolu], 35))
    golge = (v < np.percentile(v[dolu], 15)) & ~yesil & ~kirmizi & dolu
    return golge, kirmizi & dolu


def ayirt(m, dolu, pencere=61):
    """Maskeden yerel ortalamasini cikarir (30 m): mahalle duzeyindeki yogunluk farki yonu bozmasin."""
    m, d = m.astype(np.float32), dolu.astype(np.float32)
    k = (pencere, pencere)
    return (m - cv2.blur(m, k) / np.maximum(cv2.blur(d, k), 1e-3)) * d


def yon_egrileri(rgb, dolu, n=8, uzaklik=(6, 8, 10, 12)):
    """Parca basina egri: cati maskesi her yone kaydirildiginda golgeyle ortusme (180 yon)."""
    g, c = (ayirt(m, dolu) for m in maskeler(rgb, dolu))
    b, pay = SAHA // n, int(max(uzaklik) / PIKSEL) + 2
    V = np.zeros((n * n, len(ACI)))
    for q, a in enumerate(ACI):
        for m in uzaklik:
            dx, dy = int(round(m / PIKSEL * np.sin(np.radians(a)))), int(round(-m / PIKSEL * np.cos(np.radians(a))))
            ic = c[pay:SAHA - pay, pay:SAHA - pay] * g[pay + dy:SAHA - pay + dy, pay + dx:SAHA - pay + dx]
            tam = np.zeros_like(c)
            tam[pay:SAHA - pay, pay:SAHA - pay] = ic
            V[:, q] += tam.reshape(n, b, n, b).sum((1, 3)).ravel()
    return V


def yon(v):
    return float(np.degrees(np.angle((v * np.exp(1j * np.radians(ACI))).sum())) % 360)


def fark(a, b):
    return (a - b + 180) % 360 - 180


def golge_yonu(rgb, dolu, n=8, tekrar=2000):
    """Donus: (yon, alt, ust): catidan golgeye GORUNEN yon ve %95 araligi.

    Saha n x n parcaya bolunur; parcalar yeniden orneklenerek (bootstrap) aralik bulunur.
    """
    V = yon_egrileri(rgb, dolu, n)
    V = V[np.abs(V).sum(1) > 0]
    o = yon(V.sum(0))
    r = np.random.default_rng(0)
    d = [fark(yon(V[r.integers(len(V), size=len(V))].sum(0)), o) for _ in range(tekrar)]
    alt, ust = np.percentile(d, [2.5, 97.5])
    return o, float(alt), float(ust)


def beklenen_yon(gunes_yonu, gunes_yuk, uydu_yonu, egim):
    """Catidan golge ucuna gorunen yon. Golge gunesin tersine cot(yuk), cati uydunun tersine tan(egim) kadar kayar."""
    v = lambda aci, boy: boy * np.exp(1j * np.radians(aci))
    z = v(gunes_yonu + 180, 1 / np.tan(np.radians(gunes_yuk))) - v(uydu_yonu + 180, np.tan(np.radians(egim)))
    return float(np.degrees(np.angle(z)) % 360)


def benzerlik(a, b, dolu, kare=400, pay=24):
    """Karelerin medyan normalize korelasyonu, +-12 m kayma icinde en iyisi. Ayni cekim yuksek, baska cekim dusuk cikar."""
    f = lambda x: cv2.GaussianBlur(cv2.createCLAHE(3, (16, 16)).apply(cv2.cvtColor(x, cv2.COLOR_RGB2GRAY)), (0, 0), 1)
    A, B, out = f(a), f(b), []
    for r in range(0, SAHA - kare + 1, kare):
        for c in range(0, SAHA - kare + 1, kare):
            if dolu[r:r + kare, c:c + kare].mean() > 0.99:
                t = B[r + pay:r + kare - pay, c + pay:c + kare - pay]
                out.append(cv2.matchTemplate(A[r:r + kare, c:c + kare], t, cv2.TM_CCOEFF_NORMED).max())
    return float(np.median(out)), len(out)


def rapor(M, dolu, maxar, katalog):
    print("kapsama: %{:.1f}".format(100 * dolu.mean()))
    hep = {"KATE once": M["pre_image"], "KATE sonra": M["post_image"], **{"Maxar " + t: g for t, g in maxar.items()}}
    print("goruntu | gorunen golge yonu (%95 araligi) | katalogdan beklenen")
    for ad, g in hep.items():
        o, alt, ust = golge_yonu(g, dolu)
        k = katalog.get(ad.replace("Maxar ", ""))
        print("{} | {:.0f} ({:+.0f} / {:+.0f}) | {}".format(ad, o, alt, ust, "-" if k is None else round(beklenen_yon(*k))))
    adlar = list(hep)
    for i in range(len(adlar)):
        for j in range(i + 1, len(adlar)):
            print("benzerlik {} ~ {}: {:.2f} (n={})".format(adlar[i], adlar[j], *benzerlik(hep[adlar[i]], hep[adlar[j]], dolu)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kate", default="data/kate_cd")
    ap.add_argument("--liste", default="docs/sizinti_kate.csv")
    ap.add_argument("--cikti", default="outputs/kate_once_mozaik")
    a = ap.parse_args()
    satirlar = [l for l in csv.DictReader(open(a.liste)) if l["saha"] == "maras"]
    maxar, katalog = {}, {}
    for t, (yol, g) in GORUNTU.items():
        with rasterio.open(yol) as s:
            sol, ust, crs = s.bounds.left, s.bounds.top, s.crs
            maxar[t] = cv2.resize(np.ascontiguousarray(np.moveaxis(s.read([1, 2, 3]), 0, -1)), (SAHA, SAHA), interpolation=cv2.INTER_AREA)
            katalog[t] = g
    K = {b: kate_oku(a.kate, b) for b in {l["bolum"] for l in satirlar}}
    M, dolu = mozaik(satirlar, lambda b, c, ad: coz(K[b][c][ad]), sol, ust, crs)
    with rasterio.open(a.cikti + ".tif", "w", driver="GTiff", height=SAHA, width=SAHA, count=3, dtype="uint8", crs=crs,
                       transform=from_origin(sol, ust, PIKSEL, PIKSEL), nodata=0, compress="deflate") as d:
        d.write(np.moveaxis(M["pre_image"], -1, 0))
    cv2.imwrite(a.cikti + ".png", cv2.cvtColor(M["pre_image"], cv2.COLOR_RGB2BGR))
    rapor(M, dolu, maxar, katalog)


if __name__ == "__main__":
    main()
