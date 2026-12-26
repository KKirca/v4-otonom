"""Ortak sinavlardaki konum hatasi DEGERLERI (KONUM_HATASI.md).

  ./py -m ortak.konum_degerleri ozet senaryolar_ortak/tur4_bizim,senaryolar_ortak/tur4_kuzey sonuclar/tur4/konum_hatasi.csv     kosu basina sabit degerler
  ./py -m ortak.konum_degerleri dizi 60005 gezen 300                                                                           bir kosunun butun dizisi (t, dx, dy)
Degerler tohumdan turer: ayni tohum her beyne ayni hatayi verir (ortak/cekirdek.py, KonumHatasi).
"""
import csv
import math
import os
import sys
import numpy as np
from ortak.cekirdek import KOK, KonumHatasi
from ortak.kos import klasor


def tohum(ad):
    return int("".join(c for c in ad.split("-")[0].split(".")[0] if c.isdigit())[-5:])


def dizi(t, hata, sure):
    """Kosudaki sirayla: once 10 okuma (dururken), sonra 0,1 sn'de bir."""
    H = KonumHatasi(hata, t)
    b = np.mean([H.oku() for _ in range(10)], 0)
    return H, b, np.array([H.oku().copy() for _ in range(int(sure * 10))])


def main():
    if sys.argv[1] == "dizi":
        _, _, D = dizi(int(sys.argv[2]), sys.argv[3], float(sys.argv[4]))
        print("t_sn,dx_m,dy_m")
        for i, (x, y) in enumerate(D):
            print("%.1f,%.4f,%.4f" % (i / 10, x, y))
        return
    R = []
    for k in sys.argv[2].split(","):
        for f in sorted(os.listdir(klasor(k))):
            for h in ("beyaz", "gezen"):
                t = tohum(f)
                H, b, D = dizi(t, h, 120)
                R.append({"senaryo": f.split(".")[0], "hata": h, "tohum": t, "baslangic_dx_m": round(float(b[0]), 4), "baslangic_dy_m": round(float(b[1]), 4), "yon_hatasi_derece": round(math.degrees(H.aci), 3),
                          "donme_kaymasi_derece_sn": round(math.degrees(H.dkay), 4), "ilk_120sn_ortalama_kayma_m": round(float(np.hypot(*D.T).mean()), 3), "ilk_120sn_en_cok_m": round(float(np.hypot(*D.T).max()), 3)})
    y = os.path.join(KOK, sys.argv[3])
    os.makedirs(os.path.dirname(y), exist_ok=True)
    with open(y, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, R[0])
        w.writeheader()
        w.writerows(R)
    print(len(R), "kosu:", sys.argv[3])


if __name__ == "__main__":
    main()
