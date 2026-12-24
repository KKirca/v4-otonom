"""Adim 6 son olcumu (K-17): Microsoft binalarindan kacina "enkaz" deniyor?

Kural: esik 0,5, pay 3 m. Bir bina, haritadaki poligonu + 3 m payin icindeki ORTALAMA olasilik > 0,5 ise sayilir.
Iki tarih karsilastirilirken yalniz iki goruntude de tamami kaplanan ayni binalar sayilir (ortak alan). Harita her goruntuye docs/son_olcum_kayma.json
icindeki kaymayla oturtulur (scripts.kayma_olc; model calistirilmadan once olculdu).
Tohum gecer: (a) Kahramanmaras N(2022-07-26) <= 0,5 x N(2023-02-11) ve N(2023-02-11) >= 10;
(b) Adiyaman 2023-01-18'de tamami gorunen binalarin en cok %2'si isaretli. Adim 6: uc tohum da gecerse biter.

  LC_ALL=C python -m scripts.son_olcum prova               # yalniz Islahiye (BRIGHT etiketiyle)
  LC_ALL=C python -m scripts.son_olcum son --onay K-17     # Kahramanmaras + Adiyaman + yalniz raporlananlar; BIR KEZ
Cikti: logs/son_olcum_prova.md, logs/son_olcum.md (var olan son olcum dosyasinin uzerine yazilmaz),
outputs/son_olcum/binalar.npz (bina bina ortalama olasilik; resim icin, git disi)
"""
import argparse
import json
import sys
from pathlib import Path

import pyproj  # noqa: F401  geopandas'tan once: `temiz` ortaminda libcrypto surumu cakismasin
import numpy as np

from dr import bina_maske as B
from dr import teshis as T

ROOT = Path(__file__).resolve().parents[1]
PIKSEL, ESIK, PAY_M, ORAN, EN_AZ, ONAY = 0.305, 0.5, 3.0, 0.5, 10, "K-17"
YUZDE = 2  # Adiyaman 2023-01-18: isaretli bina en cok %2
KARO, BINDIRME, BOS_PX = 1024, 128, 500
TOHUMLAR = ("temiz_seed1", "temiz_seed2", "temiz_seed3")
KAYMA = ROOT / "docs/son_olcum_kayma.json"
BINALAR = ROOT / "outputs/son_olcum/binalar.npz"
K = "inputs/kontrol/"
GORUNTU = {  # ad -> dosya
    "maras_2022-07-26": K + "maras_2022-07-26_10300100D797E100.tif",
    "maras_2023-02-11": K + "maras_2023-02-11_10300100E19A4400.tif",
    "maras_2023-02-28": K + "maras_2023-02-28_10300100E3154100.tif",
    "maras_kate_once": "outputs/kate_once_mozaik.tif",
    "adiyaman_2023-01-18": K + "adiyaman_2023-01-18_10300500D8F90C00.tif",
    "adiyaman_2023-02-08": K + "adiyaman_2023-02-08_10300500D9F8CC00.tif"}
# (saha, ad, once, enkazli, karara girer mi)
CIFTLER = [("maras", "Kahramanmaras", "maras_2022-07-26", "maras_2023-02-11", True),
           ("adiyaman", "Adiyaman", "adiyaman_2023-01-18", "adiyaman_2023-02-08", False),
           ("maras", "KATE once mozaigi ~ 11 Subat", "maras_kate_once", "maras_2023-02-11", False),
           ("maras", "2022-07-26 ~ 28 Subat", "maras_2022-07-26", "maras_2023-02-28", False)]


# ---------------------------------------------------------------- kural
def onay_denetle(onay):
    """Kahramanmaras ve Adiyaman yalniz onaylanmis kuralla olculur (K-14)."""
    if onay != ONAY:
        raise SystemExit("REDDEDILDI: Kahramanmaras ve Adiyaman bir kez olculur; K-17 onaylandiktan sonra --onay K-17 ile calistirin.")


