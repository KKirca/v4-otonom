"""KATE-CD karolarindan Islahiye'ye dusen var mi? (sizinti_yogun.py ve sizinti_kontrol.py yontemiyle)

Alan: quake-damage-tr deposundaki results/split/tiles.csv icinde Islahiye cekimlerine ait BRIGHT karolarinin sinir
kutusu + bir karo pay. Uc cekim de alanin tamamini kaplar. Yalniz bu pencere okunur.

Pencere: python -m scripts.sizinti_islahiye indir -> inputs/kontrol/islahiye/*.tif (git disi)
Sinama: python -m scripts.sizinti_islahiye sina   -> outputs/sizinti_islahiye_sinama.csv (yeri bilinen sahte karolar)
Arama:  python -m scripts.sizinti_islahiye ara    -> outputs/sizinti_islahiye_ham.npz (yogun esleme)
SIFT:   python -m scripts.sizinti_islahiye sift   -> outputs/sizinti_islahiye_sift.csv (ikinci yontem)
Liste:  python -m scripts.sizinti_islahiye liste  -> docs/sizinti_islahiye.csv
GPU gerekir. Model calistirmaz.
"""
import argparse
import csv
import os

import numpy as np

from scripts import sizinti_yogun as sy
from scripts.sizinti_kontrol import ESIK, KARE, donusum_bilgisi, eslestir, kate_karolari, ozellik

CEKIM = {"1040010082698700": "2023-02-07", "1050050044DE7E00": "2023-02-07", "1040010083278E00": "2023-02-13"}
KARO_CSV = os.path.expanduser("~/veri_kesif/bright/tiles.csv")
HAM = "outputs/sizinti_islahiye_ham.npz"
EPSG = 32637
KLASOR = "inputs/kontrol/islahiye"
ADIM = 0.30517578125   # Maxar ARD piksel boyu (m)


def alan(yol=KARO_CSV, pay=300.0):
    """BRIGHT Islahiye karolarinin sinir kutusu + pay (m): (bati, guney, dogu, kuzey) derece."""
    r = [r for r in csv.DictReader(open(yol)) if r["catalog_id"] in CEKIM]
    b, g, d, k = (f(float(q[a]) for q in r) for a, f in (("west", min), ("south", min), ("east", max), ("north", max)))
    en = pay / 111320.0
    boy = en / np.cos(np.radians((g + k) / 2))
    return b - boy, g - en, d + boy, k + en


def indir():
    """Uc cekimin alana dusen penceresi, tam cozunurlukte, inputs/kontrol/islahiye/<cekim>.tif (JPEG). Var olan yeniden okunmaz."""
    import geopandas as gpd
    import rasterio
    from concurrent.futures import ThreadPoolExecutor
    from rasterio.transform import from_origin
    from rasterio.windows import Window
    from shapely.geometry import box
    from scripts.kontrol_sahasi import URL
    gdf = gpd.read_file(URL)
    b = gpd.GeoSeries([box(*alan())], crs=4326).to_crs(EPSG).total_bounds
    os.makedirs(KLASOR, exist_ok=True)

    def bir(url, tx, ty, im):
        """Katalog karosunun kutuyla kesisimini bloklar halinde im'e yazar (izgaralar ayni CRS ve pikselde)."""
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY=4, GDAL_HTTP_RETRY_DELAY=3):
            with rasterio.open(url) as r:
                assert r.crs.to_epsg() == EPSG and abs(r.res[0] - ADIM) < 1e-9
                dx, dy = round((r.transform.c - tx) / ADIM), round((ty - r.transform.f) / ADIM)
                x0, x1 = max(0, dx), min(im.shape[1], dx + r.width)
                y0, y1 = max(0, dy), min(im.shape[0], dy + r.height)
                for y in range(y0, y1, 2048):
                    yy = min(y1, y + 2048)
                    a = np.moveaxis(r.read([1, 2, 3], window=Window(x0 - dx, y - dy, x1 - x0, yy - y)), 0, -1)
                    h = im[y:yy, x0:x1]
                    bos = ~h.any(-1)
                    h[bos] = a[bos]
        return url

    W, H = int((b[2] - b[0]) / ADIM), int((b[3] - b[1]) / ADIM)
    for c in CEKIM:
        yol = os.path.join(KLASOR, c + ".tif")
        if os.path.exists(yol):
            continue
        g = gdf[(gdf["catalog_id"] == c) & gdf.intersects(box(*alan()))]
        im = np.zeros((H, W, 3), "uint8")
        with ThreadPoolExecutor(4) as h:
            for u in h.map(lambda u: bir(u, b[0], b[3], im), g["visual"]):
                print(c, u[-60:], flush=True)
        with rasterio.open(yol + ".yarim", "w", driver="GTiff", width=W, height=H, count=3, dtype="uint8", crs=EPSG,
                           transform=from_origin(b[0], b[3], ADIM, ADIM), tiled=True, compress="JPEG",
                           photometric="YCBCR", JPEG_QUALITY=92) as f:
            f.write(np.moveaxis(im, -1, 0))
        os.replace(yol + ".yarim", yol)
        print(c, im.shape, "dolu %", round(100 * float(im[::8, ::8].any(-1).mean()), 1), flush=True)


