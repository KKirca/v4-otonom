"""Asama 10: cok sayida senaryo ve bozma deneyleri (hafif simulator).

  ./py -m araclar.saglamlik gelistirme 0 100                S1-S3, TUR1 ve TUR2 yan yana -> logs/saglamlik_gelistirme.csv
  ./py -m araclar.saglamlik sinav 20000 500 --sinav 1       -> sonuclar/saglamlik_hafif.csv
  ./py -m araclar.saglamlik gezen 20500 100 --sinav 1       gezen konum hatasi + duzeltme -> sonuclar/saglamlik_gezen.csv
  ./py -m araclar.saglamlik dongu 30000 100                 Asama 19: gezen konum hatasiyla 300 karisik senaryo -> logs/
  ./py -m araclar.saglamlik bozma 20600 50 --sinav 1        -> sonuclar/saglamlik_bozma.csv
"""
import argparse
import csv
import math
import os
import sys
import time
from collections import Counter, deque
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from araclar.istatistik import oran, sifir_ust, topla
from beyin.haritalar import KOK

BOZMA = ("lidar %30 kayıp", "1 sn tarama yok", "gürültü 3 kat", "gecikme 0,4 sn", "fren %40 zayıf", "lidar kalıcı kesik")
ALAN = ["sinav", "ayar", "bozma", "asama", "tohum", "harita", "tur", "bosluk_m", "vardi", "carpti", "yol_disi", "sure_sn", "yol_m", "en_yakin_m", "en_cok_tasma_m", "bitis", "carpma_hizi", "son_hiz", "olaylar"]


def boz(sim, ne, tohum):
    """Simulatorun sensorunu ya da aracini bozar. Beyin bunu bilmez."""
    import sim_hafif.sim as H
    r = np.random.default_rng(tohum + 555)
    asil = sim._lidar
    if ne == "lidar %30 kayıp":
        sim._lidar = lambda: (lambda L: L[r.random(len(L)) > 0.3])(asil())
    elif ne == "gürültü 3 kat":
        sim._lidar = lambda: (lambda L: L + r.normal(0, 0.09, L.shape))(asil())        # toplam ~3 kat
    elif ne == "gecikme 0,4 sn":
        sim.kuyruk = deque([(0.0, 0.0, 1.0, False)] * int(round(0.4 / H.DT)))
    elif ne == "fren %40 zayıf":
        u = sim.uygula

        def uygula(k):
            from dataclasses import replace
            u(replace(k, fren=float(np.clip(k.fren, 0, 1)) * 0.6))
        sim.uygula = uygula
    elif ne in ("1 sn tarama yok", "lidar kalıcı kesik"):
        g = sim.gozlem
        T = [float(r.uniform(8, 30))]

        def gozlem():
            from dataclasses import replace
            q = g()
            if ne != "1 sn tarama yok":
                return replace(q, lidar=None, kenar=None) if q.t > T[0] else q
            if q.t > T[0] + 1.0:
                T[0] = q.t + float(r.uniform(8, 25))
            return replace(q, lidar=None, kenar=None) if q.t > T[0] else q
        sim.gozlem = gozlem


def tek(a):
    asama, tohum, ayar, bozma, gezen, sinav = a
    from araclar.konum_hatasi import yap
    from araclar.kosu import kos
    from araclar.senaryo import senaryo
    from beyin import ayar as AY
    from beyin.arac import AracOlcu
    from beyin.haritalar import yukle
    from beyin.karar import Beyin
    from sim_hafif.sim import HafifSim
    t0 = time.time()
    arac = AracOlcu()
    sn = senaryo(asama, tohum, arac=arac)
    h = yukle(sn["harita"])
    sim = HafifSim(arac, *sn["A"], engeller=sn["engeller"], tohum=tohum, kaldirim=h if gezen else None)
    if bozma:
        boz(sim, bozma, tohum)
    b = Beyin(h, arac, sn["B"], ayar=getattr(AY, ayar))
    try:
        r = kos(sim, b, hata=yap("gezen", 0.6, tohum) if gezen else None, sure_sinir=600.0 if bozma != "lidar kalıcı kesik" else 60.0)
    except Exception as e:
        import traceback
        traceback.print_exc()
        r = {"vardi": 0, "carpti": 0, "yol_disi": 0, "bitis": "HATA %s: %s" % (type(e).__name__, e)}
    r.update(sinav=sinav or "", ayar=ayar, bozma=bozma, asama=asama, tohum=tohum, harita=sn["harita"], tur=sn["tur"], bosluk_m=sn["bosluk"], son_hiz=round(abs(sim.v), 2),
             carpma_hizi=round(abs(sim.v) * 3.6, 1) if r["carpti"] else "", olaylar=" ".join("%s@%.0f" % (o["olay"], o["t"]) for o in b.olay)[:400], _sn=time.time() - t0)
    return r


