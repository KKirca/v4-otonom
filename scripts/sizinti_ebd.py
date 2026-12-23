"""EBD (EARTHQUAKE-TURKEY) karolarindan Islahiye'ye ya da Kahramanmaras kutusuna dusen var mi?

EBD konumsuz yayimlanmis: piksel boyu ve yon de yazmiyor. Once SIFT ile olculur ('olcek'), sonra aranir.
Zip acilmaz, resimler icinden okunur. Kaynak: figshare 25285009, EARTHQUAKE-TURKEY.zip.

Ara:   python -m scripts.sizinti_ebd ara_islahiye | ara_maras -> outputs/sizinti_ebd_<alan>_ham.npz (yogun)
SIFT:  python -m scripts.sizinti_ebd sift -> outputs/sizinti_ebd_islahiye_sift.csv
Dogrula: python -m scripts.sizinti_ebd dogrula -> outputs/sizinti_ebd_maras_dogrula.csv (Maras adaylari, SIFT)
Liste: python -m scripts.sizinti_ebd liste -> docs/sizinti_islahiye.csv (KATE-CD ile birlikte)
Olcek: python -m scripts.sizinti_ebd olcek -> outputs/sizinti_ebd_olcek.csv
GPU gerekir. Model calistirmaz.
"""
import argparse
import glob
import io
import os
import re
import zipfile

import numpy as np

from scripts import sizinti_yogun as sy
from scripts.sizinti_islahiye import ADIM, CEKIM, alan, sahneler, yaz
from scripts.sizinti_kontrol import ESIK, donusum_bilgisi, eslestir, ozellik

ZIP = os.path.expanduser("~/veri_kesif/ebd/EARTHQUAKE-TURKEY.zip")
EBD_PIKSEL = 0.5066    # m; Islahiye merkezindeki 400+ noktali SIFT eslesmelerinden olculdu, aci 0
# EBD her Maxar ARD paftasini (5312,5 m, UTM 37N'de 5000 m'de bir) 10496 piksele getirip kosesinden 512'lik karolara bolmus
PAFTA, PAFTA_ADIM, PAFTA_X, PAFTA_Y = 5312.5, 5000.0, 4843.75, 156.25     # m; kose = PAFTA_X/Y + 5000 k (kuzeybati)
KARO_M = PAFTA / 20.5
PAY = 10.0            # m
AD = re.compile(r"images/(.+)_(pre|post)_disaster\.png$")


def ebd_karolari(yol=ZIP, turler=("pre", "post")):
    """[("ebd", karo adi, "pre" | "post", RGB dizi)]; karo adi = dosya adinin _pre/_post_disaster.png oncesi."""
    from PIL import Image
    out = []
    with zipfile.ZipFile(yol) as z:
        for ad in sorted(z.namelist()):
            m = AD.search(ad)
            if m and m.group(2) in turler and "MACOSX" not in ad:
                out.append(("ebd", m.group(1), m.group(2), np.array(Image.open(io.BytesIO(z.read(ad))).convert("RGB"))))
    return out


def izgara_sapmasi(x, y):
    """(x, y) merkezinin, onu iceren paftalarin karo merkezlerine en kucuk uzakligi (m, eksen basina en buyuk)."""
    f = lambda v: abs(v % KARO_M - KARO_M / 2)
    u, v = (x - PAFTA_X) % PAFTA_ADIM, (PAFTA_Y - y) % PAFTA_ADIM
    us, vs = ([a] + ([a + PAFTA_ADIM] if a + PAFTA_ADIM <= PAFTA else []) for a in (u, v))
    return min(max(f(a), f(b)) for a in us for b in vs)


