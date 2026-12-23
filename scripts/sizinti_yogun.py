"""KATE-CD karolari kontrol sahalarindan mi? Ikinci yontem: baska tarihte cekilmis goruntuyle yogun esleme.

SIFT (sizinti_kontrol.py) ayni cekimi bulur ama mevsim ve gunes degisince bulamaz. Burada her pikselin gradyan
yonleri 9 kanala ayrilir (CFOG benzeri) ve karo, karenin uzerinde FFT ile kaydirilarak normalize korelasyonu
hesaplanir. KATE karolari kuzeye donuk (EPSG:32637) oldugu icin aci aranmaz; piksel boyu parametredir.

Karar tek aramaya degil ortakliga dayanir: bir karonun once ve sonra goruntusu, sahanin butun tarihleriyle aranir.
Puan = ayni yeri (UYUM_M icinde) gosteren aramalarin z degerlerinin toplami.

Once:   python -m scripts.kontrol_sahasi --boyut 1520 --klasor inputs/kontrol/genis1520
Sinama: python -m scripts.sizinti_yogun sina     -> outputs/sizinti_yogun_sinama.csv
Kontrol: python -m scripts.sizinti_yogun kate    -> outputs/sizinti_yogun_ham.npz (10 kare)
Liste:  python -m scripts.sizinti_yogun liste    -> docs/sizinti_kate.csv (iki yontem birlikte)
Kutu:   python -m scripts.sizinti_yogun kutu     -> outputs/sizinti_kutu_ham.npz (Kahramanmaras 36.85-37.00/37.50-37.65)
Kutu listesi: python -m scripts.sizinti_yogun kutu_liste -> docs/sizinti_kate_maras_kutu.csv
GPU gerekir (CPU'da cok yavas). Model calistirmaz.
"""
import argparse
import csv
import os

import numpy as np

from scripts.sizinti_kontrol import KARE, PIKSEL, kareler, kate_karolari

GENIS = "inputs/kontrol/genis1520"   # 1000 m + iki yanda birer karo: sahaya degen her karo icinde kalir
KATE_PIKSEL = 0.5     # SIFT eslesmelerinden olculdu (outputs/sizinti_sift.csv, karo_piksel_m)
KUCULT = 4            # kareler 1,22 m'ye indirilir (2 ile ayni ayrimi verdi, daha hizli)
KANAL, SIGMA = 9, 2.0
UYUM_M = 40.0
ALT_Z = 4.0           # bundan zayif tepe oy vermez


def cihaz():
    import torch
    return "cuda" if torch.cuda.is_available() else "cpu"


def kanallar(im):
    """(9, H/KUCULT, W/KUCULT) gradyan yonu kanallari; parlaklik ve kontrasttan buyuk olcude bagimsiz."""
    import torch
    import torch.nn.functional as F
    g = torch.from_numpy(np.ascontiguousarray(im)).to(cihaz()).float().mean(-1)[None, None]
    g = F.avg_pool2d(g, KUCULT)
    s = torch.tensor([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1.0]], device=g.device)
    gx, gy = F.conv2d(g, s[None, None], padding=1), F.conv2d(g, s.T[None, None], padding=1)
    c = torch.cat([(np.cos(np.pi * i / KANAL) * gx + np.sin(np.pi * i / KANAL) * gy).abs() for i in range(KANAL)], 1)
    r = int(3 * SIGMA)
    x = torch.arange(-r, r + 1, device=g.device).float()
    k = torch.exp(-x ** 2 / 2 / SIGMA ** 2)
    k = k / k.sum()
    c = F.conv2d(c, k.view(1, 1, 1, -1).expand(KANAL, 1, 1, -1), padding=(0, r), groups=KANAL)
    c = F.conv2d(c, k.view(1, 1, -1, 1).expand(KANAL, 1, -1, 1), padding=(r, 0), groups=KANAL)
    c = c / (c.norm(dim=1, keepdim=True) + 20)
    return (c - c.mean(1, keepdim=True))[0]


