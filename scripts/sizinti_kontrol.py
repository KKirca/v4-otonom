"""KATE-CD karolari kontrol sahalarindan mi? SIFT ozellikleri + RANSAC (benzerlik donusumu).

Once:   python -m scripts.kontrol_sahasi        (inputs/kontrol/*.tif)
Sinama: python -m scripts.sizinti_kontrol sina  -> outputs/sizinti_sinama.csv
Kontrol: python -m scripts.sizinti_kontrol kate -> outputs/sizinti_sift.csv, outputs/sizinti_<saha>.png
Birlesik liste ve Kahramanmaras kutusu: scripts/sizinti_yogun.py

Gerekir: opencv-python-headless, datasets (disaster ortaminda yok). GPU varsa eslestirmede kullanilir.
Model calistirmaz. Bir eslesme "bulundu" sayilir: ayri noktalardan olusan RANSAC uyumlu nokta sayisi >= ESIK.
"""
import argparse
import csv
import glob
import os

import numpy as np

KARE = 512                  # KATE-CD karo boyu (piksel)
PIKSEL = 0.305              # Maxar ARD 'visual' piksel boyu (m)
ESIK = 8                    # 740 negatif parcada en buyuk deger 3 ('sina' ciktisi)
ORAN = 0.8                  # Lowe oran testi
OLCEK = (0.7, 2.2)          # karo pikseli / hedef pikseli: 0,2-0,67 m arasi karo pikseli
KONUM_M = 50.0              # sinamada kabul edilen merkez sapmasi (m)


