"""Adim 6 temiz egitim (K-12): xBD + BRIGHT. KATE-CD, EBD ve projenin eski agirliklari KULLANILMAZ.

Veri havuzlari: BRIGHT-Maxar sonra (Antakya, Osmaniye, Gaziantep) 0,55 | xBD sonra 0,45.
Etiket: BRIGHT 3 ve xBD 4 = enkaz; BRIGHT 2, xBD 2 ve 3 kayipta yok sayilir; 0 ve 1 = enkaz degil.
Kayip: BCE + grup Dice, yalniz bina pikselleri ve 3 m cevresinde. Her 8'lik grupta (artirmadan sonra) >= 3 enkazli.
Kirpma her zaman bir bina pikseli icerir (kayip bina disinda sifir oldugu icin binasiz kirpma bilgi tasimaz).
Piksel boyu: 0,305 m. xBD kunyesindeki `gsd` renkli bandin ham cozunurlugudur, resmin piksel boyu degildir;
gercek piksel boyu etiketlerdeki lng_lat / xy koselerinden olculur (xbd_piksel).
Secim: Microsoft maskeli (3 m) Islahiye'nin 3 sahnesindeki ortalama Dice @0,5; ardisik 3 epoch'un ortalamasi en
yuksek olan pencerenin ORTADAKI epoch'u kaydedilir (ilk ve son epoch secilemez). Erken durdurma yok.
Cokus: Islahiye'de en buyuk olasilik 3 epoch ust uste < 0,05 ise durur (cikis kodu 3).
Her epoch sonunda <cikti>_devam.pt yazilir; ayni komut kaldigi yerden surer. Bitince silinir.

Kullanim: LC_ALL=C python -m scripts.train_temiz --seed 1        Duman: --adim 20 --kaydetme
"""
import argparse
import csv
import json
import math
import os
import re
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import torch

from dr import bina_maske as B
from dr import teshis as T
from scripts.train_bright import DIS, bright_listeleri, toplam_kayip
from scripts.train_ebd import artir

ROOT = Path(__file__).resolve().parents[1]
XBD = ROOT / "data" / "xbd" / "train"
HEDEF_PIKSEL, PAY_M, BOY = 0.305, 3.0, 512
EN_AZ_ENKAZLI = 3
COKUS_ESIK, COKUS_EPOCH = 0.05, 3
EGITIM_SEHIRLERI = {"Antakya", "Osmaniye", "Gaziantep"}
YASAK = ("kate", "ebd", "earthquake-turkey", "kahramanmaras", "adiyaman", "malatya", "islahiye")


# ---------------------------------------------------------------- listeler
def bright_egitim(karolar_csv):
    egitim, _ = bright_listeleri(karolar_csv)
    for r in egitim:
        if r["sehir"] not in EGITIM_SEHIRLERI:
            raise RuntimeError("egitimde izinsiz sehir: {} {}".format(r["sehir"], r["tile"]))
    return egitim


def xbd_piksel(ornekler):
    """Etiket JSON'larinda ayni binanin lng_lat ve xy koselerinden piksel boyu (m); ortanca. Olculemezse None."""
    out = []
    for d in ornekler:
        P, Q = [], []
        for a, b in zip(d["features"]["lng_lat"], d["features"]["xy"]):
            p = re.findall(r"(-?[\d.]+) (-?[\d.]+)", a["wkt"]); q = re.findall(r"(-?[\d.]+) (-?[\d.]+)", b["wkt"])
            if a["properties"].get("uid") == b["properties"].get("uid") and len(p) == len(q):
                P += p; Q += q
        if len(P) < 8:
            continue
        P, Q = np.array(P, float), np.array(Q, float)
        if np.ptp(Q[:, 0]) < 150 or np.ptp(Q[:, 1]) < 150:
            continue
        lat = P[:, 1].mean()
        X = np.c_[(P[:, 0] - P[:, 0].mean()) * 111320 * math.cos(math.radians(lat)), (P[:, 1] - lat) * 110900]
        M = np.linalg.lstsq(np.c_[Q - Q.mean(0), np.ones(len(Q))], X, rcond=None)[0]
        out.append(math.sqrt(abs(np.linalg.det(M[:2]))))
    return float(np.median(out)) if out else None