def maras_gecer(n_once, n_enkazli):
    return n_enkazli >= EN_AZ and n_once <= ORAN * n_enkazli


def adiyaman_gecer(isaretli, gorunen):
    return gorunen > 0 and 100 * isaretli <= YUZDE * gorunen


def tohum_gecer(maras, adiyaman):
    """maras: (N once, N enkazli); adiyaman: (isaretli, tamami gorunen bina), yalniz 2023-01-18."""
    return maras_gecer(*maras) and adiyaman_gecer(*adiyaman)


def adim6_biter(tohumlar):
    return len(tohumlar) == 3 and all(tohum_gecer(*s) for s in tohumlar)


# ---------------------------------------------------------------- goruntu ve binalar
def kapsama(rgb):
    """Goruntu olan yer. Tek tuk siyah (golge) pikseller bos sayilmaz; bosluk = en az BOS_PX'lik siyah bolge."""
    from scipy import ndimage
    e, n = ndimage.label(rgb.max(-1) == 0)
    if n == 0:
        return np.ones(rgb.shape[:2], bool)
    buyuk = np.bincount(e.ravel()) >= BOS_PX
    buyuk[0] = False
    return ~buyuk[e]


def goruntu_oku(yol):
    """-> rgb, transform, kapsama; piksel boyu PIKSEL'e getirilir (0,1 mm'den yakinsa dokunulmaz)."""
    import rasterio
    from rasterio.enums import Resampling
    with rasterio.open(yol) as s:
        if s.crs is None or not s.crs.is_projected:
            raise ValueError("metre birimli projeksiyon gerekir: {}".format(yol))
        x, tr, crs = np.ascontiguousarray(np.moveaxis(s.read([1, 2, 3]), 0, -1)), s.transform, s.crs
        olcek = tr.a / PIKSEL, -tr.e / PIKSEL
        if max(abs(tr.a - PIKSEL), abs(-tr.e - PIKSEL)) > 1e-4:
            h, w = int(round(s.height * olcek[1])), int(round(s.width * olcek[0]))
            r = Resampling.bilinear if min(olcek) > 1 else Resampling.average
            kap = kapsama(x)
            x = np.ascontiguousarray(np.moveaxis(s.read([1, 2, 3], out_shape=(3, h, w), resampling=r), 0, -1))
            import cv2
            kap = cv2.resize(kap.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST) > 0
            tr = tr * tr.scale(s.width / w, s.height / h)
            return x, tr, kap, crs
    return x, tr, kapsama(x), crs


def kaydir(harita, dy, dx):
    """Haritayi goruntuye oturtur: dy > 0 guneye, dx > 0 doguya (metre). Sira (bina kimligi) degismez."""
    g = harita.copy()
    g["geometry"] = g.geometry.translate(xoff=dx, yoff=-dy)
    return g


def bina_kimlik(harita, tr, shape, pay_m=PAY_M):
    """Pikselin bina numarasi (indeks + 1). Pay komsu binanin icine tasmaz: once poligonlar, sonra paylar."""
    ic = B.kimlik_raster(harita, tr, shape, 0.0)
    return np.where(ic > 0, ic, B.kimlik_raster(harita, tr, shape, pay_m)) if pay_m > 0 else ic


def bina_ortalama(p, kap, harita, tr, pay_m=PAY_M):
    """-> (ortalama olasilik [N], tamami kaplanan mi [N]); N = haritadaki bina sayisi, sira haritanin sirasi."""
    from shapely.geometry import box
    k, n = bina_kimlik(harita, tr, p.shape, pay_m).ravel(), len(harita)
    alan = np.bincount(k, minlength=n + 1)[1:]
    ort = np.bincount(k, weights=p.ravel().astype(float), minlength=n + 1)[1:] / np.maximum(alan, 1)
    bos = np.bincount(k, weights=(~kap).ravel().astype(float), minlength=n + 1)[1:]
    h, w = p.shape
    x0, y1 = tr * (0, 0); x1, y0 = tr * (w, h)
    icinde = harita.geometry.buffer(pay_m).within(box(x0, y0, x1, y1)).to_numpy()
    return ort, (alan > 0) & (bos == 0) & icinde