# ---------------------------------------------------------------- ozellik ve eslestirme
def gri(rgb):
    import cv2
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY) if rgb.ndim == 3 else rgb
    return cv2.createCLAHE(clipLimit=3.0, tileGridSize=(max(1, g.shape[0] // 128), max(1, g.shape[1] // 128))).apply(g)


def ozellik(rgb, en_cok=0, kontrast=0.02):
    """(N x 2 konum, N x 128 RootSIFT, birim boy)."""
    import cv2
    kp, d = cv2.SIFT_create(nfeatures=en_cok, contrastThreshold=kontrast).detectAndCompute(gri(rgb), None)
    if d is None or len(kp) < 3:
        return np.zeros((0, 2), "float32"), np.zeros((0, 128), "float32")
    d = np.sqrt(d / (d.sum(1, keepdims=True) + 1e-9)).astype("float32")
    return np.array([k.pt for k in kp], "float32"), d


def iki_komsu(sorgu, hedef, parca=2048):
    """Her sorgu icin hedefteki en benzer iki tanimlayici: (indeks, uzaklik1, uzaklik2). Tam arama."""
    import torch
    cihaz = "cuda" if torch.cuda.is_available() else "cpu"
    tip = torch.float16 if cihaz == "cuda" else torch.float32
    H = torch.from_numpy(hedef).to(cihaz, tip).T
    ind, d1, d2 = [], [], []
    for i in range(0, len(sorgu), parca):
        s = torch.from_numpy(sorgu[i:i + parca]).to(cihaz, tip) @ H
        v, j = s.topk(2, dim=1)
        del s
        d = (2 - 2 * v.float()).clamp(min=0).sqrt()
        ind.append(j[:, 0].cpu().numpy())
        d1.append(d[:, 0].cpu().numpy())
        d2.append(d[:, 1].cpu().numpy())
    return np.concatenate(ind), np.concatenate(d1), np.concatenate(d2)


def ransac(p, q, hata=6.0):
    """p -> q benzerlik donusumu. Donus: (uyumlu ayri nokta sayisi, 2x3 matris | None).

    Ayni hedef noktasina yigilan sahte eslesmeler tek sayilir (her iki tarafta 3 piksellik hucre).
    """
    import cv2
    if len(p) < 4:
        return 0, None
    cv2.setRNGSeed(0)
    M, ic = cv2.estimateAffinePartial2D(p, q, method=cv2.RANSAC, ransacReprojThreshold=hata,
                                        maxIters=5000, confidence=0.999)
    if M is None:
        return 0, None
    olcek = float(np.hypot(M[0, 0], M[1, 0]))
    if not OLCEK[0] <= olcek <= OLCEK[1]:
        return 0, None
    ic = ic.ravel().astype(bool)
    n = min(len(np.unique(np.round(a[ic] / 3), axis=0)) for a in (p, q))
    return n, M


def eslestir(parcalar, hedef):
    """parcalar: [(konum, tanim)], hedef: (konum, tanim). Donus: [(uyumlu nokta, M)]."""
    boy = [len(x[0]) for x in parcalar]
    if sum(boy) == 0 or len(hedef[0]) < 2:
        return [(0, None)] * len(parcalar)
    ind, d1, d2 = iki_komsu(np.concatenate([x[1] for x in parcalar]), hedef[1])
    iyi = d1 < ORAN * d2
    out, b = [], 0
    for (konum, _), n in zip(parcalar, boy):
        s = iyi[b:b + n]
        out.append(ransac(konum[s], hedef[0][ind[b:b + n][s]]))
        b += n
    return out


def donusum_bilgisi(M):
    """(olcek, aci derece, karo merkezinin hedefteki pikseli)."""
    m = M @ np.array([KARE / 2, KARE / 2, 1.0])
    return float(np.hypot(M[0, 0], M[1, 0])), float(np.degrees(np.arctan2(M[1, 0], M[0, 0]))), (float(m[0]), float(m[1]))


# ---------------------------------------------------------------- kontrol kareleri ve sinama
def kareler(klasor="inputs/kontrol"):
    import rasterio
    out = {}
    for f in sorted(glob.glob(os.path.join(klasor, "*.tif"))):
        with rasterio.open(f) as r:
            out[os.path.basename(f)[:-4]] = np.moveaxis(r.read([1, 2, 3]), 0, -1)
    return out


def bozuk_parca(im, rnd):
    """Rastgele yer, olcek (0,3-0,5 m), aci (+-15), parlaklik, gurultu. Donus: (512x512 parca, gercek merkez)."""
    import cv2
    olcek, aci = rnd.uniform(1.0, 0.5 / PIKSEL), rnd.uniform(-15, 15)
    pay = KARE * olcek * 0.75
    x, y = rnd.uniform(pay, im.shape[1] - pay), rnd.uniform(pay, im.shape[0] - pay)
    c, s = np.cos(np.radians(aci)) * olcek, np.sin(np.radians(aci)) * olcek
    M = np.array([[c, -s, x - (c - s) * KARE / 2], [s, c, y - (s + c) * KARE / 2]])
    p = cv2.warpAffine(im, M, (KARE, KARE), flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP)
    p = 255 * (p / 255.0) ** rnd.uniform(0.7, 1.4) * rnd.uniform(0.7, 1.2) + rnd.normal(0, 4, p.shape)
    return np.clip(p, 0, 255).astype("uint8"), (x, y)


def sina(n=20):
    from concurrent.futures import ThreadPoolExecutor
    havuz = ThreadPoolExecutor(12)
    K = kareler()
    F = dict(zip(K, havuz.map(ozellik, K.values())))
    saha = lambda ad: ad.split("_")[0]
    satir = []

    def olc(sinama, kaynak, hedef, adet, tohum):
        rnd = np.random.default_rng([tohum, sum(map(ord, kaynak + hedef))])
        P = [bozuk_parca(K[kaynak], rnd) for _ in range(adet)]
        for i, ((_, (x, y)), (uyum, M)) in enumerate(zip(P, eslestir(list(havuz.map(lambda t: ozellik(t[0], 4000), P)), F[hedef]))):
            sapma = np.hypot(*(np.array(donusum_bilgisi(M)[2]) - (x, y))) * PIKSEL if M is not None else np.inf
            satir.append({"sinama": sinama, "kaynak": kaynak, "hedef": hedef, "parca": i, "uyumlu_nokta": uyum,
                          "sapma_m": round(float(sapma), 1), "bulundu": int(uyum >= ESIK),
                          "dogru_yer": int(saha(kaynak) == saha(hedef) and sapma <= KONUM_M)})

    maras = [a for a in K if saha(a) == "maras"]
    digerleri = [a for a in K if saha(a) != "maras"]
    for h in maras:
        olc("a_ayni_goruntu", h, h, n, 0)
    for s in ("maras", "adiyaman", "malatya"):
        for k in K:
            for h in K:
                if k != h and saha(k) == saha(h) == s:
                    olc("b_baska_tarih", k, h, n, 0)
    for h in maras:
        for i, k in enumerate(digerleri):
            olc("c_baska_sehir", k, h, 4 if i < 2 else 3, 0)      # hedef basina 20 parca
    for h in K:                                                    # esik secimi icin ayri tohum
        for k in K:
            if saha(k) != saha(h):
                olc("kalibrasyon_negatif", k, h, 10, 1)
    os.makedirs("outputs", exist_ok=True)
    with open("outputs/sizinti_sinama.csv", "w", newline="") as f:
        w = csv.DictWriter(f, satir[0].keys())
        w.writeheader()
        w.writerows(satir)
    neg = sorted(r["uyumlu_nokta"] for r in satir if r["sinama"] == "kalibrasyon_negatif")
    print("ESIK", ESIK, "| kalibrasyon: {} negatif, en buyuk uyumlu nokta {}, %99: {}".format(
        len(neg), neg[-1], neg[int(0.99 * len(neg))]))
    print("sinama,kaynak,hedef,parca,bulundu,bulundu_ve_dogru_yer,ortanca_uyumlu_nokta")
    grup = {}
    for r in satir:
        if r["sinama"] != "kalibrasyon_negatif":
            anahtar = (r["sinama"], r["kaynak"] if r["sinama"][0] != "c" else "diger sehirler", r["hedef"])
            grup.setdefault(anahtar, []).append(r)
    for k, v in grup.items():
        print(",".join(k), len(v), sum(r["bulundu"] for r in v), sum(r["bulundu"] and r["dogru_yer"] for r in v),
              int(np.median([r["uyumlu_nokta"] for r in v])), sep=",")


# ---------------------------------------------------------------- KATE-CD
def kate_karolari(yol="data/kate_cd"):
    """[(bolum, dosya adi, 'pre' | 'post', RGB dizi)]"""
    from datasets import Image, load_from_disk
    from PIL import Image as PIL
    import io
    out = []
    for bolum, ds in load_from_disk(yol).items():
        for c in ("pre_image", "post_image"):
            ds = ds.cast_column(c, Image(decode=False))
        for r in ds:
            for c in ("pre_image", "post_image"):
                im = PIL.open(io.BytesIO(r[c]["bytes"])).convert("RGB")
                out.append((bolum, r[c]["path"].replace(".png", ""), c.split("_")[0], np.array(im)))
    return out


def kate_ozellikleri():
    from concurrent.futures import ThreadPoolExecutor
    karolar = kate_karolari()
    with ThreadPoolExecutor(12) as h:
        return karolar, list(h.map(lambda k: ozellik(k[3], 4000), karolar))


def yan_yana(karo, hedef, M, uyum, yazi):
    """Karo | hedefin ayni yeri (karo koordinatina cevrilmis)."""
    import cv2
    h = cv2.warpAffine(hedef, M, (KARE, KARE), flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP)
    r = np.hstack([karo, np.full((KARE, 6, 3), 255, "uint8"), h])
    r = np.vstack([np.full((26, r.shape[1], 3), 255, "uint8"), r])
    cv2.putText(r, "{} | {} nokta".format(yazi, uyum), (4, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 0, 0), 1, cv2.LINE_AA)
    return r


ALAN = ["saha", "bolum", "karo", "karo_goruntusu", "hedef_kare", "uyumlu_nokta", "olcek", "aci_derece",
        "karo_piksel_m", "merkez_enlem", "merkez_boylam"]


def _satir(saha, karo, hedef_ad, uyum, M, transform, crs):
    from pyproj import Transformer
    olcek, aci, (px, py) = donusum_bilgisi(M)
    x, y = transform * (px, py)
    lon, lat = Transformer.from_crs(crs, "EPSG:4326", always_xy=True).transform(x, y)
    return dict(zip(ALAN, [saha, karo[0], karo[1], karo[2], hedef_ad, uyum, round(olcek, 3), round(aci, 2),
                           round(olcek * PIKSEL, 3), round(lat, 6), round(lon, 6)]))


def _ara_kayit(ad, hesapla, klasor="outputs/sizinti_ara"):
    """Kare basina sonucu saklar: yarida kesilirse biten kareler yeniden hesaplanmaz."""
    yol = os.path.join(klasor, ad + ".npz")
    if not os.path.exists(yol):
        sonuc = hesapla()
        os.makedirs(klasor, exist_ok=True)
        np.savez(yol, uyum=[n for n, _ in sonuc],
                 M=[np.full((2, 3), np.nan) if M is None else M for _, M in sonuc])
    z = np.load(yol)
    return [(int(n), None if np.isnan(M).any() else M) for n, M in zip(z["uyum"], z["M"])]


def kate(en_cok_resim=20):
    import rasterio
    from PIL import Image as PIL
    K = kareler()
    karolar, F = kate_ozellikleri()
    print("karo goruntusu:", len(karolar))
    satir, resim, hepsi = [], {}, []
    for ad, im in K.items():
        saha = ad.split("_")[0]
        with rasterio.open("inputs/kontrol/{}.tif".format(ad)) as r:
            T, crs = r.transform, r.crs
        sonuc = _ara_kayit(ad, lambda: eslestir(F, ozellik(im)))
        n = np.array([s[0] for s in sonuc])
        hepsi.append((ad, n))
        for i in np.argsort(-n):
            uyum, M = sonuc[i]
            if uyum >= ESIK:
                satir.append(_satir(saha, karolar[i], ad, uyum, M, T, crs))
            if M is not None and uyum >= 5:
                resim.setdefault(saha, []).append((uyum, i, ad, M))
        print("{}: esik ustu {} | en guclu 8: {}".format(ad, int((n >= ESIK).sum()), sorted(n.tolist())[::-1][:8]), flush=True)
    satir.sort(key=lambda r: (r["saha"], -r["uyumlu_nokta"]))
    with open("outputs/sizinti_sift.csv", "w", newline="") as f:
        w = csv.DictWriter(f, ALAN)
        w.writeheader()
        w.writerows(satir)
    for saha, liste in resim.items():
        gorulen, bloklar = set(), []
        for uyum, i, ad, M in sorted(liste, key=lambda t: -t[0]):
            if karolar[i][1] in gorulen or len(bloklar) == en_cok_resim:
                continue
            gorulen.add(karolar[i][1])
            bloklar.append(yan_yana(karolar[i][3], K[ad], M, uyum, "{} {} > {}".format(karolar[i][1], karolar[i][2], ad[:20])))
        while len(bloklar) % 4:
            bloklar.append(np.full_like(bloklar[0], 255))
        g = np.vstack([np.hstack(bloklar[i:i + 4]) for i in range(0, len(bloklar), 4)])
        PIL.fromarray(g).resize((g.shape[1] // 2, g.shape[0] // 2)).save("outputs/sizinti_{}.png".format(saha))
    ozetle(satir)


def ozetle(satir):
    print("saha,eslesen_karo,train,validation,test")
    for s in sorted({r["saha"] for r in satir}):
        k = {(r["bolum"], r["karo"]) for r in satir if r["saha"] == s}
        print(s, len(k), *(sum(b == x for b, _ in k) for x in ("train", "validation", "test")), sep=",")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("is_", metavar="is", choices=["sina", "kate"])
    {"sina": sina, "kate": kate}[ap.parse_args().is_]()