def olcek(klasor="inputs/kontrol"):
    """'Sonra' goruntuleri bes kontrol sahasinin karelerinde aranir; bulunanlarin piksel boyu ve acisi yazilir."""
    import rasterio
    from concurrent.futures import ThreadPoolExecutor
    karo = ebd_karolari(turler=("post",))
    satir = []
    with ThreadPoolExecutor(8) as h:
        F = list(h.map(lambda k: ozellik(k[3], 1500), karo))
        for f in sorted(glob.glob(klasor + "/*.tif")):
            with rasterio.open(f) as r:
                im, T, p = np.moveaxis(r.read([1, 2, 3]), 0, -1), r.transform, r.res[0]
            n_ust = 0
            for k, (n, M) in zip(karo, eslestir(F, ozellik(im))):
                if n >= 5:
                    o, aci, (px, py) = donusum_bilgisi(M)
                    x, y = T * (px, py)
                    n_ust += n >= ESIK
                    satir.append({"karo": k[1], "kare": os.path.basename(f)[:-4], "uyumlu_nokta": n, "karo_piksel_m": round(o * p, 4),
                                  "aci_derece": round(aci, 2), "x": round(x, 1), "y": round(y, 1)})
            print(os.path.basename(f), "| esik ustu", n_ust, flush=True)
    satir.sort(key=lambda r: -r["uyumlu_nokta"])
    if satir:
        yaz("outputs/sizinti_ebd_olcek.csv", satir)
    print("BITTI", len(karo), "karo")


# Gozle kontrol: SIFT'in en guclu 4 ve en zayif 20 eslesmesi dogru cikti. Yalniz yogun yontemin buldugu 16 adaydan biri dogru.
GOZLE_AYNI_YER = {"EARTHQUAKE-TURKEY_013579"}
GOZLE_BASKA_YER = {"EARTHQUAKE-TURKEY_" + k for k in (
    "005391 002562 006317 005767 007403 015303 014079 017545 011633 000978 012377 004098 003345 001251 009543").split()}


def degiyor(x, y, karolar, yari=KARO_M / 2):
    """(x, y) merkezli EBD karosu, karolar'daki (bati, guney, dogu, kuzey; m) dikdortgenlerden birine 1 m'den fazla biniyor mu?"""
    k = np.asarray(karolar)
    en = np.minimum(k[:, 2], x + yari) - np.maximum(k[:, 0], x - yari)
    boy = np.minimum(k[:, 3], y + yari) - np.maximum(k[:, 1], y - yari)
    return bool(((en > 1) & (boy > 1)).any())


def liste():
    """Islahiye: KATE-CD + EBD, butun karolar -> docs/sizinti_islahiye.csv"""
    import csv
    from pyproj import Transformer
    from scripts.sizinti_islahiye import KARO_CSV, adaylar, kate_satirlari
    tr = Transformer.from_crs(4326, 32637, always_xy=True)
    bright = []
    for r in csv.DictReader(open(KARO_CSV)):
        if r["catalog_id"] in CEKIM:
            q = [tr.transform(float(r[a]), float(r[b])) for a in ("west", "east") for b in ("south", "north")]
            bright.append((min(t[0] for t in q), min(t[1] for t in q), max(t[0] for t in q), max(t[1] for t in q)))
    en = {}
    for r in csv.DictReader(open("outputs/sizinti_ebd_islahiye_sift.csv")):
        if int(r["uyumlu_nokta"]) > en.get(r["karo"], (0,))[0]:
            en[r["karo"]] = (int(r["uyumlu_nokta"]), float(r["x"]), float(r["y"]))
    A = adaylar("outputs/sizinti_ebd_islahiye_ham.npz")
    zayif = {k for k, _ in sorted(((k, v[0]) for k, v in en.items() if v[0] >= ESIK), key=lambda t: t[1])[:20]}
    guclu = {k for k, _ in sorted(((k, v[0]) for k, v in en.items()), key=lambda t: -t[1])[:4]}
    satir = []
    for a in A:
        k = a["path"][:-4]
        n, x, y = en.get(k, (0, 0, 0))
        var = n >= ESIK or k in GOZLE_AYNI_YER
        if n < ESIK:
            x, y = a["x"], a["y"]
        lo, la = tr.transform(x, y, direction="INVERSE")
        satir.append({"veri_seti": "EBD", "path": k + "_post_disaster.png", "bolum": "", "islahiyede": "evet" if var else "hayir",
                      "bright_karosuna_degiyor": ("evet" if degiyor(x, y, bright) else "hayir") if var else "",
                      "yogun_puan": round(a["puan"], 1), "sift_nokta": n,
                      "gozle_bakildi": "evet" if k in zayif | guclu | GOZLE_AYNI_YER | GOZLE_BASKA_YER else "hayir",
                      "merkez_enlem": round(la, 6) if var else "", "merkez_boylam": round(lo, 6) if var else ""})
    satir.sort(key=lambda r: (r["islahiyede"] != "evet", -r["sift_nokta"], -r["yogun_puan"]))
    kate = kate_satirlari()
    yaz("docs/sizinti_islahiye.csv", satir + kate)
    v = [r for r in satir if r["islahiyede"] == "evet"]
    print("EBD", len(satir), "| Islahiye'de", len(v), "| BRIGHT karosuna degen", sum(r["bright_karosuna_degiyor"] == "evet" for r in v))
    print("KATE-CD", len(kate), "| Islahiye'de", sum(r["islahiyede"] == "evet" for r in kate))


