"""Asama 9: konum hatasi varken yolculuk, duzeltme acik / kapali (hafif simulator).

  ./py -m araclar.konum_sinav 0 20                    gelistirme -> logs/gelistirme_konum.csv
  ./py -m araclar.konum_sinav 2000 20 --sinav 1       sinav -> sonuclar/konum_hafif.csv
  ... --yalniz S2:sabit:0.6 --acik                    tek satir
"""
import argparse
import csv
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from araclar.istatistik import topla
from beyin.haritalar import KOK

SATIR = [("S1", "sabit", 0.6, 20, 18), ("S2", "sabit", 0.6, 20, 18), ("S3", "sabit", 0.6, 10, 8), ("S2", "sabit", 1.0, 20, 16), ("S2", "gezen", 0.6, 20, 16), ("S2", "sabit", 0.0, 20, 19)]
ALAN = ["sinav", "ayar", "asama", "hata", "hata_m", "duzeltme", "tohum", "harita", "vardi", "carpti", "yol_disi", "en_cok_tasma_m", "yan_hata_ort_m", "yan_hata_p95_m", "sure_sn", "bitis", "olaylar"]


def tek(a):
    asama, tur, m, tohum, acik, sinav = a[:6]
    from beyin import ayar as AY
    ay = getattr(AY, a[6] if len(a) > 6 else "TUR1")
    import math
    from araclar.konum_hatasi import yap
    from araclar.kosu import kos
    from araclar.senaryo import senaryo
    from beyin.arac import AracOlcu
    from beyin.haritalar import yukle
    from beyin.karar import Beyin
    from sim_hafif.sim import HafifSim
    arac = AracOlcu()
    sn = senaryo(asama, tohum, arac=arac)
    h = yukle(sn["harita"])
    b = Beyin(h, arac, sn["B"], konum_duzelt=acik, ayar=ay)
    H, yan, onc = yap(tur, m, tohum), [], [None]

    def hata(g):
        # yalniz olcum: beynin (bir onceki adimda) sandigi yer ile gercek yer arasindaki YAN fark
        q = H(g) if H else g
        p = b.konum.poz if acik else (q.x, q.y)
        e = onc[0] if acik else g
        if p and e:
            yan.append(abs(-(p[0] - e.x) * math.sin(e.aci) + (p[1] - e.y) * math.cos(e.aci)))
        onc[0] = g
        return q
    try:
        r = kos(HafifSim(arac, *sn["A"], engeller=sn["engeller"], tohum=tohum, kaldirim=h), b, hata=hata)
    except Exception as e:
        import traceback
        traceback.print_exc()
        r = {"vardi": 0, "carpti": 0, "yol_disi": 0, "bitis": "HATA %s: %s" % (type(e).__name__, e)}
    y = yan[25:] or [0.0]
    r.update(sinav=sinav or "", ayar=a[6] if len(a) > 6 else "TUR1", asama=asama, hata=tur, hata_m=m, duzeltme="açık" if acik else "kapalı", tohum=tohum, harita=sn["harita"], yan_hata_ort_m=round(float(np.mean(y)), 2),
             yan_hata_p95_m=round(float(np.percentile(y, 95)), 2), olaylar=" ".join("%s@%.0f" % (o["olay"], o["t"]) for o in b.olay))
    return r


def ozet(R, satir=SATIR):
    print("| Sınav | Konum hatası | Düzeltme kapalı | Düzeltme açık | Ölçüt | Çarpma (açık) | Yana hata ort./p95 (kapalı → açık, m) |\n|---|---|---|---|---|---|---|")
    for a, t, m, n, o in satir:
        q = {d: [r for r in R if (r["asama"], r["hata"], float(r["hata_m"]), r["duzeltme"]) == (a, t, m, d)] for d in ("kapalı", "açık")}
        if not q["açık"]:
            continue
        s = lambda L: "%d/%d" % (sum(int(r["vardi"]) for r in L), len(L)) if L else "–"
        y = lambda L: "%.2f/%.2f" % (np.mean([float(r["yan_hata_ort_m"]) for r in L]), np.mean([float(r["yan_hata_p95_m"]) for r in L])) if L else "–"
        print("| %s | %s | %s | %s | %d/%d | %d | %s → %s |" % (a, "gezen %.1f m + 0,5°" % m if t == "gezen" else "%.1f m" % m, s(q["kapalı"]), s(q["açık"]), o, n, sum(int(r["carpti"]) for r in q["açık"]), y(q["kapalı"]), y(q["açık"])))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ilk", type=int)
    ap.add_argument("adet", type=int, help="20'lik satirlar icin; S3 yarisi")
    ap.add_argument("--sinav", type=int, default=0)
    ap.add_argument("--yalniz", default="")
    ap.add_argument("--ayar", default="TUR1")
    ap.add_argument("--acik", action="store_true", help="yalniz duzeltme acik")
    a = ap.parse_args()
    if (a.ilk >= 1000) != bool(a.sinav):
        sys.exit("Tohum 1000+ yalniz --sinav ile kosulur; gelistirme 0-99")
    S = [s for s in SATIR if not a.yalniz or "%s:%s:%s" % s[:3] in a.yalniz.split(",")]
    is_ = [(s[0], s[1], s[2], t, k, a.sinav, a.ayar) for s in S for t in range(a.ilk, a.ilk + a.adet * s[3] // 20) for k in ((True,) if a.acik else (True, False))]
    t = time.time()
    with ProcessPoolExecutor(int(os.environ.get("SUREC", 12))) as h:
        R = topla(h, tek, is_)
    yol = os.path.join(KOK, "sonuclar", "konum_hafif.csv") if a.sinav else os.path.join(KOK, "logs", "gelistirme_konum.csv")
    yeni = not a.sinav or not os.path.exists(yol)
    with open(yol, "w" if yeni else "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ALAN, extrasaction="ignore")
        if yeni:
            w.writeheader()
        w.writerows(R)
    ozet(R, S)
    for r in R:
        if r["duzeltme"] == "açık" and not r["vardi"]:
            print("KALDI", {k: r.get(k) for k in ALAN[1:]})
    print("%.0f sn | %s" % (time.time() - t, yol))


if __name__ == "__main__":
    main()
