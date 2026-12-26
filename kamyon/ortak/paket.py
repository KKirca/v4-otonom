"""Sinav senaryolarini kucuk dosyalar halinde saklar (hesapta kayip yok: ayni sayilar, ayni sonuc).   ./py -m ortak.paket logs/ortak/son3_bizim senaryolar_ortak/tur3_bizim
Ortak yol yuzeyi (Turkoglu, izgara) bir kez yazilir; senaryoda '@dosya' olarak gecer."""
import gzip
import json
import os
import sys


def yaz(yol, metin):
    with open(yol, "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0, compresslevel=9, filename="") as g:
        g.write(metin.encode("utf-8"))


def main():
    a, b = sys.argv[1:3]
    os.makedirs(b, exist_ok=True)
    n = 0
    for f in sorted(os.listdir(a)):
        d = json.load(open(os.path.join(a, f), encoding="utf-8"))
        if d["harita"]:
            y = d["harita"] + "_yol.wkt.gz"
            t = os.path.join(b, "..", y)
            if not os.path.exists(t):
                yaz(t, d["yol_wkt"])
            assert gzip.open(t, "rt", encoding="utf-8").read() == d["yol_wkt"]
            d["yol_wkt"] = "@" + y
        yaz(os.path.join(b, f + ".gz"), json.dumps(d, ensure_ascii=False))
        n += 1
    print(n, "senaryo:", b)


if __name__ == "__main__":
    main()