def ortak_say(a, b, esik=ESIK):
    """a, b: bina_ortalama ciktilari (ayni harita). -> (N a, N b, ortak bina sayisi)."""
    if len(a[0]) != len(b[0]):
        raise ValueError("iki goruntu ayni bina haritasiyla olculmeli")
    o = a[1] & b[1]
    return int((a[0][o] > esik).sum()), int((b[0][o] > esik).sum()), int(o.sum())


def tek_say(a, esik=ESIK):
    """Tek goruntu: (isaretli, tamami gorunen bina)."""
    return int((a[0][a[1]] > esik).sum()), int(a[1].sum())


# ---------------------------------------------------------------- model
def model_yukle(ad):
    import torch
    from dr.temiz_model import yukle
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    m = yukle(ROOT / "checkpoints" / (ad + ".pth"), dev)
    from scripts.teshis import olasilik
    return lambda x: olasilik(m, x, dev)


def tahmin_et(f, rgb):
    """Buyuk goruntu: 1024 px karolar, 128 px bindirme, ortusen yerde ortalama."""
    from dr.infer import tile_starts
    H, W = rgb.shape[:2]
    x = np.pad(rgb, ((0, max(KARO - H, 0)), (0, max(KARO - W, 0)), (0, 0)))
    top, say = np.zeros(x.shape[:2], np.float32), np.zeros(x.shape[:2], np.float32)
    for r in tile_starts(x.shape[0], KARO, KARO - BINDIRME):
        for c in tile_starts(x.shape[1], KARO, KARO - BINDIRME):
            k = np.s_[r:r + KARO, c:c + KARO]
            top[k] += f(np.ascontiguousarray(x[k])); say[k] += 1
    return (top / say)[:H, :W]


def harita(saha):
    return B.harita_oku(ROOT / "data/bina_haritalari" / ("ms.geojson" if saha == "islahiye" else "ms_{}.geojson".format(saha)))


def kaymalar():
    return json.loads(KAYMA.read_text())


# ---------------------------------------------------------------- BRIGHT karolari (Islahiye provasi, Kahramanmaras raporu)
def bright_satirlari(sehir):
    import csv
    with open(ROOT / "data/bright/karolar.csv") as f:
        return [r for r in csv.DictReader(f) if r["sehir"] == sehir and r["post_var"] == "1"
                and r["hizalama"] not in ("rejected", "getirilmedi")]


def bright_karo(r):
    """-> post, etiket (PIKSEL'e yakin boyda), kapsama, transform (metre)."""
    import cv2
    import rasterio
    from scripts.temiz_olc import DIS
    post, _, e, _ = T.karo_yukle(r, DIS)
    with rasterio.open(DIS / "data/raw/bright/target/{}_building_damage.tif".format(r["tile"])) as s:
        tr = s.transform
    px = tr.a
    if abs(px - PIKSEL) > 1e-3:  # Kahramanmaras 0,3127 m
        n = int(round(e.shape[0] * px / PIKSEL)), int(round(e.shape[1] * px / PIKSEL))
        tr = tr * tr.scale(e.shape[1] / n[1], e.shape[0] / n[0])
        post = cv2.resize(post, n[::-1], interpolation=cv2.INTER_LINEAR)
        e = cv2.resize(e, n[::-1], interpolation=cv2.INTER_NEAREST)
    return post, e, kapsama(post), tr


def karo_tahmin(f, post):
    """Tam karo 1024 px degilse 32'nin katina doldurulur."""
    H, W = post.shape[:2]
    y = np.pad(post, ((0, -H % 32), (0, -W % 32), (0, 0)))
    return f(np.ascontiguousarray(y))[:H, :W]


