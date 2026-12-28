"""Tur 5, b: yanlış alarm. İnsansız, engelsiz yollarda gereksiz durma ve "insan olabilir" sayısı (hafif simülatör).

  ./py -m ortak.yanlis_alarm gel_bizim,gel_kuzey --beyin T5 --cikti yanlis_hafif
Gereksiz durma: kalkıştan sonra, hedefe 12 m'den uzakta hızın 0,1 m/s altına inmesi (geri/ileri değişimi dahil).
"""
import argparse
import csv
import functools
import os
import re
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np
from ortak.cekirdek import kos, yukle
from ortak.kos import YER, klasor

ALAN = ["beyin", "senaryo", "hata", "yokus", "vardi", "yol_m", "sure_sn", "durma", "insan_olabilir", "alcak_engel", "son_an_freni", "insan", "yer", "neden", "olay"]


def durmalar(K, B, uzak=12.0):
    """K: hakemin kaydı (t, x, y, a, v, ...) -> durma yerleri."""
    L, gitti = [], False
    for q in K:
        if abs(q[4]) > 1.0:
            gitti = True
        elif gitti and abs(q[4]) < 0.1:
            gitti = False
            if min(np.hypot(q[1] - b[0], q[2] - b[1]) for b in B) > uzak:
                L.append((round(q[0]), round(q[1]), round(q[2])))
    return L


def tek(a):
    from ortak.bizim import Bizim
    takim, ad, beyin, hata, yokus = a
    sn = yukle(os.path.join(klasor(takim), ad), True)
    sn["yokus"], sn["hareketli"] = yokus, []
    tohum = int("".join(c for c in sn["ad"].split("-")[0] if c.isdigit())[-5:])
    K = []
    try:
        r = kos(sn, functools.partial(Bizim, ayar=beyin, tohum=tohum), hata, tohum, kayit=K)
    except Exception as e:
        r = {"vardi": 0, "yol_m": 0, "sure_sn": 0, "neden": "HATA %s: %s" % (type(e).__name__, e), "olay": ""}
    D = durmalar(K, sn["B"])
    say = lambda o: len(re.findall(r"\b%s@" % o, r["olay"]))
    return {**{k: r.get(k) for k in ("vardi", "yol_m", "sure_sn", "neden", "olay")}, "beyin": beyin, "senaryo": sn["ad"], "hata": hata, "yokus": yokus, "durma": len(D), "yer": D, **{o: say(o) for o in ("insan_olabilir", "alcak_engel", "son_an_freni", "insan")}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("takim")
    ap.add_argument("--beyin", default="T5")
    ap.add_argument("--hata", default="beyaz,gezen")
    ap.add_argument("--yokus", default="0")
    ap.add_argument("--adet", type=int, default=999)
    ap.add_argument("--cikti", default="yanlis_hafif")
    a = ap.parse_args()
    L = [(t, f, b, h, float(y)) for b in a.beyin.split(",") for t in a.takim.split(",") for f in sorted(os.listdir(klasor(t)))[:a.adet] for h in a.hata.split(",") for y in a.yokus.split(",")]
    t0 = time.time()
    with ProcessPoolExecutor(min(int(os.environ.get("SUREC", 14)), len(L))) as e:
        R = []
        for f in as_completed([e.submit(tek, q) for q in L]):
            r = f.result()
            R.append(r)
            if r["durma"] or r["insan_olabilir"] or r["alcak_engel"] or not r["vardi"]:
                print({k: r[k] for k in ALAN if k != "olay"}, r["olay"][-160:], flush=True)
    R.sort(key=lambda r: (r["beyin"], r["senaryo"], r["hata"]))
    os.makedirs(os.path.join(YER, "sonuc"), exist_ok=True)
    with open(os.path.join(YER, "sonuc", a.cikti + ".csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ALAN)
        w.writeheader()
        w.writerows(R)
    print("\n| Sürücü | Koşu | Vardı | Yol (km) | Gereksiz durma | İnsan olabilir | Alçak engel | Ani fren |\n|---|---|---|---|---|---|---|---|")
    for b in dict.fromkeys(r["beyin"] for r in R):
        q = [r for r in R if r["beyin"] == b]
        print("| %s | %d | %d | %.1f | %d | %d | %d | %d |" % (b, len(q), sum(r["vardi"] for r in q), sum(r["yol_m"] for r in q) / 1000, *(sum(r[k] for r in q) for k in ("durma", "insan_olabilir", "alcak_engel", "son_an_freni"))))
    print("%.0f sn" % (time.time() - t0))


if __name__ == "__main__":
    main()
