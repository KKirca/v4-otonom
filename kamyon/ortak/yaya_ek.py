"""Tur 5: Kuzey'in yaya koşucusuna (yaya_sinavi/, değiştirilmez) dışarıdan iki ek.

  ./py -m ortak.yaya_ek --tetik 10,11,12 --ilk 0 --adet 30 --beyin T4,T5 --cikti kosan_yakin     koşan insan yola 10, 11, 12 m kala girer
  ./py -m ortak.yaya_ek --kor T5 --ilk 0 --adet 10 --cikti kor5                                   hakemin denetimi: insan noktaları silinen T5 çarpmalı
Yalnız geliştirme tohumları (0-99).
"""
import argparse
import csv
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
import beyin.ayar as AY
from yaya_sinavi import kos as K, senaryo as Y

ASIL = Y.yap


def tek(a):
    """a: (durum, tohum, beyin, tetik ya da None). Her koşu kendi sürecinde: değişiklik yalnız o süreçte geçerli."""
    tur, tohum, beyin, m = a
    t4 = AY.T4

    def yap(tur, tohum):
        sn, o = ASIL(tur, tohum)
        if m is not None:
            o["tetik"] = (float(m), o["tetik"][1])
        return sn, o
    try:
        Y.yap = yap
        if beyin.startswith("KOR"):
            AY.T4 = getattr(AY, beyin[3:] or "T4")              # yaya_sinavi/kos.py 'KOR' için T4 adını kullanır
            r, iz = K.tek((tur, tohum, "KOR"))
        else:
            r, iz = K.tek((tur, tohum, beyin))
    finally:
        Y.yap, AY.T4 = ASIL, t4
    return dict(r, beyin=beyin, tetik="" if m is None else m), iz


def ozet(R):
    print("\n| Durum | Kala (m) | Sürücü | Koşu | Olay yok | Durulamaz | Çarpma (durulabilir) | Çarpma (durulamaz) | Cisme çarptı |\n|---|---|---|---|---|---|---|---|---|")
    for k in sorted({(r["tur"], str(r["tetik"]), r["beyin"]) for r in R}):
        q = [r for r in R if (r["tur"], str(r["tetik"]), r["beyin"]) == k]
        print("| %s | %s | %s | %d | %d | %d | **%d** | %d | %d |" % (*k, len(q), sum(not r["olay_oldu"] for r in q), sum(r["durulamaz"] for r in q), sum(r["carpti"] and not r["durulamaz"] for r in q), sum(r["carpti"] and r["durulamaz"] for r in q), sum(r["cisme_carpti"] for r in q)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tetik", default="")
    ap.add_argument("--kor", default="")
    ap.add_argument("--beyin", default="T5")
    ap.add_argument("--yalniz", default="")
    ap.add_argument("--ilk", type=int, default=0)
    ap.add_argument("--adet", type=int, default=10)
    ap.add_argument("--cikti", default="ek")
    a = ap.parse_args()
    if not 0 <= a.ilk <= a.ilk + a.adet <= 100:
        sys.exit("Yalnız geliştirme tohumları (0-99).")
    T = [float(q) for q in a.tetik.split(",")] if a.tetik else [None]
    tur = a.yalniz.split(",") if a.yalniz else ["kosan_cocuk", "kosan_yetiskin"] if a.tetik else Y.TURLER
    B = ["KOR" + a.kor] if a.kor else a.beyin.split(",")
    L = [(t, s, b, m) for t in tur for m in T for s in range(a.ilk, a.ilk + a.adet) for b in B]
    os.makedirs(K.YER, exist_ok=True)
    t0, R = time.time(), []
    with ProcessPoolExecutor(min(int(os.environ.get("SUREC", 14)), len(L))) as e:
        for f in as_completed([e.submit(tek, q) for q in L]):
            r, _ = f.result()
            R.append(r)
            if r["carpti"] or r["cisme_carpti"] or r["bitis"].startswith("HATA"):
                print({k: r[k] for k in ["tetik"] + K.ALAN if k != "olaylar"}, flush=True)
    R.sort(key=lambda r: (r["tur"], str(r["tetik"]), r["beyin"], r["tohum"]))
    with open(os.path.join(K.YER, a.cikti + ".csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["tetik"] + K.ALAN)
        w.writeheader()
        w.writerows(R)
    ozet(R)
    print("%d koşu, %.0f sn" % (len(R), time.time() - t0))


if __name__ == "__main__":
    main()