def bright_olc(f, sehir, hrt, kay, pay_m=PAY_M):
    """-> piksel [tp, fp, fn] (harita suzgecli, esik 0,5; BRIGHT 2 sayilmaz) ve Microsoft binalari
    [karo, bina, BRIGHT sinifi, ortalama p]. Binanin sinifi: poligonun icindeki BRIGHT bina piksellerinin cogunlugu;
    BRIGHT binasiyla %30'dan az ortusen bina -1 (etiketi yok, orana girmez)."""
    px, L = np.zeros(3), []
    tasinan = {c: kaydir(hrt, *kay[c]) if kay else hrt for c in {r["catalog_id"] for r in bright_satirlari(sehir)}}
    for i, r in enumerate(bright_satirlari(sehir)):
        post, e, kap, tr = bright_karo(r)
        g = tasinan[r["catalog_id"]]
        g = g.iloc[np.sort(g.sindex.query(B._karo_kutusu(tr, e.shape).buffer(pay_m + 1), predicate="intersects"))]
        idx, g = g.index.to_numpy(), g.reset_index(drop=True)
        p = karo_tahmin(f, post)
        m = B.maske(g, tr, e.shape, pay_m)
        gec = kap & (e != 2); t, y = (p > ESIK) & m & gec, (e == 3) & gec
        px += ((t & y).sum(), (t & ~y).sum(), (y & ~t).sum())
        if not len(g):
            continue
        ort, tam = bina_ortalama(p, kap, g, tr, pay_m)
        ic = B.kimlik_raster(g, tr, e.shape, 0.0).ravel()
        say = np.stack([np.bincount(ic, weights=(e == s).ravel(), minlength=len(g) + 1)[1:] for s in range(4)], 1)
        sinif = np.where(say[:, 1:].sum(1) >= 0.30 * np.maximum(say.sum(1), 1), say[:, 1:].argmax(1) + 1, -1)
        L += [(i, idx[j], sinif[j], ort[j]) for j in np.flatnonzero(tam)]
    return px, np.array(L)


def tekille(L):
    """Komsu karolar bindigi icin iki kez gorulen bina bir kez sayilir (ilk karo)."""
    _, i = np.unique(L[:, 1], return_index=True)
    return L[np.sort(i)]


def dpr(px):
    tp, fp, fn = px
    return 2 * tp / max(2 * tp + fp + fn, 1), tp / max(tp + fp, 1), tp / max(tp + fn, 1)


def bina_orani(L, sinif):
    q = L[L[:, 2] == sinif]
    return int((q[:, 3] > ESIK).sum()), len(q)


# ---------------------------------------------------------------- komutlar
def f3(x):
    return "{:.3f}".format(x).replace(".", ",")


def yz(a, n):
    return "{} / {} (%{:.1f})".format(a, n, 100 * a / max(n, 1)).replace(".", ",")


def prova():
    h, kay = harita("islahiye"), {k: v[:2] for k, v in kaymalar()["islahiye"].items()}
    out = ["# Prova: Islahiye (esik 0,5, pay 3 m)\n",
           "| model | harita | pay | saglam bina yanlis isaretlenen | yikik bina bulunan | hasarli (ayri) isaretlenen | piksel Dice / P / R |",
           "|---|---|---|---|---|---|---|"]
    for ad in TOHUMLAR:
        f = model_yukle(ad)
        for kad, k, pay in (("duzeltilmis", kay, 3.0), ("duzeltilmis", kay, 0.0), ("duzeltilmemis", None, 3.0)):
            px, L = bright_olc(f, "Islahiye", h, k, pay)
            L = tekille(L)
            out.append("| {} | {} | {:.0f} m | {} | {} | {} | {} |".format(ad, kad, pay, *(yz(*bina_orani(L, s)) for s in (1, 3, 2)),
                                                                        " / ".join(f3(v) for v in dpr(px))))
            print(out[-1], flush=True)
    return "\n".join(out) + "\n"