def sahneler(kucult=4):
    """{cekim: (goruntu, sol ust x, y)}; piksel boyu ADIM * kucult (blok ortalamasi)."""
    import cv2
    import rasterio
    out = {}
    for c in CEKIM:
        with rasterio.open(os.path.join(KLASOR, c + ".tif")) as r:
            im = np.moveaxis(r.read(), 0, -1)
            x, y = r.transform.c, r.transform.f
        if kucult > 1:
            h, w = im.shape[0] // kucult, im.shape[1] // kucult
            im = cv2.resize(im[:h * kucult, :w * kucult], (w, h), interpolation=cv2.INTER_AREA)
        out[c] = (im, x, y)
    return out


def sahte_karolar(n):
    """Cekimlerden kesilip 0,5 m'ye getirilmis n karo ve gercek merkezleri: ([(cekim, ad, "post", goruntu)], [(x, y)])."""
    import cv2
    S = sahneler(2)
    p, b = ADIM * 2, int(round(KARE * sy.KATE_PIKSEL / (ADIM * 2)))
    rnd, karo, yer = np.random.default_rng(0), [], []
    for c, (im, x0, y0) in S.items():
        while sum(k[0] == c for k in karo) < n // 3:
            x, y = int(rnd.integers(0, im.shape[1] - b)), int(rnd.integers(0, im.shape[0] - b))
            q = im[y:y + b, x:x + b]
            if q.any(-1).mean() > 0.99:
                karo.append((c, "sahte_{}".format(len(karo)), "post", cv2.resize(q, (KARE, KARE), interpolation=cv2.INTER_CUBIC)))
                yer.append((x0 + (x + b / 2) * p, y0 - (y + b / 2) * p))
    return karo, yer


def sina(n=60):
    """Sahte karolar ayni cekimde ve oteki iki cekimde yogun yontemle aranir."""
    karo, yer = sahte_karolar(n)
    sy.kutu(resim=sahneler(), cekimler=list(CEKIM), cikti="outputs/sizinti_islahiye_sina_ham.npz", karo=karo)
    z = np.load("outputs/sizinti_islahiye_sina_ham.npz")
    satir = []
    for (c, ad, _, _), h, (x, y) in zip(karo, z["ham"], yer):
        for hedef in CEKIM:
            t = h[z["cekim"] == hedef]
            t = t[t[:, 0].argmax()]
            satir.append({"karo": ad, "kaynak": c, "hedef": hedef, "ayni_cekim": int(c == hedef), "z": round(float(t[0]), 1),
                          "sapma_m": round(float(np.hypot(t[1] - x, t[2] - y)), 1)})
    yaz("outputs/sizinti_islahiye_sinama.csv", satir)
    for a in (1, 0):
        v = [r for r in satir if r["ayni_cekim"] == a]
        iyi = [r for r in v if r["sapma_m"] < 40]
        print("ayni cekim" if a else "baska cekim", "| dogru yer", len(iyi), "/", len(v), "| dogru z ortanca, en kucuk",
              np.median([r["z"] for r in iyi]), min(r["z"] for r in iyi),
              "| yanlis z en buyuk", max([r["z"] for r in v if r["sapma_m"] >= 40], default=None))


