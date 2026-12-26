"""Tur 3 C: parcalarin gelistirme tablosu (ayni 78 senaryo x 2 konum hatasi).   ./py -m ortak.parca_tablo -> sonuclar/birlesim_gelistirme.csv"""
import csv
import os
import numpy as np
from araclar.istatistik import ortalama_ga
from ortak.cekirdek import KOK
from ortak.kos import YER, temiz

AD = {"TUR4": "eski (hiçbiri)", "C1": "C1 ileri-geri manevra", "C2": "C2 uzamsal izleme", "C3": "C3 zemin ayırma", "C4": "C4 geri mi, dönüş mü", "C5": "C5 14 sn bekleme (ek)", "C6": "C6 dar kavşak (ek)", "BIRLESIK": "**Birleşik** (C1+C3+C4+C5+C6)"}


def main():
    A, S = {}, []
    for k in AD:
        f = os.path.join(YER, "sonuc", "gel_b.csv" if k == "TUR4" else "cgel_BIRLESIK2.csv" if k == "BIRLESIK" and os.path.exists(os.path.join(YER, "sonuc", "cgel_BIRLESIK2.csv")) else "cgel_%s.csv" % k)
        if os.path.exists(f):
            A[k] = {(r["senaryo"], r["hata"]): r for r in csv.DictReader(open(f, encoding="utf-8"))}
    print("| Parça | Temiz varış | Vardı | Çarptı | Yanlış kapalı | Teker dışı en çok | Süre farkı, ikisi de varınca (sn, %95) |\n|---|---|---|---|---|---|---|")
    for k, R in A.items():
        o = [q for q in R if int(R[q]["vardi"]) and int(A["TUR4"][q]["vardi"])]
        d = np.array([float(R[q]["sure_sn"]) - float(A["TUR4"][q]["sure_sn"]) for q in o])
        g = ortalama_ga(d) if k != "TUR4" else (0, 0, 0)
        s = {"parca": k, "temiz": sum(temiz(r) for r in R.values()), "vardi": sum(int(r["vardi"]) for r in R.values()), "carpti": sum(int(r["carpti"] or 0) for r in R.values()), "yanlis_kapali": sum(float(r["yanlis_kapali"] or 0) > 0 for r in R.values()),
             "teker_disi": max(float(r["teker_disi"] or 0) for r in R.values()), "sure_farki_sn": round(g[0], 1), "alt": round(g[1], 1), "ust": round(g[2], 1), "kosu": len(R)}
        S.append(s)
        print("| %s | %d/%d | %d | %d | %d | %.2f m | %s |" % (AD[k], s["temiz"], len(R), s["vardi"], s["carpti"], s["yanlis_kapali"], s["teker_disi"], "–" if k == "TUR4" else "%+.0f (%+.0f … %+.0f)" % g))
    with open(os.path.join(KOK, "sonuclar", "birlesim_gelistirme.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, S[0])
        w.writeheader()
        w.writerows(S)


main()