def ara(yer):
    """Once + sonra goruntuleri, yogun esleme. Islahiye: kayitli uc pencere. Maras: KATE taramasindaki kutu ve dort cekim."""
    cikti = "outputs/sizinti_ebd_{}_ham.npz".format(yer)
    if yer == "islahiye":
        sy.kutu(alan=alan(), cekimler=list(CEKIM), resim=sahneler(), cikti=cikti, karo=ebd_karolari(), piksel=EBD_PIKSEL)
    else:
        sy.kutu(cikti=cikti, karo=ebd_karolari(), piksel=EBD_PIKSEL)


def sift(boy=3280, ortusme=420, kucult=2, en_cok=1000):
    """'Sonra' goruntuleri, Islahiye'nin tamaminda (0,61 m, 2000 m'lik kareler)."""
    from concurrent.futures import ThreadPoolExecutor
    p, karo, en = ADIM * kucult, ebd_karolari(turler=("post",)), {}
    with ThreadPoolExecutor(8) as h:
        F = list(h.map(lambda k: ozellik(k[3], en_cok), karo))
        for c, (im, x0, y0) in sahneler(kucult).items():
            H, W = im.shape[:2]
            yer = [(y, x) for y in range(0, H - ortusme, boy - ortusme) for x in range(0, W - ortusme, boy - ortusme)]
            for (y, x), o in zip(yer, h.map(lambda t: ozellik(im[t[0]:t[0] + boy, t[1]:t[1] + boy]), yer)):
                for k, (n, M) in zip(karo, eslestir(F, o)):
                    if M is not None and n > en.get((k[1], c), {"uyumlu_nokta": 0})["uyumlu_nokta"]:
                        olc, aci, (px, py) = donusum_bilgisi(M)
                        en[(k[1], c)] = {"karo": k[1], "cekim": c, "uyumlu_nokta": n, "karo_piksel_m": round(olc * p, 4),
                                         "aci_derece": round(aci, 2), "x": round(x0 + (x + px) * p, 1), "y": round(y0 - (y + py) * p, 1)}
            print(c, "| >= {} nokta:".format(ESIK), sum(r["uyumlu_nokta"] >= ESIK for (_, q), r in en.items() if q == c), flush=True)
    yaz("outputs/sizinti_ebd_islahiye_sift.csv", sorted(en.values(), key=lambda r: -r["uyumlu_nokta"]))
    print("BITTI")


def adaylar_maras(yol="outputs/sizinti_ebd_maras_ham.npz", izgarada=35.0, her_yer=45.0):
    """Karo basina olasi yerler: izgaraya oturuyorsa puan >= izgarada, oturmuyorsa puan >= her_yer. [(karo, puan, oy, x, y)]"""
    z = np.load(yol)
    ham, cekim, ad = z["ham"], z["cekim"].astype(str), {}
    for i, k in enumerate(z["karo"]):
        ad.setdefault(str(k), []).append(i)
    out = []
    for k, ix in ad.items():
        h = np.concatenate([ham[i] for i in ix])
        kay = np.concatenate([np.char.add(cekim, "_" + str(z["tur"][i])) for i in ix])
        for w, oy, x, y in sy.kumeler(h[:, 0], h[:, 1], h[:, 2], kay):
            if w >= her_yer or (w >= izgarada and izgara_sapmasi(x, y) <= PAY):
                out.append((k, w, oy, x, y))
    return out