class Hedef:
    """Bir kontrol karesi: kanallarin FFT'si bir kez hesaplanir."""

    def __init__(self, im):
        import torch
        k = kanallar(im)
        self.S = k.shape[-1]
        self.F = torch.fft.rfft2(k)
        self.enerji = (k ** 2).sum(0)[None, None]
        self.norm = {}

    def ara(self, tF, n, boy):
        """(z, x, y): karo merkezinin karedeki yeri (tam cozunurluk pikseli)."""
        import torch
        import torch.nn.functional as F
        m = self.S - n + 1
        s = torch.fft.irfft2((self.F * tF).sum(0), s=(self.S, self.S))[:m, :m]
        if n not in self.norm:                               # pencere enerjisi: karo boyu basina bir kez
            self.norm[n] = (F.avg_pool2d(self.enerji, n, 1)[0, 0] * n * n).clamp(min=1e-6).sqrt()
        s = s / (self.norm[n] * boy)
        v, i = s.flatten().max(0)
        y, x = divmod(int(i), m)
        return float((v - s.mean()) / s.std()), (x + n / 2) * KUCULT, (y + n / 2) * KUCULT


def ara_hepsi(im, hedefler, piksel):
    """im: karo (512x512), piksel: karonun piksel boyu (m). Butun hedeflerde ara."""
    import cv2
    import torch
    n = int(round(KARE * piksel / PIKSEL / KUCULT))
    if im.shape[0] != n * KUCULT:
        im = cv2.resize(im, (n * KUCULT,) * 2, interpolation=cv2.INTER_AREA if piksel < PIKSEL else cv2.INTER_CUBIC)
    k = kanallar(im)
    k = k - k.mean((1, 2), keepdim=True)
    S = next(iter(hedefler.values())).S
    tF, boy = torch.fft.rfft2(k, s=(S, S)).conj(), k.norm()
    return {ad: h.ara(tF, n, boy) for ad, h in hedefler.items()}


def puanla(aramalar):
    """aramalar: [(z, x, y)]. En cok z toplayan ortak yer: (puan, oy sayisi, x, y)."""
    a = [t for t in aramalar if t[0] >= ALT_Z]
    en = (0.0, 0, 0.0, 0.0)
    for _, x, y in a:
        u = [t for t in a if np.hypot(t[1] - x, t[2] - y) * PIKSEL <= UYUM_M]
        w = sum(t[0] for t in u)
        if w > en[0]:
            en = (w, len(u), sum(t[0] * t[1] for t in u) / w, sum(t[0] * t[2] for t in u) / w)
    return en


def _saha(ad):
    return ad.split("_")[0]


