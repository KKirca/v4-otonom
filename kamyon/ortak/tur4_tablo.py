"""Tur 4 son sinav ozeti: uc beyin, iki yol disi olcusu, dar gecide girme.   ./py -m ortak.tur4_tablo [csv,csv]  (yoksa logs/ortak/sonuc/tur4_*.csv ya da sonuclar/tur4/)"""
import csv
import os
import sys
import numpy as np
from araclar.istatistik import oran, ortalama_ga
from ortak.cekirdek import KOK
from ortak.kos import YER

AD = {"T5": "**Yaya güvenliği (T5)**", "T4": "**Yeni sürüm (T4)**", "SAKIN": "Eski birleşik (SAKIN)", "kuzey": "Kuzey (041598a)"}


def main():
    F = sys.argv[1].split(",") if len(sys.argv) > 1 else [next(p for p in (os.path.join(YER, "sonuc", f), os.path.join(KOK, "sonuclar", "tur4", f)) if os.path.exists(p)) for f in ("tur4_bizimkiler.csv", "tur4_kuzeyinki.csv")]
    R = [r for f in F for r in csv.DictReader(open(f, encoding="utf-8"))]
    B = [b for b in AD if any(r["beyin"] == b for r in R)]
    k0 = B[0]                                                   # karsilastirma tabani: T5 varsa T5, yoksa T4
    f = lambda r, k: float(r[k] or 0)
    ok = lambda r: f(r, "vardi") and not f(r, "carpti") and not f(r, "yanlis_kapali")
    print("| Beyin | Koşu | Vardı | Çarptı | Yanlış \"kapalı\" | 3,1 m'den dar yere giren | Temiz, teker ≤ 0,30 m (%95) | Temiz, gövde ≤ 0,50 m |\n|---|---|---|---|---|---|---|---|")
    for b in B:
        q = [r for r in R if r["beyin"] == b]
        n = lambda g: sum(bool(g(r)) for r in q)
        print("| %s | %d | %d | %d | %d | %d | %s | %d |" % (AD[b], len(q), n(lambda r: f(r, "vardi")), n(lambda r: f(r, "carpti")), n(lambda r: f(r, "yanlis_kapali")), n(lambda r: f(r, "dar_girdi")), oran(n(lambda r: ok(r) and f(r, "teker_disi") <= 0.3), len(q)), n(lambda r: ok(r) and f(r, "govde_disi") <= 0.5)))
    print("\nTemiz varış (teker ≤ 0,30 m), kümelere göre (her biri 60 koşu):\n\n| Senaryolar | Konum hatası | %s |\n|---|---|%s" % (" | ".join(AD[b] for b in B), "---|" * len(B)))
    for t in dict.fromkeys(r["takim"].split("/")[-1] for r in R):
        for h in ("beyaz", "gezen"):
            print("| %s | %s | %s |" % ("bizim üreteç" if "bizim" in t else "Kuzey'in üreteci", "0,3 m beyaz" if h == "beyaz" else "0,6 m gezen",
                                         " | ".join(str(sum(bool(ok(r) and f(r, "teker_disi") <= 0.3) for r in R if r["beyin"] == b and r["takim"].split("/")[-1] == t and r["hata"] == h)) for b in B)))
    T = {}
    for r in R:
        T.setdefault((r["senaryo"], r["hata"]), {})[r["beyin"]] = r
    for b in B[1:]:
        o = [q for q in T.values() if b in q and k0 in q and f(q[b], "vardi") and f(q[k0], "vardi")]
        print("\nSüre farkı, ikisi de varınca, %s − %s: %+.1f (%+.1f … %+.1f) sn, n=%d" % (AD[b], k0, *ortalama_ga(np.array([f(q[b], "sure_sn") - f(q[k0], "sure_sn") for q in o])), len(o)))
    print("\nTemiz varamayan koşular (%s):" % " ve ".join(b for b in B if b != "kuzey"))
    for r in R:
        if r["beyin"] != "kuzey" and not (ok(r) and f(r, "teker_disi") <= 0.3):
            print("- %s %s %s: %s, teker %s, çarptı %s, yanlış kapalı %s" % (r["beyin"], r["senaryo"], r["hata"], r["neden"], r["teker_disi"], r["carpti"], r["yanlis_kapali"]))


if __name__ == "__main__":
    main()
