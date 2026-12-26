"""Tur 3: ayni sinavlar uc yol disi olcusuyle (teker 0,30 / govde 0,30 / govde 0,50) ve C4'un etkisi.   ./py -m ortak.govde -> sonuclar/yol_disi_olculeri.csv"""
import csv
import os
import numpy as np
from araclar.istatistik import ortalama_ga
from ortak.cekirdek import KOK
from ortak.kos import YER


def main():
    A = {"TUR4": "Bizim (eski)", "kuzey": "Kuzey'in", "BIRLESIK": "Birleşik", "SAKIN": "Birleşik (son sürüm)"}
    S = []
    for ad, fs in (("ortak sınav (B4)", ("b4_bizim", "b4_kuzey")), ("son sınav 1", ("son_bizimkiler", "son_kuzey")), ("son sınav 2", ("son2_bizimkiler", "son2_kuzey", "son2_sakin")), ("**son sınav 3**", ("son3_bizimkiler", "son3_kuzey"))):
        R = [r for f in fs for r in csv.DictReader(open(os.path.join(YER, "sonuc", f + ".csv"), encoding="utf-8"))]
        T = {}
        for r in R:
            T.setdefault(r["beyin"], {})[(r["takim"], r["senaryo"], r["hata"])] = r
        for b, q in T.items():
            ok = lambda r: int(r["vardi"]) and not int(r["carpti"]) and not float(r["yanlis_kapali"])
            n = lambda k, s: sum(bool(ok(r) and float(r[k]) <= s) for r in q.values())
            S.append({"sinav": ad, "beyin": A[b], "kosu": len(q), "teker_030": n("teker_disi", 0.3), "govde_030": n("govde_disi", 0.3), "govde_050": n("govde_disi", 0.5), "carpti": sum(int(r["carpti"]) for r in q.values())})
        if "SAKIN" in T and "BIRLESIK" in T:
            o = [k for k in T["SAKIN"] if int(T["SAKIN"][k]["vardi"]) and int(T["BIRLESIK"][k]["vardi"])]
            print("C4 kapalı − açık süre: %+.1f (%+.1f … %+.1f) sn, n=%d" % (*ortalama_ga(np.array([float(T["SAKIN"][k]["sure_sn"]) - float(T["BIRLESIK"][k]["sure_sn"]) for k in o])), len(o)))
    print("| Sınav | Beyin | Teker ≤ 0,30 m (Kuzey'in ölçüsü) | Gövde ≤ 0,30 m | Gövde ≤ 0,50 m (bizim eski ölçü) | Çarptı |\n|---|---|---|---|---|---|")
    for s in S:
        print("| %s | %s | %d/%d | %d | %d | %d |" % (s["sinav"], s["beyin"], s["teker_030"], s["kosu"], s["govde_030"], s["govde_050"], s["carpti"]))
    with open(os.path.join(KOK, "sonuclar", "yol_disi_olculeri.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, S[0])
        w.writeheader()
        w.writerows(S)


main()
