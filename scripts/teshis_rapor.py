"""Adim 6 teshis tablolari: outputs/teshis/*.npz -> Markdown tablolar (stdout) + outputs/teshis/esik_taramasi.csv.

Esik secimi:
  - "sahne disi": esik Islahiye'nin BIR Maxar sahnesinde secilir (en yuksek Dice), diger iki sahnede olculur.
  - "Isl. esigi -> KATE": esik tum Islahiye'de secilir, KATE val'de olculur.
  - "iyimser": esik ayni veride secilip ayni veride olculur.
Kullanim: LC_ALL=C python -m scripts.teshis_rapor
"""
import csv
from pathlib import Path

import numpy as np

from dr import teshis as T
from scripts.teshis import CIKTI, ROOT, sahne_bilgisi

MODELLER = ["post_best", "bright_post_seed1", "bright_post_seed2", "bright_post_seed3", "bright_post_uzun_seed2", "d1_xbd_zero_shot"]
ETIKET_AD = ["bina disi", "saglam", "hasarli", "enkaz"]


def f(x, n=3):
    return "–" if x is None or (isinstance(x, float) and np.isnan(x)) else "{:.{}f}".format(x, n).replace(".", ",")


def tablo(baslik, satirlar):
    out = ["| " + " | ".join(baslik) + " |", "|" + "---|" * len(baslik)]
    out += ["| " + " | ".join(str(x) for x in s) + " |" for s in satirlar]
    return "\n".join(out)