def dogrula(boy=400.0, kucult=2, is_parcacigi=16):
    """Kahramanmaras adaylari: karonun once ve sonra goruntusu, aday yerin 0,61 m'lik penceresiyle SIFT ile karsilastirilir.
    Yalniz bu pencereler okunur; her pencere islenip birakilir."""
    import threading
    import geopandas as gpd
    import rasterio
    from concurrent.futures import ThreadPoolExecutor
    from rasterio.windows import from_bounds
    from shapely.geometry import box
    from scripts.kontrol_sahasi import URL
    A = adaylar_maras()
    yer = {}                                              # 40 m'lik hucredeki adaylar ayni pencereyi paylasir
    for i, a in enumerate(A):
        yer.setdefault((round(a[3] / 40) * 40, round(a[4] / 40) * 40), []).append(i)
    print("aday", len(A), "| karo", len({a[0] for a in A}), "| ayri yer", len(yer), flush=True)
    G = {(k[1], k[2]): k[3] for k in ebd_karolari()}
    gerek = sorted({(a[0], t) for a in A for t in ("pre", "post")})
    with ThreadPoolExecutor(8) as h:
        F = dict(zip(gerek, h.map(lambda k: ozellik(G[k], 1500), gerek)))
    g = gpd.read_file(URL)
    g = g[g["catalog_id"].isin(sy.KUTU_CEKIM) & g.intersects(box(*sy.KUTU))]
    p, kilit, en, sayac = ADIM * kucult, threading.Lock(), {}, [0]

    def isle(t):
        c, url, yerler = t
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY=4, GDAL_HTTP_RETRY_DELAY=3):
            with rasterio.open(url) as r:
                q = r.bounds
                for x, y in yerler:
                    x0, x1, y0, y1 = max(q.left, x - boy / 2), min(q.right, x + boy / 2), max(q.bottom, y - boy / 2), min(q.top, y + boy / 2)
                    if x1 - x0 < 100 or y1 - y0 < 100:
                        continue
                    im = np.moveaxis(r.read([1, 2, 3], window=from_bounds(x0, y0, x1, y1, r.transform),
                                            out_shape=(3, int((y1 - y0) / p), int((x1 - x0) / p))), 0, -1)
                    if im.any(-1).mean() < 0.1:
                        continue
                    o, ix = ozellik(im), yer[(x, y)]
                    ist = [(i, t) for i in ix for t in ("pre", "post")]
                    with kilit:
                        sayac[0] += 1
                        for (i, t), (n, M) in zip(ist, eslestir([F[(A[i][0], t)] for i, t in ist], o)):
                            if M is not None and n > en.get(i, (0,))[0]:
                                olc, aci, _ = donusum_bilgisi(M)
                                en[i] = (n, c, t, round(olc * p, 4), round(aci, 2))

    parca = []
    for c, url, b in zip(g["catalog_id"], g["visual"], g.to_crs(32637).bounds.values):
        v = [(x, y) for x, y in yer if b[0] - boy / 2 < x < b[2] + boy / 2 and b[1] - boy / 2 < y < b[3] + boy / 2]
        parca += [(c, url, v[i:i + 15]) for i in range(0, len(v), 15)]
    with ThreadPoolExecutor(is_parcacigi) as h:
        for i, _ in enumerate(h.map(isle, parca)):
            if i % 40 == 0:
                print("parca", i + 1, "/", len(parca), flush=True)
    satir = []
    for i, (k, w, oy, x, y) in enumerate(A):
        n, c, t, olc, aci = en.get(i, (0, "", "", 0.0, 0.0))
        satir.append({"karo": k, "yogun_puan": round(w, 1), "yogun_oy": oy, "izgara_sapmasi_m": round(izgara_sapmasi(x, y), 1),
                      "x": round(x, 1), "y": round(y, 1), "sift_nokta": n, "sift_cekim": c, "sift_goruntu": t,
                      "karo_piksel_m": olc, "aci_derece": aci})
    satir.sort(key=lambda r: (-r["sift_nokta"], -r["yogun_puan"]))
    yaz("outputs/sizinti_ebd_maras_dogrula.csv", satir)
    print("okunan pencere", sayac[0], "| SIFT >= {}:".format(ESIK), sum(r["sift_nokta"] >= ESIK for r in satir))
    print("en yuksek noktalar", [r["sift_nokta"] for r in satir[:10]])
    print("BITTI")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("is_", metavar="is", choices=["olcek", "ara_islahiye", "ara_maras", "sift", "liste", "dogrula"])
    {"olcek": olcek, "sift": sift, "liste": liste, "dogrula": dogrula, "ara_islahiye": lambda: ara("islahiye"), "ara_maras": lambda: ara("maras")}[ap.parse_args().is_]()