def ozet(R, anahtar):
    G = {}
    for r in R:
        G.setdefault(tuple(r[k] for k in anahtar), []).append(r)
    print("| " + " | ".join(anahtar) + " | Vardı (%95 aralık) | Çarpma | Yol dışı | Öbür bitişler |\n|" + "---|" * (len(anahtar) + 4))
    for k, q in G.items():
        n, c = len(q), sum(int(r["carpti"]) for r in q)
        print("| " + " | ".join(map(str, k)) + " | %s | %s | %d | %s |" % (oran(sum(int(r["vardi"]) for r in q), n), c if c else "0 (< %%%.1f)" % (100 * sifir_ust(n)), sum(int(r["yol_disi"]) for r in q),
              ", ".join("%s %d" % z for z in Counter(r["bitis"] for r in q if not int(r["vardi"])).items())))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ne", choices=["gelistirme", "sinav", "gezen", "bozma", "dongu"])
    ap.add_argument("ilk", type=int)
    ap.add_argument("adet", type=int)
    ap.add_argument("--sinav", type=int, default=0)
    ap.add_argument("--ayar", default="")
    a = ap.parse_args()
    if a.ne != "dongu" and (a.ilk >= 1000) != bool(a.sinav):
        sys.exit("Tohum 1000+ yalniz --sinav ile kosulur; gelistirme 0-99")
    T, U = range(a.ilk, a.ilk + a.adet), ("S1", "S2", "S3")
    A = a.ayar.split(",") if a.ayar else ["TUR1", "TUR2"] if a.ne == "gelistirme" else ["TUR2"]
    if a.ne == "bozma":
        is_ = [(U[t % 3], t, A[0], b, False, a.sinav) for b in BOZMA for t in (T if b != BOZMA[-1] else list(T)[:10])]
    else:
        is_ = [(s, t, y, "", a.ne in ("gezen", "dongu"), a.sinav) for y in A for s in U for t in T]
    t = time.time()
    with ProcessPoolExecutor(int(os.environ.get("SUREC", 14))) as h:
        R = topla(h, tek, is_)
    yol = os.path.join(KOK, "sonuclar", {"sinav": "saglamlik_hafif", "gezen": "saglamlik_gezen", "bozma": "saglamlik_bozma"}.get(a.ne, "") + ".csv") if a.sinav else os.path.join(KOK, "logs", "saglamlik_%s.csv" % (a.ne if a.ne != "dongu" else "dongu_%d" % a.ilk))
    yeni = not a.sinav or not os.path.exists(yol)
    with open(yol, "w" if yeni else "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ALAN, extrasaction="ignore")
        if yeni:
            w.writeheader()
        w.writerows(R)
    ozet(R, ["ayar", "asama"] if a.ne != "bozma" else ["bozma"])
    for r in [r for r in R if not r["vardi"]][:25]:
        print("KALDI", r["ayar"], r["bozma"], r["asama"], r["tohum"], r["harita"], r["bitis"], "tasma", r.get("en_cok_tasma_m"), r["olaylar"][:150])
    print("%.0f sn (yolculuk ort. %.1f, en uzun %.0f) | %s" % (time.time() - t, np.mean([r["_sn"] for r in R]), max(r["_sn"] for r in R), yol))


if __name__ == "__main__":
    main()