def son():
    kay = kaymalar()
    H = {s: harita(s) for s in ("maras", "adiyaman")}
    import hashlib  # pyproj'dan sonra: `temiz` ortaminda once yuklenirse libcrypto surumu cakisiyor
    G = {ad: goruntu_oku(ROOT / yol) for ad, yol in GORUNTU.items()}
    out = ["# Son olcum (K-17)\n", "Model SHA256: " + ", ".join(
        "{} {}".format(a, hashlib.sha256((ROOT / "checkpoints" / (a + ".pth")).read_bytes()).hexdigest()[:12]) for a in TOHUMLAR), "",
        "| model | karsilastirma | N once | N enkazli | ortak bina | karar |", "|---|---|---|---|---|---|"]
    kararlar, bright, enkazsiz, kayit = [], [], [], {}
    for ad in TOHUMLAR:
        f = model_yukle(ad)
        O = {}
        for g, (x, tr, kap, _) in G.items():
            s = g.split("_")[0]
            O[g] = bina_ortalama(tahmin_et(f, x), kap, kaydir(H[s], *kay[g][:2]), tr)
            kayit[ad + "/" + g + "/p"], kayit[ad + "/" + g + "/tam"] = O[g]
        for _, isim, a, b, girer in CIFTLER:
            na, nb, n = ortak_say(O[a], O[b])
            if girer:
                maras = (na, nb)
            out.append("| {} | {} | {} | {} | {} | {} |".format(ad, isim, na, nb, n,
                                                               ("GECTI" if maras_gecer(na, nb) else "KALDI") if girer else "yalniz rapor"))
        adi = tek_say(O["adiyaman_2023-01-18"])
        enkazsiz.append("| {} | {} | {} |".format(ad, yz(*adi), "GECTI" if adiyaman_gecer(*adi) else "KALDI"))
        kararlar.append((maras, adi))
        px, L = bright_olc(f, "Kahramanmaras", H["maras"], {k: v[:2] for k, v in kay["maras_bright"].items()})
        L = tekille(L)
        bright.append("| {} | {} | {} | {} |".format(ad, " | ".join(f3(v) for v in dpr(px)), yz(*bina_orani(L, 1)), yz(*bina_orani(L, 3))))
    BINALAR.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(BINALAR, **kayit)
    out += ["", "## Adiyaman 2023-01-18 (enkazsiz; sinir %2)", "", "| model | yanlis isaretlenen / tamami gorunen | karar |", "|---|---|---|", *enkazsiz]
    out += ["", *("- {}: {}".format(a, "GECTI" if tohum_gecer(*k) else "KALDI") for a, k in zip(TOHUMLAR, kararlar)),
            "", "**Adim 6: {}**".format("BITER (3 tohum da gecti)" if adim6_biter(kararlar) else "BITMEZ"), "",
            "## Kahramanmaras BRIGHT (yalniz rapor)", "",
            "| model | Dice | P | R | saglam yanlis isaretlenen | yikik bulunan |", "|---|---|---|---|---|---|", *bright]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("is_", choices=["prova", "son"])
    ap.add_argument("--onay", default=None)
    a = ap.parse_args(argv)
    if a.is_ == "son":
        onay_denetle(a.onay)
        cikti = ROOT / "logs/son_olcum.md"
        if cikti.exists():
            raise SystemExit("REDDEDILDI: son olcum zaten yapilmis: {}".format(cikti))
        metin = son()
    else:
        cikti, metin = ROOT / "logs/son_olcum_prova.md", prova()
    cikti.parent.mkdir(exist_ok=True)
    cikti.write_text(metin)
    print(metin)


if __name__ == "__main__":
    sys.exit(main())