def xbd_listesi(kok=XBD, ornek=40):
    """-> karo sozlukleri: resim, hedef, piksel, enkazli. Binasi olmayan karolar alinmaz."""
    kok = Path(kok)
    hedefler = sorted((kok / "targets").glob("*_post_disaster_target.png"))
    olay = defaultdict(list)
    for h in hedefler:
        olay[h.name.split("_")[0]].append(h)
    piksel = {}
    for o, hs in olay.items():
        sec = hs[::max(1, len(hs) // ornek)]
        piksel[o] = xbd_piksel([json.load(open(kok / "labels" / h.name.replace("_target.png", ".json"))) for h in sec])
        if piksel[o] is None:
            raise RuntimeError("xBD piksel boyu olculemedi: " + o)

    def bak(h):
        m = cv2.imread(str(h), cv2.IMREAD_GRAYSCALE)
        return bool((m > 0).any()), bool((m == 4).any())
    with ThreadPoolExecutor(8) as ex:
        dolu = list(ex.map(bak, hedefler))
    out = [{"resim": str(kok / "images" / h.name.replace("_target", "")), "hedef": str(h),
            "piksel": piksel[h.name.split("_")[0]], "enkazli": e} for h, (b, e) in zip(hedefler, dolu) if b]
    return out, piksel


def denetle(adlar):
    """Egitim listesindeki dosya/karo adlarinda yasak veri seti ya da sehir var mi?"""
    for a in adlar:
        k = Path(str(a)).name.lower()
        for y in YASAK:
            if re.search(r"(^|[^a-z]){}([^a-z]|$)".format(re.escape(y)), k):
                raise RuntimeError("yasak veri egitim listesinde: {}".format(a))


# ---------------------------------------------------------------- etiket -> y, gecerli
def y_ve_gecerli(etiket, enkaz, yoksay, piksel, kapsama=None):
    """y: enkaz=1. gecerli: bina pikselleri + PAY_M metre cevre; yoksayilan siniflar ve bos (nodata) pikseller haric."""
    r = max(1, int(round(PAY_M / piksel)))
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    disk = ((yy ** 2 + xx ** 2) <= r * r).astype(np.uint8)
    g = cv2.dilate((etiket > 0).astype(np.uint8), disk) > 0
    g &= ~np.isin(etiket, yoksay)
    if kapsama is not None:
        g &= kapsama
    return (etiket == enkaz).astype(np.uint8), g.astype(np.uint8)


# ---------------------------------------------------------------- havuzlar
class BrightHavuz:
    ad = "bright_maxar_post"

    def __init__(self, satirlar, agirlik, dis=DIS):
        import rasterio
        self.agirlik, self.K, poz = agirlik, [], []
        for r in satirlar:
            with rasterio.open(Path(dis) / "data/processed/turkey_optical/post-event-optical/{}_post_disaster.tif".format(r["tile"])) as s:
                x = np.ascontiguousarray(np.moveaxis(s.read([1, 2, 3]), 0, -1))
            with rasterio.open(Path(dis) / "data/raw/bright/target/{}_building_damage.tif".format(r["tile"])) as s:
                e = s.read(1).astype(np.uint8)
            y, g = y_ve_gecerli(e, 3, [2], float(r["res_x"]), x.max(-1) > 0)
            if not g.any():
                continue
            if (y & g).any():
                poz.append(len(self.K))
            self.K.append((x, y, g, float(r["res_x"])))
        self.pozitif, self.n = np.array(poz, int), len(self.K)

    def oku(self, j):
        return self.K[j]


class XbdHavuz:
    ad = "xbd_post"

    def __init__(self, liste, agirlik):
        self.agirlik, self.L, self.n = agirlik, liste, len(liste)
        self.pozitif = np.array([i for i, k in enumerate(liste) if k["enkazli"]], int)

    def oku(self, j):
        k = self.L[j]
        x = cv2.cvtColor(cv2.imread(k["resim"], cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
        y, g = y_ve_gecerli(cv2.imread(k["hedef"], cv2.IMREAD_GRAYSCALE), 4, [2, 3], k["piksel"], x.max(-1) > 0)
        return x, y, g, k["piksel"]


def kirp(x, y, g, piksel, rnd, pozitif):
    """HEDEF_PIKSEL'de BOY x BOY parca; rastgele secilen bir enkaz (pozitif) ya da gecerli pikseli icerir."""
    k = min(int(round(BOY * HEDEF_PIKSEL / piksel)), x.shape[0], x.shape[1])
    aday = np.flatnonzero((y & g) if pozitif else g)
    if len(aday) == 0:
        aday = np.array([x.shape[0] * x.shape[1] // 2])
    r, c = divmod(int(aday[rnd.integers(len(aday))]), x.shape[1])
    r0 = int(np.clip(r - rnd.integers(k), 0, x.shape[0] - k)); c0 = int(np.clip(c - rnd.integers(k), 0, x.shape[1] - k))
    x, y, g = (a[r0:r0 + k, c0:c0 + k] for a in (x, y, g))
    if k != BOY:
        x = cv2.resize(x, (BOY, BOY), interpolation=cv2.INTER_LINEAR if k < BOY else cv2.INTER_AREA)
        y, g = (cv2.resize(a, (BOY, BOY), interpolation=cv2.INTER_NEAREST) for a in (y, g))
    return x, np.stack([y, g])


def ham_grup(havuzlar, tohum, batch=8, en_az=EN_AZ_ENKAZLI):
    """Tohumu verilen grup (tamamen tekrarlanabilir): x uint8 [B,H,W,3], yg uint8 [B,2,H,W]."""
    rnd = np.random.default_rng(tohum)
    w = np.array([h.agirlik for h in havuzlar], float); w /= w.sum()
    out = []
    for i in range(batch):
        poz = i < en_az
        h = havuzlar[int(rnd.choice(len(havuzlar), p=w))]
        j = int(rnd.choice(h.pozitif)) if poz else int(rnd.integers(h.n))
        out.append(kirp(*h.oku(j), rnd, poz))
    return np.stack([a for a, _ in out]), np.stack([b for _, b in out])


def grup_hazirla(ham, g_torch, dev):
    """Artirma (yon, 0,8-1,25 olcek, renk/parlaklik). Donus: x, y, gecerli, enkazli karo sayisi."""
    x = torch.from_numpy(ham[0]).to(dev).permute(0, 3, 1, 2).float() / 255.0
    x, yg = artir(x, torch.from_numpy(ham[1]).to(dev).float(), g_torch)
    y, g = (yg[:, :1] > 0.5).float(), (yg[:, 1:] > 0.5).float()
    return x, y * g, g, int(((y * g).flatten(1).sum(1) > 0).sum())


def gruplar(havuzlar, tohum, epoch, adim_sayisi, dev, batch=8, en_az=EN_AZ_ENKAZLI, isci=8, deneme=20):
    """Bir epoch'un gruplari. Rastgelelik yalniz (tohum, epoch, adim, deneme)'ye bagli: kesilip surunce ayni kalir."""
    with ThreadPoolExecutor(isci) as ex:
        kuyruk, sira = {}, 0
        for adim in range(adim_sayisi):
            while sira < min(adim + 2 * isci, adim_sayisi):
                kuyruk[sira] = ex.submit(ham_grup, havuzlar, (tohum, epoch, sira, 0), batch, en_az); sira += 1
            ham = kuyruk.pop(adim).result()
            for d in range(deneme):
                gt = torch.Generator().manual_seed(int(np.random.SeedSequence((tohum, epoch, adim, d, 7)).generate_state(1)[0]))
                p = grup_hazirla(ham, gt, dev)
                if p[3] >= en_az:
                    break
                ham = ham_grup(havuzlar, (tohum, epoch, adim, d + 1), batch, en_az)
            else:
                raise RuntimeError("{} denemede {} enkazli karo iceren grup kurulamadi".format(deneme, en_az))
            yield p


# ---------------------------------------------------------------- dogrulama
def islahiye_hazirla(karolar_csv, dis=DIS):
    import rasterio
    from scripts.teshis import sahne_bilgisi
    satirlar = T.islahiye_satirlari(karolar_csv)
    bilgi = sahne_bilgisi(satirlar)
    ms = B.harita_oku(ROOT / "data/bina_haritalari/ms.geojson")
    out = []
    for r in satirlar:
        post, _, etiket, kap = T.karo_yukle(r, dis)
        with rasterio.open(dis / "data/raw/bright/target/{}_building_damage.tif".format(r["tile"])) as s:
            m = B.maske(ms, s.transform, etiket.shape, PAY_M)
        out.append((post, etiket, kap, m, bilgi[r["tile"]][0]))
    return out


def dogrula(model, karolar, dev, parca=4):
    """-> (3 sahnede maskeli Dice @0,5 ortalamasi, sahne -> Dice, maskesiz genel Dice, en buyuk olasilik)."""
    model.eval()
    S, genel, pmax = defaultdict(lambda: np.zeros(3)), np.zeros(3), 0.0
    with torch.no_grad(), torch.autocast(dev, enabled=dev == "cuda"):
        for i in range(0, len(karolar), parca):
            grup = karolar[i:i + parca]
            x = torch.from_numpy(np.stack([k[0] for k in grup])).to(dev).permute(0, 3, 1, 2).float() / 255.0
            P = torch.sigmoid(model(x).float())[:, 0].cpu().numpy()
            for p, (_, e, kap, m, sahne) in zip(P, grup):
                g = kap & (e != 2)
                pmax = max(pmax, float(p[g].max(initial=0)))
                t, y = (p > 0.5) & g, (e == 3) & g
                genel += ((t & y).sum(), t.sum(), y.sum())
                S[sahne] += ((t & m & y).sum(), (t & m).sum(), y.sum())
    d = lambda v: float(2 * v[0] / max(v[1] + v[2], 1))
    sahne = {s: d(v) for s, v in sorted(S.items())}
    return float(np.mean(list(sahne.values()))), sahne, d(genel), pmax


def pencere_sec(puanlar, n=3):
    """Ardisik n epoch ortalamasi en yuksek pencerenin ortadaki epoch'u (1'den baslar) ve ortalamasi."""
    if len(puanlar) < n:
        return None, -1.0
    o = [float(np.mean(puanlar[i:i + n])) for i in range(len(puanlar) - n + 1)]
    i = int(np.argmax(o))
    return i + n // 2 + 1, o[i]


def cikti_denetle(out, kaydetme=False):
    if not out.name.startswith("temiz_"):
        raise SystemExit("Eski modelleri korumak icin cikti adi 'temiz_' ile baslamali: " + out.name)
    if out.exists() and not kaydetme:
        raise SystemExit("Cikti zaten var, uzerine yazilmaz: {}".format(out))


def kopya(model):
    return {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}


def havuz_kur(a):
    """Ayri islev: ikinci egitim (HOTOSM) yalniz burayi degistirir."""
    egit = bright_egitim(a.karolar)
    xl, piksel = xbd_listesi()
    denetle([r["tile"] for r in egit] + [k["resim"] for k in xl])
    print("xBD piksel boyu (olculen, m):", {k: round(v, 3) for k, v in piksel.items()})
    return [BrightHavuz(egit, 0.55, Path(a.dis)), XbdHavuz(xl, 0.45)]


# ---------------------------------------------------------------- ana
def main(argv=None, havuz_kur=havuz_kur, ad="temiz"):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--ornek", type=int, default=2000)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--lr_govde", type=float, default=1e-5)
    ap.add_argument("--karolar", default=str(ROOT / "data/bright/karolar.csv"))
    ap.add_argument("--dis", default=str(DIS))
    ap.add_argument("--adim", type=int, default=None, help="duman testi: epoch basina adim, 1 epoch")
    ap.add_argument("--kaydetme", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    out = Path(a.out or ROOT / "checkpoints" / "{}_seed{}.pth".format(ad, a.seed))
    cikti_denetle(out, a.kaydetme)
    devam = out.with_name(out.stem + "_devam.pt")
    from dr.temiz_model import TemizModel
    torch.manual_seed(a.seed)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    t0 = time.time()
    havuzlar = havuz_kur(a)
    for h in havuzlar:
        print("havuz {:18s} {:5d} karo | enkazli {:4d} | agirlik {:.2f}".format(h.ad, h.n, len(h.pozitif), h.agirlik))
    isl = islahiye_hazirla(a.karolar, Path(a.dis))
    print("dogrulama Islahiye {} karo | yukleme {:.0f} sn".format(len(isl), time.time() - t0), flush=True)

    adim_ep = a.adim or a.ornek // a.batch
    epochs = 1 if a.adim else a.epochs
    model = TemizModel("imagenet").to(dev)
    opt = torch.optim.Adam(model.gruplar(a.lr, a.lr_govde))
    plan = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs * adim_ep)
    scaler = torch.amp.GradScaler(enabled=dev == "cuda")
    puanlar, pmaxlar, onceki, secilen, ilk = [], [], None, None, 1
    log = ROOT / "logs" / "train_{}{}.csv".format(out.stem, "_duman" if a.kaydetme else "")
    log.parent.mkdir(exist_ok=True); out.parent.mkdir(exist_ok=True)
    if devam.exists() and not a.kaydetme:
        d = torch.load(devam, map_location="cpu", weights_only=False)  # kendi yazdigimiz dosya
        model.load_state_dict(d["model"]); opt.load_state_dict(d["opt"]); plan.load_state_dict(d["plan"])
        scaler.load_state_dict(d["scaler"])
        puanlar, pmaxlar, onceki, secilen, ilk = d["puanlar"], d["pmaxlar"], d["model"], d["secilen"], d["epoch"] + 1
        print("kaldigi yerden suruyor: epoch {}".format(ilk), flush=True)
        satirlar = open(log).read().splitlines()[:ilk]  # yarim kalan epoch'un satiri varsa at
    else:
        satirlar = ["epoch,train_loss,enkazli_ort,ms_dice_ort,ms_dice_sahneler,maskesiz_dice,pmax,sure_s"]
    durum = 0
    with open(log, "w") as f:
        f.write("\n".join(satirlar) + "\n"); f.flush()
        for ep in range(ilk, epochs + 1):
            t1 = time.time(); model.train(); top = 0.0; n_enk = 0
            for i, (x, y, g, n) in enumerate(gruplar(havuzlar, a.seed, ep, adim_ep, dev, a.batch), 1):
                with torch.autocast(dev, enabled=dev == "cuda"):
                    lo = model(x)
                loss = toplam_kayip(lo.float(), y, g)
                opt.zero_grad(set_to_none=True)
                scaler.scale(loss).backward(); scaler.step(opt); scaler.update(); plan.step()
                top += loss.item(); n_enk += n
                if ep == ilk and i == 100:
                    s = (time.time() - t1) / 100
                    print("SURE: ilk 100 adim {:.0f} sn | epoch ~{:.0f} sn (dogrulama haric) | tohum basina ~{:.0f} dk".format(
                        100 * s, s * adim_ep, s * adim_ep * epochs / 60), flush=True)
            puan, sahne, genel, pmax = dogrula(model, isl, dev)
            puanlar.append(puan); pmaxlar.append(pmax)
            simdiki, isaret = kopya(model), ""
            if len(puanlar) >= 3:
                e, o = pencere_sec(puanlar)
                if e == ep - 1:  # en iyi pencere simdi bitti: ortasi onceki epoch
                    secilen, isaret = {"epoch": e, "puan": o, "model": onceki}, "  <- secilen: epoch {} ({:.4f})".format(e, o)
            onceki = simdiki
            f.write("{},{:.5f},{:.2f},{:.4f},{},{:.4f},{:.3f},{:.0f}\n".format(ep, top / adim_ep, n_enk / adim_ep, puan,
                    " ".join("{:.4f}".format(v) for v in sahne.values()), genel, pmax, time.time() - t1)); f.flush()
            print("ep {:2d} | kayip {:.4f} | enkazli/grup {:.2f} | MS maskeli Dice {:.4f} [{}] | maskesiz {:.4f} | pmax {:.3f} | {:.0f} sn{}".format(
                ep, top / adim_ep, n_enk / adim_ep, puan, " ".join("{:.3f}".format(v) for v in sahne.values()), genel, pmax,
                time.time() - t1, isaret), flush=True)
            if not a.kaydetme:
                gecici = devam.with_suffix(".tmp")
                torch.save({"epoch": ep, "model": simdiki, "opt": opt.state_dict(), "plan": plan.state_dict(),
                            "scaler": scaler.state_dict(), "puanlar": puanlar, "pmaxlar": pmaxlar, "secilen": secilen}, gecici)
                os.replace(gecici, devam)
            if len(pmaxlar) >= COKUS_EPOCH and max(pmaxlar[-COKUS_EPOCH:]) < COKUS_ESIK:
                print("COKUS: en buyuk olasilik {} epoch ust uste {} altinda; tohum durduruldu".format(COKUS_EPOCH, COKUS_ESIK))
                durum, out = 3, out.with_name(out.stem + "_cokus.pth")
                break
    if a.kaydetme or secilen is None:
        print("Bitti | model kaydedilmedi", flush=True)
    else:
        cikti_denetle(out)
        torch.save(secilen["model"], out)
        print("Bitti | secilen epoch {} | 3 epoch ortalamasi {:.4f} | {}".format(secilen["epoch"], secilen["puan"], out), flush=True)
    devam.unlink(missing_ok=True) if not a.kaydetme else None
    return durum


if __name__ == "__main__":
    sys.exit(main())
