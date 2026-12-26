"""Hafif simulatorde sinav / gelistirme kosusu.

  ./py -m araclar.sinav S1 1000 10 --sinav 1     -> sonuclar/S1_hafif.csv'ye ekler (sinav)
  ./py -m araclar.sinav S2 0 40                  -> gelistirme; logs/gelistirme_S2.csv
"""
import argparse
import csv
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from beyin.haritalar import KOK

ALAN = ["sinav", "tohum", "harita", "tur", "bosluk_m", "vardi", "carpti", "yol_disi", "sure_sn", "yol_m", "en_yakin_m", "en_cok_tasma_m",
        "sapma_p95_m", "bildirim", "bitis", "olaylar"]


def tek(a):
    asama, tohum, sinav, resim = a
    from araclar.kosu import kos
    from araclar.senaryo import senaryo
    from beyin.arac import AracOlcu
    from beyin.haritalar import yukle
    from beyin.karar import Beyin
    from sim_hafif.sim import HafifSim
    t = time.time()
    arac = AracOlcu()
    sn = senaryo(asama, tohum, arac=arac)
    h = yukle(sn["harita"])
    sim = HafifSim(arac, *sn["A"], engeller=sn["engeller"], tohum=tohum)
    b = Beyin(h, arac, sn["B"])
    kayit = [] if resim else None
    try:
        r = kos(sim, b, kayit=kayit)
    except Exception as e:                                        # program hatasi = basarisiz yolculuk
        import traceback
        traceback.print_exc()
        r = {"vardi": 0, "bitis": "HATA %s: %s" % (type(e).__name__, e)}
    if resim and kayit:
        from araclar.ciz import ozet
        ozet(os.path.join(KOK, "logs", "%s_%d.png" % (asama, tohum)), kayit, h, arac, sn, "%s tohum %d: %s" % (asama, tohum, r["bitis"]))
    r.update(sinav=sinav or "", tohum=tohum, harita=sn["harita"], tur=sn["tur"], bosluk_m=sn["bosluk"],
             olaylar=" ".join("%s@%.0f" % (o["olay"], o["t"]) for o in b.olay))
    r["_sn"] = time.time() - t
    return r


def tablo(R):
    print("%6s %-9s %-15s %6s | %5s %6s %7s %7s %7s | %s" % ("tohum", "harita", "engel", "boşluk", "vardı", "süre", "yol", "yakın", "taşma", "bitiş"))
    for r in R:
        print("%6s %-9s %-15s %6s | %5s %6s %7s %7s %7s | %s  [%s]" % (r["tohum"], r["harita"], r["tur"], r["bosluk_m"], r["vardi"], r.get("sure_sn", ""),
              r.get("yol_m", ""), r.get("en_yakin_m", ""), r.get("en_cok_tasma_m", ""), r["bitis"], r["olaylar"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("asama")
    ap.add_argument("ilk", type=int)
    ap.add_argument("adet", type=int)
    ap.add_argument("--sinav", type=int, default=0, help="kacinci sinav (1-3); verilmezse gelistirme")
    ap.add_argument("--resim", action="store_true")
    ap.add_argument("--genis", action="store_true", help="sinavdan ayri, cok senaryolu olcum: sonuclar/<asama>_hafif_genis.csv")
    a = ap.parse_args()
    if (a.ilk >= 1000) != bool(a.sinav):
        sys.exit("Tohum 1000+ yalniz --sinav ile kosulur; gelistirme 0-99")
    is_ = [(a.asama, t, a.sinav, a.resim) for t in range(a.ilk, a.ilk + a.adet)]
    t = time.time()
    with ProcessPoolExecutor(int(os.environ.get("SUREC", 12))) as h:
        R = list(h.map(tek, is_))
    yol = os.path.join(KOK, "sonuclar", a.asama + ("_hafif_genis.csv" if a.genis else "_hafif.csv")) if a.sinav else os.path.join(KOK, "logs", "gelistirme_%s.csv" % a.asama)
    yeni = not os.path.exists(yol) or not a.sinav
    with open(yol, "a" if a.sinav else "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ALAN, extrasaction="ignore")
        if yeni:
            w.writeheader()
        w.writerows(R)
    tablo(R)
    print("%s: %d / %d vardi | %.0f sn (en uzun %.0f) | %s" % (a.asama, sum(r["vardi"] for r in R), len(R), time.time() - t, max(r["_sn"] for r in R), yol))


if __name__ == "__main__":
    main()
