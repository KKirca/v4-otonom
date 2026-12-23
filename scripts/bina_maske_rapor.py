"""Adim 6 bina maskesi tablolari: outputs/bina_maske/{olcum,harita}.npz -> Markdown (stdout).

Secim kurallari docs/ADIM6_BINA_MASKESI.md bolum 0'da (olcumden once yazildi).
Kullanim: LC_ALL=C python -m scripts.bina_maske_rapor > logs/bina_maske_rapor.md
"""
import itertools
from pathlib import Path

import numpy as np

from dr import teshis as T

ROOT = Path(__file__).resolve().parents[1]
CIKTI = ROOT / "outputs" / "bina_maske"
GERCEK = ["osm_20230205", "osm_20230220", "osm_bugun", "ms"]
PAYLAR = ["0", "3", "5"]
ORTUSME_ESIK = 0.30


def f(x, n=3):
    return "–" if x is None or (isinstance(x, float) and np.isnan(x)) else "{:.{}f}".format(x, n).replace(".", ",")


def tablo(baslik, satirlar):
    out = ["| " + " | ".join(baslik) + " |", "|" + "---|" * len(baslik)]
    return "\n".join(out + ["| " + " | ".join(str(x) for x in s) + " |" for s in satirlar])


def main():
    d = np.load(CIKTI / "olcum.npz")
    hz = np.load(CIKTI / "harita.npz")
    M, V, E = list(d["modeller"]), list(d["varyantlar"]), d["esikler"]
    j5 = int(np.flatnonzero(np.isclose(E, 0.5))[0])
    sayim, toplam, sahne = d["sayim"], d["toplam"], d["sahne"]
    sahneler = list(dict.fromkeys(sahne))
    bina, bina_p, bk = d["bina"], d["bina_p"], d["bina_karo"]
    iyi = bina[:, 2] >= T.BINA_KAPSAMA
    bsahne = sahne[bk]

    def piks(mi, vi, m=None):
        m = np.ones(len(sahne), bool) if m is None else m
        return T.piksel_puan(sayim[mi, vi, m].sum(0), toplam[m].sum(0))

    def bina_pr(mi, vi, sel=None):
        s = iyi if sel is None else iyi & sel
        b = np.stack([bina[s, 0], bina_p[mi, vi, s]], 1)
        return T.bina_puan(b)

    # ---------------- 1) haritalar
    print("# Adim 6 bina maskesi tablolari (otomatik; scripts/bina_maske_rapor.py)\n")
    print("## Harita ile BRIGHT karsilastirmasi\n")
    rows = []
    sinif = None
    for h in GERCEK:
        o0, o3 = hz["ort0_" + h], hz["ort3_" + h]
        if sinif is None:
            sinif, kap = o0[:, 0], o0[:, 1]
        g = kap >= T.BINA_KAPSAMA
        var0, var3 = o0[:, 3] >= ORTUSME_ESIK, o3[:, 3] >= ORTUSME_ESIK
        uz = hz["uzak_" + h][g & var0]
        ky = hz["kayma_" + h]; ky = ky[~np.isnan(ky[:, 0])]
        kb = np.hypot(ky[:, 0], ky[:, 1]) if len(ky) else np.array([np.nan])
        pxh = hz["harita_px"][GERCEK.index(h)]
        rows.append([h, "%" + f(100 * var0[g].mean(), 1), "%" + f(100 * var3[g].mean(), 1),
                     "%" + f(100 * var0[g & (sinif == 3)].mean(), 1), "%" + f(100 * var3[g & (sinif == 3)].mean(), 1),
                     "%" + f(100 * var0[g & (sinif == 2)].mean(), 1),
                     f(np.nanmedian(uz), 2) + " / " + f(np.nanmean(uz), 2),
                     "{} karo; {} / {}".format(len(ky), f(np.median(kb), 2), f(np.mean(kb), 2)),
                     "%" + f(100 * pxh[0] / max(pxh.sum(), 1), 1)])
    print("BRIGHT binasi (alaninin yarisi Maxar'da): toplam {}, saglam {}, hasarli {}, enkaz {}.\n".format(
        int((kap >= T.BINA_KAPSAMA).sum()), *[int(((kap >= T.BINA_KAPSAMA) & (sinif == k)).sum()) for k in (1, 2, 3)]))
    print(tablo(["harita", "BRIGHT binasi var (pay 0)", "var (pay 3 m)", "ENKAZ binasi var (pay 0)",
                 "enkaz var (pay 3 m)", "hasarli var (pay 0)", "bina merkezi uzakligi m (medyan / ort.)",
                 "karo kaymasi m (medyan / ort.)", "harita pikselinin BRIGHT bina disi payi"], rows), "\n")
    # yikik binalar bugun silinmis mi (geometri ve OSM kimligi ile)
    a0, a3, b0 = hz["ort0_osm_20230220"], hz["ort3_osm_20230220"], hz["ort0_osm_bugun"]
    g = (kap >= T.BINA_KAPSAMA)
    rows = []
    for ad, k in (("enkaz", 3), ("hasarli", 2), ("saglam", 1)):
        s = g & (sinif == k) & (a0[:, 3] >= ORTUSME_ESIK)
        yok = s & (b0[:, 3] < ORTUSME_ESIK)
        id20, idb = hz["osmid_osm_20230220"], set(hz["osmid_osm_bugun"]) - {""}
        idyok = s & np.array([x != "" and x not in idb for x in id20])
        rows.append([ad, int(s.sum()), "{} (%{})".format(int(yok.sum()), f(100 * yok.sum() / max(s.sum(), 1), 1)),
                     "{} (%{})".format(int(idyok.sum()), f(100 * idyok.sum() / max(s.sum(), 1), 1))])
    print("Bugunku OSM'den silinme: 2023-02-20 haritasinda olan (ortusme >= %30) BRIGHT binalari bugun yok mu?\n")
    print(tablo(["BRIGHT sinifi", "2023-02-20'de var", "bugun geometri olarak yok", "eslesen OSM kimligi bugun yok"],
                rows), "\n")

    # ---------------- 2) @0,5 tablo
    print("## Piksel Dice / P / R @0,5 ve bina duzeyi P / R @0,5\n")
    rows = []
    for v in V:
        vi = V.index(v)
        r = [v]
        for mi in range(len(M)):
            dc, pr, rc = piks(mi, vi)
            b = bina_pr(mi, vi)
            r.append("{} ({}/{}) | b {}/{}".format(f(dc[j5]), f(pr[j5], 2), f(rc[j5], 2), f(b["precision"][j5], 2),
                                                    f(b["recall"][j5], 2)))
        rows.append(r)
    print("Hucre: piksel Dice (P/R) | bina P/R.\n")
    print(tablo(["maske_pay(m)"] + M, rows), "\n")

    # ---------------- 3) sahne disi secim
    def sec(mler, vler, s):
        m = sahne == s
        en = (-1, None)
        for mi, vi in itertools.product(mler, vler):
            dc = piks(mi, vi, m)[0]
            k = int(np.argmax(dc))
            if dc[k] > en[0]:
                en = (dc[k], (mi, vi, k))
        mi, vi, k = en[1]
        dc, pr, rc = piks(mi, vi, ~m)
        b = bina_pr(mi, vi, bsahne != s)
        return dict(sec_dice=en[0], mi=mi, vi=vi, k=k, dice=dc[k], p=pr[k], r=rc[k],
                    bp=b["precision"][k], br=b["recall"][k], bf=b["f1"][k])

    def kat(mler, vler):
        return [sec(mler, vler, s) for s in sahneler]

    def ozet(ks):
        return f(np.mean([k["dice"] for k in ks]))

    gv = [V.index("{}_{}".format(h, p)) for h in GERCEK for p in PAYLAR]
    bv = [V.index("bright_" + p) for p in PAYLAR]
    print("## Sahne disi secim\n")
    print("Sahneler: " + ", ".join(sahneler) + "\n")
    rows = []
    for mi, mad in enumerate(M):
        for ad, vler in [("maskesiz", [V.index("maskesiz")])] + [(h, [V.index("{}_{}".format(h, p)) for p in PAYLAR])
                                                                  for h in GERCEK] + \
                [("BRIGHT disi 4 harita", gv), ("bright (tavan)", bv)]:
            ks = kat([mi], vler)
            rows.append([mad, ad, ozet(ks)] + ["{} @{} → {} (P {} / R {}; bina P {} / R {})".format(
                V[k["vi"]], f(E[k["k"]], 2), f(k["dice"]), f(k["p"], 2), f(k["r"], 2), f(k["bp"], 2), f(k["br"], 2))
                for k in ks])
    print(tablo(["model", "harita secenekleri", "sahne disi Dice ort."] + ["secim " + s[-4:] + ": secilen → diger iki sahne"
                                                                            for s in sahneler], rows), "\n")
    ks = kat(range(len(M)), gv)
    print("### OLCUT (model + harita + pay + esik secim sahnesinde)\n")
    for s, k in zip(sahneler, ks):
        print("- secim {}: {} / {} @{} (secim sahnesi Dice {}) → diger iki sahne Dice {} (P {} / R {}); bina P {} / R {} / F1 {}".format(
            s, M[k["mi"]], V[k["vi"]], f(E[k["k"]], 2), f(k["sec_dice"]), f(k["dice"]), f(k["p"]), f(k["r"]),
            f(k["bp"]), f(k["br"]), f(k["bf"])))
    ort = np.mean([k["dice"] for k in ks])
    print("\n**Sahne disi Dice ortalamasi: {} → {}**\n".format(f(ort), "MASKE YETERLI" if ort >= 0.25 else "MASKE YETERSIZ"))
    kb = kat(range(len(M)), bv)
    print("Ayni secim BRIGHT maskesiyle (tavan): {}\n".format(ozet(kb)))


if __name__ == "__main__":
    main()
