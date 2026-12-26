"""Ortak sinav tablosu.   ./py -m ortak.tablo <cikti1,cikti2,...> [--denetim d1,d2] [--kaydet sonuclar/x.csv]
Ceviri hatasi: engelsiz + konum hatasiz denetim kosusu da varamadiysa ya da beyin yola cikmadan (2 sn icinde) "rota yok" dediyse (OLCUTLER3.md)."""
import argparse
import csv
import os
import numpy as np
from araclar.istatistik import oran, ortalama_ga
from ortak.cekirdek import KOK
from ortak.kos import ALAN, YER, temiz

AD = {"TUR4": "Bizim (eski)", "BIRLESIK": "Birleşik", "SAKIN": "Eski birleşik (SAKIN)", "T4": "Yeni sürüm (T4)", "kuzey": "Kuzey'in"}


def oku(L):
    return [r for a in L.split(",") if a for r in csv.DictReader(open(os.path.join(YER, "sonuc", a + ".csv"), encoding="utf-8"))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cikti")
    ap.add_argument("--denetim", default="")
    ap.add_argument("--kaydet", default="")
    a = ap.parse_args()
    R, D = oku(a.cikti), oku(a.denetim)
    kotu = {(r["beyin"], r["takim"], r["senaryo"]) for r in D if r["neden"] != "VARDI"}
    f = lambda r, k: float(r.get(k) or 0)
    for r in R:
        r["ceviri"] = int((r["beyin"], r["takim"], r["senaryo"]) in kotu or (r["neden"] == "YOL_YOK" and f(r, "sure_sn") < 2.0))
        r["temiz30"], r["temiz50"] = temiz(r), temiz(r, 0.5)
    B = list(dict.fromkeys(r["beyin"] for r in R))
    S = {}
    for r in R:
        S.setdefault((r["takim"], r["hata"], r["senaryo"]), {})[r["beyin"]] = r
    print("| Senaryolar | Konum hatası | Beyin | Vardı | Çarptı | Teker >0,30 | Teker >0,50 | Yanlış \"kapalı\" | **Temiz ≤0,30** | Temiz ≤0,50 | Çeviri yüzünden kalan | Ortak süre (sn) |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
    top = {}
    for t in dict.fromkeys(r["takim"] for r in R):
        for h in dict.fromkeys(r["hata"] for r in R):
            K = [q for (a_, b_, _), q in S.items() if (a_, b_) == (t, h)]
            hep = [q for q in K if len(q) == len(B) and all(int(q[b]["vardi"]) for b in B)]
            for b in B:
                q = [k[b] for k in K if b in k]
                n = lambda g: sum(bool(g(r)) for r in q)
                top.setdefault(b, []).extend(q)
                print("| %s | %s | %s | %d/%d | %d | %d | %d | %d | **%d** | %d | %d | %s |" % ({"bizim60": "bizim 60", "kuzey60": "Kuzey'in 60", "son_bizim": "bizim üreteç", "son_kuzey": "Kuzey'in üreteci", "son2_bizim": "bizim üreteç", "son2_kuzey": "Kuzey'in üreteci", "tur4_bizim": "bizim üreteç", "tur4_kuzey": "Kuzey'in üreteci", "son3_bizim": "bizim üreteç", "son3_kuzey": "Kuzey'in üreteci", "yokus_kuzey": "Kuzey'in üreteci, dalgalı arazi"}.get(t, t), {"beyaz": "0,3 m beyaz", "gezen": "0,6 m gezen"}.get(h, h), AD.get(b, b),
                      n(lambda r: int(r["vardi"])), len(q), n(lambda r: f(r, "carpti")), n(lambda r: f(r, "teker_disi") > 0.3), n(lambda r: f(r, "teker_disi") > 0.5), n(lambda r: f(r, "yanlis_kapali")), n(lambda r: r["temiz30"]), n(lambda r: r["temiz50"]),
                      n(lambda r: r["ceviri"] and not r["temiz30"]), "%.0f" % np.mean([f(k[b], "sure_sn") for k in hep]) if hep else "–"))
    print("\n| Beyin | Temiz ≤0,30 (%95 aralık) | Temiz ≤0,50 | Çarptı | Çeviri çıkarılınca temiz ≤0,30 |\n|---|---|---|---|---|")
    for b, q in top.items():
        z = [r for r in q if not (r["ceviri"] and not r["temiz30"])]
        print("| %s | %s | %d/%d | %d | %s |" % (AD.get(b, b), oran(sum(r["temiz30"] for r in q), len(q)), sum(r["temiz50"] for r in q), len(q), sum(f(r, "carpti") > 0 for r in q), oran(sum(r["temiz30"] for r in z), len(z))))
    if len(B) > 1 and any(len(q) == len(B) and all(int(q[b]["vardi"]) for b in B) for q in S.values()):
        print("\nHepsinin vardığı yolculuklarda süre farkı (sn, %95 aralık):")
        hep = [q for q in S.values() if len(q) == len(B) and all(int(q[b]["vardi"]) for b in B)]
        for b in B[1:]:
            print("- %s − %s: %+.0f (%+.0f … %+.0f), n=%d" % (AD.get(b, b), AD.get(B[0], B[0]), *ortalama_ga(np.array([f(q[b], "sure_sn") - f(q[B[0]], "sure_sn") for q in hep])), len(hep)))
    print("\nTemiz varmayan koşular:")
    for r in R:
        if not r["temiz30"]:
            print("- %s %s %s: %s | teker %s çarptı %s yanlış kapalı %s%s" % (AD.get(r["beyin"], r["beyin"]), r["senaryo"], r["hata"], r["neden"], r["teker_disi"], r["carpti"], r["yanlis_kapali"], " | ÇEVİRİ" if r["ceviri"] else ""))
    if a.kaydet:
        with open(os.path.join(KOK, a.kaydet), "w", newline="", encoding="utf-8") as g:
            w = csv.DictWriter(g, ALAN + ["ceviri", "temiz30", "temiz50"], extrasaction="ignore")
            w.writeheader()
            w.writerows(R)


if __name__ == "__main__":
    main()