def yaz(yol, satir):
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    with open(yol, "w", newline="") as f:
        w = csv.DictWriter(f, satir[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(satir)


def adaylar(yol=HAM):
    """Her karonun en iyi yeri: [{bolum, path, puan, uyusan_arama, x, y}], puana gore sirali."""
    z = np.load(yol)
    ad = {}
    for i, (k, b) in enumerate(zip(z["karo"], z["bolum"])):
        ad.setdefault((str(b), str(k)), []).append(i)
    out = []
    for (b, k), ix in ad.items():
        h = np.concatenate([z["ham"][i] for i in ix])
        kay = np.concatenate([np.char.add(z["cekim"].astype(str), "_" + str(z["tur"][i])) for i in ix])
        t = (sy.kumeler(h[:, 0], h[:, 1], h[:, 2], kay) or [(0.0, 0, 0.0, 0.0)])[0]
        out.append({"bolum": b, "path": k + ".png", "puan": t[0], "uyusan_arama": t[1], "x": t[2], "y": t[3]})
    return sorted(out, key=lambda r: -r["puan"])


def sift(boy=3280, ortusme=420, kucult=2, en_cok=1500, n_sahte=30):
    """0,61 m'lik 2000 m kareler. Sahte karolar da birlikte aranir: hizli ayarin bulma gucu ayni kosuda olculur."""
    from concurrent.futures import ThreadPoolExecutor
    p = ADIM * kucult
    sahte, yer_s = sahte_karolar(n_sahte)
    karolar = kate_karolari() + sahte
    gercek = {k[1]: y for k, y in zip(sahte, yer_s)}
    en = {}
    with ThreadPoolExecutor(8) as h:
        F = list(h.map(lambda k: ozellik(k[3], en_cok), karolar))
        for c, (im, x0, y0) in sahneler(kucult).items():
            H, W = im.shape[:2]
            yer = [(y, x) for y in range(0, H - ortusme, boy - ortusme) for x in range(0, W - ortusme, boy - ortusme)]
            for q, ((y, x), o) in enumerate(zip(yer, h.map(lambda t: ozellik(im[t[0]:t[0] + boy, t[1]:t[1] + boy]), yer))):
                for (b, k, tur, _), (n, M) in zip(karolar, eslestir(F, o)):
                    if M is not None and n > en.get((k, tur, c), {"uyumlu_nokta": 0})["uyumlu_nokta"]:
                        olcek, aci, (px, py) = donusum_bilgisi(M)
                        X, Y = x0 + (x + px) * p, y0 - (y + py) * p
                        en[(k, tur, c)] = {"bolum": b, "path": k + ".png", "goruntu": tur, "cekim": c, "uyumlu_nokta": n,
                                           "karo_piksel_m": round(olcek * p, 3), "aci_derece": round(aci, 1),
                                           "x": round(X, 1), "y": round(Y, 1), "sapma_m": round(float(np.hypot(
                                               X - gercek[k][0], Y - gercek[k][1])), 1) if k in gercek else ""}
                print(c, "kare", q + 1, "/", len(yer), flush=True)
    satir = sorted(en.values(), key=lambda r: -r["uyumlu_nokta"])
    yaz("outputs/sizinti_islahiye_sift.csv", satir)
    for ayni in (True, False):
        v = [r for r in satir if r["sapma_m"] != "" and (r["bolum"] == r["cekim"]) == ayni]
        print("sahte,", "ayni cekim" if ayni else "baska cekim", "| >= {} nokta ve dogru yer:".format(ESIK),
              sum(r["uyumlu_nokta"] >= ESIK and r["sapma_m"] < 40 for r in v), "/", n_sahte * (1 if ayni else 2))
    v = [r for r in satir if r["sapma_m"] == ""]
    print("KATE-CD, >= {} nokta:".format(ESIK), sum(r["uyumlu_nokta"] >= ESIK for r in v), "| en guclu:")
    for r in v[:8]:
        print(r)
    print("BITTI")


# En guclu 16 aday (puan >= 37,6) ve en zayif 6 karo yan yana cizilip bakildi: hicbiri ayni yer degil
BAKILAN = 37.5
GOZLE_AYNI_YER = set()


def liste():
    """486 karonun hepsi, tek satir: docs/sizinti_islahiye.csv. Eslesme karari gozle verilir."""
    nokta = {}
    for r in csv.DictReader(open("outputs/sizinti_islahiye_sift.csv")):
        nokta[r["path"]] = max(nokta.get(r["path"], 0), int(r["uyumlu_nokta"]))
    A = adaylar()
    zayif = {a["path"] for a in A[-6:]}
    satir = [{"path": a["path"], "bolum": a["bolum"], "yogun_puan": round(a["puan"], 1), "uyusan_arama": "{}/6".format(a["uyusan_arama"]),
              "sift_nokta": nokta.get(a["path"], 0),
              "gozle_bakildi": "evet" if a["puan"] >= BAKILAN or a["path"] in zayif or nokta.get(a["path"], 0) >= ESIK else "hayir",
              "islahiyede": "evet" if a["path"] in GOZLE_AYNI_YER else "hayir"} for a in A]
    yaz("docs/sizinti_islahiye.csv", satir)
    print("karo", len(satir), "| gozle bakilan", sum(r["gozle_bakildi"] == "evet" for r in satir),
          "| SIFT >= {}:".format(ESIK), [r["path"] for r in satir if r["sift_nokta"] >= ESIK],
          "| Islahiye'de", sum(r["islahiyede"] == "evet" for r in satir))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("is_", metavar="is", choices=["indir", "sina", "ara", "sift", "liste"])
    {"indir": indir, "sina": sina, "sift": sift, "liste": liste,
     "ara": lambda: sy.kutu(resim=sahneler(), cekimler=list(CEKIM), cikti=HAM, karo=kate_karolari())}[ap.parse_args().is_]()
