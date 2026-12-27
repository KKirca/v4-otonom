"""Tur 5, a: yatan insanın yanından geçiş: en yakın mesafe ve o sıradaki hız.   ./py -m ortak.yaya_tablo t5_30"""
import csv
import json
import os
import sys
import numpy as np
from yaya_sinavi.kos import YER


def main():
    ad = sys.argv[1]
    R = {"%s/%s/%s" % (r["beyin"], r["tur"], r["tohum"]): r for r in csv.DictReader(open(os.path.join(YER, ad + ".csv"), encoding="utf-8"))}
    I = json.load(open(os.path.join(YER, ad + ".json"), encoding="utf-8"))
    print("| Durum | Sürücü | Yanından geçen | Geçmeyen (durdu, bildirdi, başka yol) | Geçerken en yakın (m): en az / ortanca | 0,8 m'den yakın geçen | 2 m içinde hız (m/s): ortanca / en çok |\n|---|---|---|---|---|---|---|")
    for tur in ("yatan25", "yatan30", "yatan45"):
        for b in dict.fromkeys(k.split("/")[0] for k in I):
            e, v, kalan = [], [], 0
            for k, iz in I.items():
                if not k.startswith("%s/%s/" % (b, tur)) or R[k]["carpti"] == "1":
                    continue
                q = [z for z in iz if z["uzak"] < 2.0 and abs(z["v"]) > 0.1]
                if R[k]["bitis"] != "geçti" or not q:
                    kalan += 1
                    continue
                e.append(min(z["uzak"] for z in q))
                v.append(max(abs(z["v"]) for z in q))
            if e:
                print("| %s | %s | %d | %d | %.2f / %.2f | %d | %.1f / %.1f |" % (tur, b, len(e), kalan, min(e), np.median(e), sum(x < 0.8 for x in e), np.median(v), max(v)))


if __name__ == "__main__":
    main()