def sina(n=40):
    """Sahte KATE karolari: bir sahanin once + sonra goruntusunden ayni yer kesilir.

    Pozitif: kendi sahasinda, ama kesildigi cekimler hedeflerden cikarilarak (yalniz baska tarih). Negatif: baska saha.
    """
    import cv2
    b = int(round(KARE * KATE_PIKSEL / PIKSEL))              # karonun karedeki boyu (piksel)
    K = kareler(GENIS)
    H = {ad: Hedef(im) for ad, im in K.items()}
    ciftler = {"maras": ("maras_2022-07-26", "maras_2023-02-28"), "adiyaman": ("adiyaman_2023-01-18", "adiyaman_2023-02-08"),
               "malatya": ("malatya_2021-08-18", "malatya_2023-02-10")}
    satir, rnd = [], np.random.default_rng(0)
    for s, (o, so) in ciftler.items():
        im = [next(v for ad, v in K.items() if ad.startswith(p)) for p in (o, so)]
        N = im[0].shape[0]
        for i in range(n):
            x, y = (int(v) for v in rnd.integers(0, N - b, 2))
            r = [ara_hepsi(cv2.resize(g[y:y + b, x:x + b], (KARE, KARE), interpolation=cv2.INTER_AREA), H, KATE_PIKSEL)
                 for g in im]
            for hs in sorted({_saha(a) for a in H}):
                ar = [q[a] for q, p in zip(r, (o, so)) for a in H if _saha(a) == hs and not a.startswith(p)]
                w, oy, px, py = puanla(ar)
                d = np.hypot(px - x - b / 2, py - y - b / 2) * PIKSEL
                satir.append({"karo_sahasi": s, "hedef_saha": hs, "parca": i, "arama": len(ar), "oy": oy, "puan": round(w, 1),
                              "pozitif": int(hs == s), "sapma_m": round(float(d), 1) if hs == s else ""})
    os.makedirs("outputs", exist_ok=True)
    with open("outputs/sizinti_yogun_sinama.csv", "w", newline="") as f:
        w = csv.DictWriter(f, satir[0].keys())
        w.writeheader()
        w.writerows(satir)
    print("karo_sahasi,hedef_saha,parca,arama,puan_ortanca,puan_%99,puan_en_buyuk,puan_en_kucuk,dogru_yerde(<50 m)")
    for s in ciftler:
        for hs in sorted({_saha(a) for a in H}):
            v = [r for r in satir if r["karo_sahasi"] == s and r["hedef_saha"] == hs]
            p = [r["puan"] for r in v]
            print(s, hs, len(v), v[0]["arama"], round(float(np.median(p)), 1), round(float(np.quantile(p, .99)), 1), max(p), min(p),
                  sum(r["sapma_m"] < 50 for r in v) if s == hs else "-", sep=",")


