"""Adim 6a: BRIGHT Turkiye karolarini sehre/role ayirir, kontrol resmini ve piksel boylarini uretir.

Kullanim:
  LC_ALL=C python -m scripts.bright_hazirla --dis ~/dis_repolar/quake-damage-tr [--kontrol]

Girdi (dis repo, quake-damage-tr betikleriyle uretilir):
  data/interim/bright_turkey_tiles.csv           inspect_bright.py (sinirlar, piksel boyu, sinif sayilari)
  data/processed/turkey_optical/alignment_log.csv align_post_event.py (hizalama kaynagi, karar)
  data/raw/bright/{pre-event,target}/             BRIGHT oncesi goruntu + etiket
  data/processed/turkey_optical/post-event-optical/ Maxar deprem sonrasi, BRIGHT izgarasinda
Cikti:
  data/bright/karolar.csv   (git disi) karo, sehir, rol, sinirlar, sinif piksel sayilari, hizalama
  outputs/bright_kontrol.png  enkazli 12 karo, enkaz siniri kirmizi
"""
import argparse
import csv
import glob
import random
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from dr.bright import ENKAZ, rol, sehir

ROOT = Path(__file__).resolve().parents[1]
BEKLENEN = {  # gorev karti 6a madde 8: (karo, enkazli karo)
    "Kahramanmaras": (160, 67), "Islahiye": (125, 34), "Antakya": (130, 80),
    "Osmaniye": (179, 38), "Gaziantep": (180, 1), "Adiyaman_Malatya": (339, 125),
}
TEST_MAXAR = ["inputs/maxar_2022-07-26_10300100D797E100.tif", "inputs/maxar_2023-02-11_10300100E19A4400.tif"]


def oku_csv(p):
    with open(p) as f:
        return list(csv.DictReader(f))


def karo_tablosu(dis):
    tablo = oku_csv(dis / "data/interim/bright_turkey_tiles.csv")
    hiz_p = dis / "data/processed/turkey_optical/alignment_log.csv"
    hiz = {r["tile"]: r for r in oku_csv(hiz_p)} if hiz_p.exists() else {}
    post_dir = dis / "data/processed/turkey_optical/post-event-optical"
    satirlar = []
    for r in tablo:
        w, s = float(r["west"]), float(r["south"])
        h = hiz.get(r["tile"], {})
        post = post_dir / "{}_post_disaster.tif".format(r["tile"])
        satirlar.append({
            "tile": r["tile"], "sehir": sehir(w, s), "rol": rol(w, s),
            "west": w, "south": s, "east": float(r["east"]), "north": float(r["north"]),
            "res_x": float(r["res_x"]), "res_y": float(r["res_y"]),
            "px_intact": int(r.get("intact", 0) or 0), "px_damaged": int(r.get("damaged", 0) or 0),
            "px_destroyed": int(r.get("destroyed", 0) or 0),
            "enkazli": int(int(r.get("destroyed", 0) or 0) > 0),
            "hizalama": h.get("source", "getirilmedi"), "catalog_id": h.get("catalog_id", ""),
            "post_var": int(post.exists()),
        })
    return satirlar


def kullanilabilir(r):
    return r["post_var"] == 1 and r["hizalama"] not in ("rejected", "getirilmedi")


def sehir_ozeti(satirlar):
    """Kullanilan sehirlerde sayim: Maxar goruntusu olan ve hizalamasi reddedilmemis karolar.
    Adiyaman/Malatya icin Maxar getirilmedi (ilk denemede yok); orada ham BRIGHT sayisi karsilastirilir."""
    say = defaultdict(lambda: [0, 0, 0, 0])  # ham karo, ham enkazli, kullanilabilir karo, kullanilabilir enkazli
    for r in satirlar:
        a = say[r["sehir"]]
        a[0] += 1; a[1] += r["enkazli"]
        if kullanilabilir(r):
            a[2] += 1; a[3] += r["enkazli"]
    tutuyor = True
    print("{:18s} {:10s} {:>9s} {:>14s} {:>9s}".format("sehir", "rol", "ham", "kullanilabilir", "beklenen"))
    for ad in list(BEKLENEN) + sorted(set(say) - set(BEKLENEN)):
        hk, he, kk, ke = say.get(ad, [0, 0, 0, 0])
        b = BEKLENEN.get(ad)
        karsi = (hk, he) if rol_ad(ad) == "yok" else (kk, ke)
        ok = b is None or karsi == b
        tutuyor &= ok
        print("{:18s} {:10s} {:>9s} {:>14s} {:>9s}{}".format(
            ad, rol_ad(ad), "{}/{}".format(hk, he), "{}/{}".format(kk, ke), "{}/{}".format(*b) if b else "-",
            "" if ok else "  <-- TUTMUYOR"))
    fark = [r["tile"] for r in satirlar if rol_ad(r["sehir"]) != "yok" and not kullanilabilir(r)]
    print("kullanilan sehirlerde dislanan karo:", fark or "yok")
    print("toplam karo:", len(satirlar), "| sayilar", "TUTUYOR" if tutuyor else "TUTMUYOR")
    return tutuyor