def main():
    E = T.ESIKLER
    j5 = int(np.flatnonzero(np.isclose(E, 0.5))[0])
    satirlar = T.islahiye_satirlari(ROOT / "data/bright/karolar.csv")
    bilgi = sahne_bilgisi(satirlar)
    veri = {m: np.load(CIKTI / (m + ".npz")) for m in MODELLER if (CIKTI / (m + ".npz")).exists()}
    tiles = list(next(iter(veri.values()))["tiles"])
    sahne = np.array([bilgi[t][0] for t in tiles])
    sahneler = sorted(set(sahne), key=lambda s: bilgi[tiles[list(sahne).index(s)]][2])
    print("# Adim 6 teshis tablolari (otomatik; scripts/teshis_rapor.py)\n")

    # --- sahne bilgisi
    rows = []
    d0 = next(iter(veri.values()))
    for s in sahneler:
        m = sahne == s
        acilar = [bilgi[t][2] for t, k in zip(tiles, m) if k]
        tot = d0["toplam"][m].sum(0)
        rows.append([s, bilgi[tiles[list(sahne).index(s)]][1], "{}–{}".format(f(min(acilar), 1), f(max(acilar), 1)),
                     int(m.sum()), int((d0["toplam"][m, 3] > 0).sum()), "%" + f(100 * tot[3] / (tot[0] + tot[1] + tot[3]), 3)])
    print("## Islahiye sahneleri\n")
    print(tablo(["sahne (catalog_id)", "tarih", "bakis acisi (off-nadir, °)", "karo", "enkazli karo",
                 "gecerli piksellerde enkaz"], rows), "\n")

    # --- 1) esik taramasi
    with open(CIKTI / "esik_taramasi.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["model", "veri", "esik", "dice", "precision", "recall"])
        for m, d in veri.items():
            for ad, st in [("islahiye", (d["sayim"].sum(0), d["toplam"].sum(0)))] + \
                    [("islahiye_" + sc, (d["sayim"][sahne == sc].sum(0), d["toplam"][sahne == sc].sum(0))) for sc in sahneler] + \
                    ([("kate_val", None)] if "kate_sayim" in d else []):
                if st is None:
                    ks, kt = d["kate_sayim"], d["kate_toplam"]
                    tp = ks[1].astype(float); fp = ks[0]; fn = kt[1] - tp
                    dice, pr, rc = 2 * tp / (2 * tp + fp + fn), tp / np.maximum(tp + fp, 1), tp / kt[1]
                else:
                    dice, pr, rc = T.piksel_puan(*st)
                for e, a, b, c in zip(E, dice, pr, rc):
                    w.writerow([m, ad, e, round(a, 5), round(b, 5), round(c, 5)])

    def isl(d, maske=None, maskeli=False):
        m = np.ones(len(tiles), bool) if maske is None else maske
        return T.piksel_puan(d["sayim"][m].sum(0), d["toplam"][m].sum(0), maskeli)

    def kate(d):
        ks, kt = d["kate_sayim"], d["kate_toplam"]
        tp = ks[1].astype(float); fp = ks[0]; fn = kt[1] - tp
        return 2 * tp / (2 * tp + fp + fn), tp / np.maximum(tp + fp, 1), tp / kt[1]

    print("## 1) Esik taramasi (0,10–0,95, adim 0,05)\n")
    print("Tam tarama: outputs/teshis/esik_taramasi.csv. 'sahne disi' satirinda esik bir sahnede secilip diger iki "
          "sahnede olculur. **iyimser** = esik ayni veride secilip olculdu.\n")
    rows = []
    for m, d in veri.items():
        dc, pr, rc = isl(d)
        jb = int(np.argmax(dc))
        sd = []
        for sc in sahneler:
            ja = int(np.argmax(isl(d, sahne == sc)[0]))
            ddis, pdis, rdis = isl(d, sahne != sc)
            sd.append("{} ({}→{})".format(f(ddis[ja]), "…" + sc[-4:], f(E[ja], 2)))
        r = [m, f(dc[j5]), f(pr[j5]), f(rc[j5])] + sd + ["{} @ {} (P {} / R {})".format(f(dc[jb]), f(E[jb], 2), f(pr[jb]), f(rc[jb]))]
        if "kate_sayim" in d:
            kd, kp, kr = kate(d)
            jk = int(np.argmax(kd))
            r += [f(kd[j5]), "{} @ {}".format(f(kd[jb]), f(E[jb], 2)), "{} @ {}".format(f(kd[jk]), f(E[jk], 2))]
        else:
            r += ["–", "–", "–"]
        rows.append(r)
    print(tablo(["model", "Isl. Dice @0,5", "P @0,5", "R @0,5"] +
                ["sahne disi Dice (secilen sahne→esik)"] * len(sahneler) +
                ["Isl. en iyi (**iyimser**)", "KATE val Dice @0,5", "KATE, Isl. esigiyle", "KATE en iyi (**iyimser**)"],
                rows), "\n")

    # sahne basina Dice @0,5
    rows = []
    for m, d in veri.items():
        rows.append([m] + ["{} (P {} / R {})".format(*(f(v[j5]) for v in isl(d, sahne == sc))) for sc in sahneler])
    print("Sahne basina Dice @0,5 (P / R):\n")
    print(tablo(["model"] + ["{} ({}°)".format("…" + sc[-4:], f(np.mean([bilgi[t][2] for t, k in zip(tiles, sahne == sc) if k]), 1))
                             for sc in sahneler], rows), "\n")

    # --- 2) yanlis alarm dagilimi
    print("## 2) Yanlis alarmlarin dagilimi (esik 0,5)\n")
    print("Yanlis alarm = etiketi 0 (bina disi) ya da 1 (saglam) olup p > 0,5 olan piksel. Hasarli (2) bina "
          "piksellerinde tahmin Dice'a girmez, ayrica gosterilir (yanlis alarm sayisina eklenmez).\n")
    rows = []
    for m, d in veri.items():
        s = d["sayim"][:, :, j5].sum(0); t = d["toplam"].sum(0)
        fp = s[0] + s[1]
        rows.append([m, "{:,}".format(int(fp)), "%" + f(100 * s[0] / fp, 1), "%" + f(100 * s[1] / fp, 1),
                     "{:,}".format(int(s[2])), "%" + f(100 * s[0] / t[0], 2), "%" + f(100 * s[1] / t[1], 2),
                     "%" + f(100 * s[2] / t[2], 2), "%" + f(100 * s[3] / t[3], 1)])
    print(tablo(["model", "yanlis alarm px", "bina disi payi", "saglam bina payi", "hasarli binada tahmin px",
                 "bina disi px'in isaretlenen orani", "saglam px'in isaretlenen orani",
                 "hasarli px'in isaretlenen orani", "enkaz px'in bulunan orani (recall)"], rows), "\n")
    rows = []
    for m, d in veri.items():
        r = [m]
        for sc in sahneler:
            s = d["sayim"][sahne == sc][:, :, j5].sum(0); t = d["toplam"][sahne == sc].sum(0)
            km2 = (t[0] + t[1] + t[2] + t[3]) * 0.30517578125 ** 2 / 1e6
            r.append("{:,} px; {} /km² bina disi %{}".format(int(s[0] + s[1]), "{:,.0f}".format((s[0] + s[1]) / km2),
                                                             f(100 * s[0] / max(s[0] + s[1], 1), 0)))
        rows.append(r)
    print("Sahneye (ve bakis acisina) gore yanlis alarm, esik 0,5 (px/km²: kapsanan alana gore yanlis alarm "
          "pikseli; alan 0,3052 m piksel boyuyla):\n")
    print(tablo(["model"] + ["{} ({}°)".format("…" + sc[-4:], f(np.mean([bilgi[t][2] for t, k in zip(tiles, sahne == sc) if k]), 1))
                             for sc in sahneler], rows), "\n")

    # --- 3) bina maskesi (ust sinir) ve bina duzeyi
    print("## 3) BRIGHT bina sinirlariyla maskeleme (UST SINIR) ve bina duzeyi\n")
    print("Tahmin BRIGHT bina maskesinin disinda sifirlanir. Gercek kullanimda bu sinirlar yok; OSM binalari "
          "gerekir. Bina = etiket>0 bileseni (4-komsu), sinif = cogunluk; bina 'enkaz' denir eger kapsanan "
          "piksellerinde ortalama p > esik. Alaninin yarisindan azi Maxar goruntusunde olan binalar cikarildi.\n")
    rows = []
    for m, d in veri.items():
        dc, pr, rc = isl(d, maskeli=True)
        jb = int(np.argmax(dc))
        b = d["bina"]; b = b[b[:, 2] >= T.BINA_KAPSAMA]
        bp = T.bina_puan(b)
        jbb = int(np.argmax(bp["f1"]))
        bk = d["bina_karo"][d["bina"][:, 2] >= T.BINA_KAPSAMA]
        sd = []
        for sc in sahneler:
            ins = np.isin(bk, np.flatnonzero(sahne == sc))
            ja = int(np.argmax(T.bina_puan(b[ins])["f1"]))
            o = T.bina_puan(b[~ins])
            sd.append("{} ({}→{})".format(f(o["f1"][ja]), "…" + sc[-4:], f(E[ja], 2)))
        rows.append([m, f(dc[j5]), "{} @ {}".format(f(dc[jb]), f(E[jb], 2)),
                     "{} / {} / {}".format(f(bp["precision"][j5]), f(bp["recall"][j5]), f(bp["f1"][j5])),
                     "{}/{}/{}".format(bp["tp"][j5], bp["fp"][j5], bp["hasarli_enkaz"][j5])] + sd +
                    ["{} @ {} (P {} / R {})".format(f(bp["f1"][jbb]), f(E[jbb], 2), f(bp["precision"][jbb]), f(bp["recall"][jbb]))])
    b = next(iter(veri.values()))["bina"]; bb = b[b[:, 2] >= T.BINA_KAPSAMA]
    print("Bina sayisi: toplam {}, kapsamasi yeterli {} (saglam {}, hasarli {}, enkaz {}).\n".format(
        len(b), len(bb), int((bb[:, 0] == 1).sum()), int((bb[:, 0] == 2).sum()), int((bb[:, 0] == 3).sum())))
    print(tablo(["model", "maskeli piksel Dice @0,5", "maskeli en iyi (**iyimser**)", "bina P / R / F1 @0,5",
                 "bina TP/FP/hasarli→enkaz @0,5"] + ["bina F1 sahne disi (secilen sahne→esik)"] * len(sahneler) +
                ["bina en iyi F1 (**iyimser**)"], rows), "\n")


if __name__ == "__main__":
    main()