def kate(pikseller):
    """Ham arama sonuclari outputs/sizinti_yogun_ham.npz: (karo, goruntu 2, hedef, piksel boyu) x (z, x, y)."""
    K = kareler(GENIS)
    H = {ad: Hedef(im) for ad, im in K.items()}
    karo = kate_karolari()
    ham = np.zeros((len(karo) // 2, 2, len(H), len(pikseller), 3), "float32")
    for i, (_, _, tur, im) in enumerate(karo):
        for j, p in enumerate(pikseller):
            for h, r in enumerate(ara_hepsi(im, H, p).values()):
                ham[i // 2, 0 if tur == "pre" else 1, h, j] = r
        if i % 200 == 0:
            print("karo goruntusu", i, "/", len(karo), flush=True)
    np.savez("outputs/sizinti_yogun_ham.npz", ham=ham, hedef=list(H), piksel=pikseller,
             karo=[k[1] for k in karo[::2]], bolum=[k[0] for k in karo[::2]])
    print("BITTI", ham.shape)


# KATE-CD karolari UTM 37N'de 256 m'lik tek bir izgaraya oturuyor (SIFT eslesmelerinden olculdu)
IZGARA, IZGARA_X, IZGARA_Y = 256.0, 80.3, 238.2
IZGARA_PAY = 12.0     # m


def izgara_sapmasi(x, y):
    f = lambda v, o: (v - o + IZGARA / 2) % IZGARA - IZGARA / 2
    return max(abs(f(x, IZGARA_X)), abs(f(y, IZGARA_Y)))


def ortusme(x, y, cx, cy, saha=1000.0, karo=KARE * KATE_PIKSEL):
    """(x, y) merkezli karonun, (cx, cy) merkezli saha karesinin icinde kalan alani (0-1)."""
    ux, uy = (max(0.0, (saha + karo) / 2 - abs(a - b)) for a, b in ((x, cx), (y, cy)))
    return min(ux, karo) * min(uy, karo) / karo ** 2


def liste(arama_esigi=10.0):
    """Iki yontemin birlesik listesi. Eslesme: SIFT esik ustu ya da (arama basina ortalama z >= arama_esigi ve izgaraya
    oturuyor). Sinamada 480 negatifin en buyugu arama basina 6,6."""
    import rasterio
    from pyproj import Transformer
    from datasets import load_from_disk
    from scripts.kontrol_sahasi import SAHALAR
    z = np.load("outputs/sizinti_yogun_ham.npz")
    ham, h = z["ham"], [str(a) for a in z["hedef"]]
    sift = {}
    for r in csv.DictReader(open("outputs/sizinti_sift.csv")):
        k = (r["saha"], r["karo"])
        sift[k] = max(sift.get(k, 0), int(r["uyumlu_nokta"]))
    tr = Transformer.from_crs(4326, 32637, always_xy=True)
    kate = load_from_disk("data/kate_cd")
    etiket = {}
    for b, ds in kate.items():
        for i, r in enumerate(ds.select_columns("label")):
            etiket[(b, i)] = 100 * float((np.array(r["label"]) > 127).mean())
    sira, satir = {}, []
    for k, (ad, b) in enumerate(zip(z["karo"], z["bolum"])):
        i = sira[b] = sira.get(b, -1) + 1
        for s, (lat, lon, _) in SAHALAR.items():
            ix = [q for q, a in enumerate(h) if _saha(a) == s]
            with rasterio.open("{}/{}.tif".format(GENIS, h[ix[0]])) as r:
                T = r.transform
            w, oy, px, py = puanla([tuple(ham[k, t, q, 0]) for t in (0, 1) for q in ix])
            x, y = T * (px, py)
            sapma, n = izgara_sapmasi(x, y), sift.get((s, str(ad)), 0)
            if n == 0 and not (w >= arama_esigi * 2 * len(ix) and sapma <= IZGARA_PAY):
                continue
            lo, la = tr.transform(x, y, direction="INVERSE")
            satir.append({"saha": s, "bolum": b, "karo": ad, "sift_nokta": n, "yogun_puan": round(w, 1),
                          "yogun_oy": "{}/{}".format(oy, 2 * len(ix)), "izgara_sapmasi_m": round(sapma, 1),
                          "saha_icindeki_pay": round(ortusme(x, y, *tr.transform(lon, lat)), 2),
                          "yikik_piksel_yuzde": round(etiket[(b, i)], 2), "merkez_enlem": round(la, 6), "merkez_boylam": round(lo, 6)})
    satir.sort(key=lambda r: (r["saha"], -r["yogun_puan"]))
    with open("docs/sizinti_kate.csv", "w", newline="") as f:
        w = csv.DictWriter(f, satir[0].keys())
        w.writeheader()
        w.writerows(satir)
    print("saha,eslesen,train,validation,test,saha_alanindan_kapsanan_yuzde")
    for s in SAHALAR:
        v = [r for r in satir if r["saha"] == s]
        print(s, len(v), *(sum(r["bolum"] == b for r in v) for b in ("train", "validation", "test")),
              round(100 * sum(r["saha_icindeki_pay"] for r in v) * (KARE * KATE_PIKSEL) ** 2 / 1e6), sep=",")


KUTU = (36.85, 37.50, 37.00, 37.65)
KUTU_CEKIM = ["10300100E19A4400", "10300100E291D100", "10300500D9F8D200", "10300100E3154100"]   # 11, 11, 8, 28 Subat


def kutu_oku(gdf, katalog, kutu=KUTU, epsg=32637):
    """Kutunun tamami, PIKSEL*KUCULT (1,22 m) cozunurlukte, bellekte. Donus: (H x W x 3 uint8, sol ust x, y)."""
    import geopandas as gpd
    import rasterio
    from concurrent.futures import ThreadPoolExecutor
    from rasterio.enums import Resampling
    from rasterio.vrt import WarpedVRT
    from rasterio.transform import from_origin
    from shapely.geometry import box
    b = gpd.GeoSeries([box(*kutu)], crs=4326).to_crs(epsg).total_bounds
    p = PIKSEL * KUCULT
    W, H = int((b[2] - b[0]) / p), int((b[3] - b[1]) / p)
    T = from_origin(b[0], b[3], p, p)
    g = gdf[(gdf["catalog_id"] == katalog) & gdf.intersects(box(*kutu))]

    def oku(url):
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY=4, GDAL_HTTP_RETRY_DELAY=3):
            with rasterio.open(url) as r, WarpedVRT(r, crs=epsg, transform=T, width=W, height=H,
                                                    resampling=Resampling.bilinear) as v:
                return v.read([1, 2, 3])
    out = np.zeros((3, H, W), "uint8")
    with ThreadPoolExecutor(4) as h:
        for a in h.map(oku, g["visual"]):
            bos = (out == 0).all(0)
            out[:, bos] = a[:, bos]
    return np.moveaxis(out, 0, -1), b[0], b[3]


def kutu(S=1024, grup=40, alan=KUTU, cekimler=KUTU_CEKIM, cikti="outputs/sizinti_kutu_ham.npz", karo=None, resim=None, piksel=KATE_PIKSEL):
    """alan: (bati, guney, dogu, kuzey). karo: kate_karolari() bicimi; verilmezse KATE-CD.
    resim: {cekim: kutu_oku ciktisi}, verilmezse agdan okunur.
    piksel: karonun piksel boyu (m). Her karo goruntusu, her cekimin S x S pencerelerinde aranir. Ham sonuc: (goruntu, pencere) x (z, x, y [UTM 37N])."""
    import cv2
    import geopandas as gpd
    import torch
    import torch.nn.functional as F
    from scripts.kontrol_sahasi import URL
    n = int(round(KARE * piksel / PIKSEL / KUCULT))
    p, adim, m = PIKSEL * KUCULT, S - n - 8, S - n + 1
    karo, gdf = karo or kate_karolari(), None if resim else gpd.read_file(URL)
    sonuc, cekim = [], []
    for kat in cekimler:
        im, x0, y0 = resim[kat] if resim else kutu_oku(gdf, kat, alan)
        H, W = im.shape[:2]
        yer = [(y, x) for y in range(0, H - n, adim) for x in range(0, W - n, adim)]
        im = np.pad(im, ((0, S), (0, S), (0, 0)))
        yer = [(y, x) for y, x in yer if (im[y:y + S, x:x + S].any(-1)).mean() > 0.03]
        print(kat, "boyut", (H, W), "| dolu piksel %", round(100 * float(im[:H, :W].any(-1).mean())), "| pencere", len(yer), flush=True)
        for b in range(0, len(yer), grup):
            g = yer[b:b + grup]
            HF, norm = [], []
            for y, x in g:
                k = kanallar(np.repeat(np.repeat(im[y:y + S, x:x + S], KUCULT, 0), KUCULT, 1))
                HF.append(torch.fft.rfft2(k))
                norm.append((F.avg_pool2d((k ** 2).sum(0)[None, None], n, 1)[0, 0] * n * n).clamp(min=1.0).sqrt())
            HF, norm = torch.stack(HF), torch.stack(norm)
            blok = torch.zeros((len(karo), len(g), 3))
            for i, (_, _, _, t) in enumerate(karo):
                k = kanallar(cv2.resize(t, (n * KUCULT,) * 2, interpolation=cv2.INTER_CUBIC))
                k = k - k.mean((1, 2), keepdim=True)
                s = torch.fft.irfft2((HF * torch.fft.rfft2(k, s=(S, S)).conj()).sum(1), s=(S, S))[:, :m, :m]
                s = (s / (norm * k.norm())).flatten(1)
                v, j = s.max(1)
                blok[i] = torch.stack([(v - s.mean(1)) / s.std(1), (j % m).float(), (j // m).float()], 1).cpu()
            blok = blok.numpy()
            for q, (y, x) in enumerate(g):
                blok[:, q, 1] = blok[:, q, 1] + x + n / 2          # kutu pikseli; UTM'e asagida cevrilir
                blok[:, q, 2] = blok[:, q, 2] + y + n / 2
            sonuc.append(blok.astype("float64") * [1, p, -p] + [0, x0, y0])
            cekim += [kat] * len(g)
            print("  pencere", min(b + grup, len(yer)), "/", len(yer), flush=True)
    np.savez(cikti, ham=np.concatenate(sonuc, 1), cekim=cekim,
             karo=[k[1] for k in karo], bolum=[k[0] for k in karo], tur=[k[2] for k in karo])
    print("BITTI", flush=True)


def kumeler(z, x, y, kaynak, yaricap=UYUM_M):
    """Bir karonun butun pencerelerdeki tepeleri. Ayni yeri gosteren tepeler toplanir; her kaynak (cekim, once/sonra)
    bir kez sayilir. Donus: puana gore sirali [(puan, kaynak sayisi, x, y)], birbirinden uzak yerler."""
    i = np.flatnonzero(z >= ALT_Z)
    z, x, y, kaynak = z[i], x[i], y[i], kaynak[i]
    out = []
    for m in range(len(z)):
        u = np.flatnonzero(np.hypot(x - x[m], y - y[m]) <= yaricap)
        en = {}
        for q in u:
            if kaynak[q] not in en or z[q] > z[en[kaynak[q]]]:
                en[kaynak[q]] = q
        q = list(en.values())
        out.append((float(z[q].sum()), len(q), float(np.average(x[q], weights=z[q])), float(np.average(y[q], weights=z[q]))))
    sec = []
    for t in sorted(out, reverse=True):
        if all(np.hypot(t[2] - s[2], t[3] - s[3]) > yaricap for s in sec):
            sec.append(t)
        if len(sec) == 5:
            break
    return sec


# Izgaraya oturan ama yan yana cizilince baska yer oldugu gorulen karolar (sans beklentisi ~3)
GOZLE_ELENEN = {"train_390", "train_113", "train_57", "train_292"}


def kutu_liste():
    """Kutudaki eslesmeler: en iyi yer izgaraya oturuyor ve gozle elenmemis. -> docs/sizinti_kate_maras_kutu.csv"""
    from pyproj import Transformer
    z = np.load("outputs/sizinti_kutu_ham.npz")
    ham, cekim = z["ham"], z["cekim"]
    tr = Transformer.from_crs(32637, 4326, always_xy=True)
    ad = {}
    for i, (k, b) in enumerate(zip(z["karo"], z["bolum"])):
        ad.setdefault((str(b), str(k)), []).append(i)
    satir, disi = [], []
    for (b, k), ix in ad.items():
        h = np.concatenate([ham[i] for i in ix])
        kay = np.concatenate([np.char.add(cekim.astype(str), "_" + str(z["tur"][i])) for i in ix])
        t = kumeler(h[:, 0], h[:, 1], h[:, 2], kay)[0]
        sapma = izgara_sapmasi(t[2], t[3])
        if sapma > IZGARA_PAY:
            disi.append(t[0])
            continue
        lo, la = tr.transform(t[2], t[3])
        satir.append({"bolum": b, "karo": k, "puan": round(t[0], 1), "uyusan_arama": t[1], "izgara_sapmasi_m": round(sapma, 1),
                      "merkez_enlem": round(la, 6), "merkez_boylam": round(lo, 6)})
    satir.sort(key=lambda r: -r["puan"])
    print("izgara disi en iyi yer: karo", len(disi), "| puan %99", round(float(np.percentile(disi, 99)), 1), "en buyuk", round(max(disi), 1))
    print("izgaraya oturan:", len(satir), "| gozle elenen:", sum(r["karo"] in GOZLE_ELENEN for r in satir))
    satir = [r for r in satir if r["karo"] not in GOZLE_ELENEN]
    with open("docs/sizinti_kate_maras_kutu.csv", "w", newline="") as f:
        w = csv.DictWriter(f, satir[0].keys())
        w.writeheader()
        w.writerows(satir)
    print({b: sum(r["bolum"] == b for r in satir) for b in ("train", "validation", "test")})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("is_", metavar="is", choices=["sina", "kate", "liste", "kutu", "kutu_liste"])
    ap.add_argument("--piksel", type=float, nargs="+", default=[KATE_PIKSEL], help="KATE karosunun olasi piksel boylari (m)")
    a = ap.parse_args()
    {"sina": sina, "kutu": kutu, "kutu_liste": kutu_liste, "liste": liste, "kate": lambda: kate(a.piksel)}[a.is_]()