def rol_ad(ad):
    from dr.bright import ROLLER
    return ROLLER.get(ad, "yok")


def hizalama_ozeti(satirlar):
    print("hizalama kaynagi (sehir x kaynak):")
    c = Counter((r["sehir"], r["hizalama"]) for r in satirlar)
    kaynaklar = sorted({k for _, k in c})
    print("  {:18s} ".format("") + " ".join("{:>14s}".format(k) for k in kaynaklar))
    for ad in sorted({s for s, _ in c}):
        print("  {:18s} ".format(ad) + " ".join("{:14d}".format(c.get((ad, k), 0)) for k in kaynaklar))


def piksel_boylari(satirlar):
    import rasterio
    test = []
    for f in TEST_MAXAR:
        with rasterio.open(ROOT / f) as s:
            print("Maxar test {}: {} m, {}".format(Path(f).name, round(s.res[0], 4), s.crs))
            test.append(s.res[0])
    t = float(np.median(test))
    print("BRIGHT piksel boyu, sehir basina (m, UTM 37N) ve test goruntusune gore fark:")
    for ad in sorted({r["sehir"] for r in satirlar}):
        rx = sorted({round(r["res_x"], 4) for r in satirlar if r["sehir"] == ad})
        for v in rx:
            n = sum(1 for r in satirlar if r["sehir"] == ad and round(r["res_x"], 4) == v)
            fark = abs(v - t) / t
            print("  {:18s} {:.4f} m x{:3d} karo | fark %{:4.1f} -> {}".format(
                ad, v, n, 100 * fark, "olcekle (x{:.4f})".format(v / t) if fark > 0.10 else "olcekleme gerekmez"))
    return t


def sinir(m, kalinlik=3):
    from scipy import ndimage
    m = m.astype(bool)
    s = m & ~ndimage.binary_erosion(m)
    return ndimage.binary_dilation(s, iterations=kalinlik)


def kontrol_resmi(satirlar, dis, cikti, adet=4, en_az_piksel=1000, tohum=0):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import rasterio
    post_dir = dis / "data/processed/turkey_optical/post-event-optical"
    rnd = random.Random(tohum)
    secim = []
    for ad in ("Antakya", "Osmaniye", "Islahiye"):
        aday = sorted([r for r in satirlar if r["sehir"] == ad and r["post_var"] and r["px_destroyed"] >= en_az_piksel],
                      key=lambda r: r["tile"])
        secim += [(ad, r) for r in rnd.sample(aday, min(adet, len(aday)))]
    fig, axs = plt.subplots(3, 4, figsize=(20, 15.6))
    for ax in axs.flat:
        ax.axis("off")
    for ax, (ad, r) in zip(axs.flat, secim):
        with rasterio.open(post_dir / "{}_post_disaster.tif".format(r["tile"])) as s:
            img = np.moveaxis(s.read([1, 2, 3]), 0, -1).copy()
        with rasterio.open(dis / "data/raw/bright/target/{}_building_damage.tif".format(r["tile"])) as s:
            m = s.read(1)
        img[sinir((m == 1) | (m == 2), 1)] = (0, 255, 255)
        img[sinir(m == ENKAZ, 3)] = (255, 0, 0)
        ax.imshow(img)
        ax.set_title("{} | {} | {} | enkaz px {}".format(ad, r["tile"].split("_")[1], r["hizalama"], r["px_destroyed"]), fontsize=10)
    fig.suptitle("BRIGHT etiketi (kirmizi: yikilmis=3, camgobegi: saglam/hasarli bina) + Maxar deprem sonrasi "
                 "(hizalanmis). Secim: sehir basina rastgele {} enkazli karo (enkaz >= {} px, tohum {}). "
                 "Imagery: Maxar Open Data (CC BY-NC 4.0); labels: BRIGHT (Chen et al., 2025)".format(adet, en_az_piksel, tohum),
                 fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    Path(cikti).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(cikti, dpi=80)
    print("kontrol resmi:", Path(cikti).resolve(), "|", len(secim), "karo")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dis", default=str(Path.home() / "dis_repolar/quake-damage-tr"))
    ap.add_argument("--cikti", default=str(ROOT / "data/bright/karolar.csv"))
    ap.add_argument("--kontrol", action="store_true")
    a = ap.parse_args(argv)
    dis = Path(a.dis).expanduser()
    satirlar = karo_tablosu(dis)
    tutuyor = sehir_ozeti(satirlar)
    hizalama_ozeti(satirlar)
    piksel_boylari(satirlar)
    Path(a.cikti).parent.mkdir(parents=True, exist_ok=True)
    with open(a.cikti, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0]))
        w.writeheader()
        w.writerows(satirlar)
    print("yazildi:", a.cikti)
    if a.kontrol:
        kontrol_resmi(satirlar, dis, ROOT / "outputs/bright_kontrol.png")
    return 0 if tutuyor else 2


if __name__ == "__main__":
    raise SystemExit(main())
