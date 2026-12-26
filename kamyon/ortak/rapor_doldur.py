"""Rapor ve BIRLESIM.md icindeki @@...@@ yerlerini olculmus tablolarla doldurur (elle sayi yazilmasin).   ./py -m ortak.rapor_doldur"""
import csv
import io
import os
import sys
from contextlib import redirect_stdout
from ortak.cekirdek import KOK

SN = os.path.join(KOK, "sonuclar")


def calistir(modul, *a):
    import importlib
    s, eski = io.StringIO(), sys.argv
    sys.argv = [modul, *a]
    try:
        with redirect_stdout(s):
            m = importlib.import_module(modul)
            if modul != "ortak.parca_tablo":
                m.main()
    finally:
        sys.argv = eski
    return s.getvalue()


def bolum(t, bas, son=None):
    i = t.index(bas)
    return t[i:t.index(son, i)].strip() if son else t[i:].strip()


def main():
    b4 = calistir("ortak.tablo", "b4_bizim,b4_kuzey", "--denetim", "b4_bizim_denetim,b4_kuzey_denetim", "--kaydet", "sonuclar/ortak_sinav_b4.csv")
    son = calistir("ortak.tablo", "son_bizimkiler,son_kuzey", "--kaydet", "sonuclar/birlesik_son_sinav_1.csv")
    son2 = calistir("ortak.tablo", "son2_bizimkiler,son2_kuzey", "--kaydet", "sonuclar/birlesik_son_sinav_2.csv")
    yok = calistir("ortak.tablo", "yokus_bizimkiler,yokus_kuzey", "--kaydet", "sonuclar/yokus_sinav.csv")
    par = calistir("ortak.parca_tablo")
    R = list(csv.DictReader(open(os.path.join(SN, "dar_yolculuk.csv"), encoding="utf-8")))
    d = {k: [r for r in R if r["ayar"] == k] for k in ("TUR4", "BIRLESIK")}
    v = [r for r in d["BIRLESIK"] if int(r["vardi"])]
    dar = "eski beyin %d/%d, birleşik **%d/%d** vardı; varanlarda teker yol dışı en çok %.2f m (`sonuclar/dar_yolculuk.csv`)." % (sum(int(r["vardi"]) for r in d["TUR4"]), len(d["TUR4"]), len(v), len(d["BIRLESIK"]), max([float(r["teker_disi"]) for r in v] or [0]))
    y = {r["yontem"] + r["yokus_yuzde"]: r for r in csv.DictReader(open(os.path.join(SN, "yokus_zemin.csv"), encoding="utf-8"))}
    ytab = "| En çok yokuş | Sabit 0,3 m eşiği: zemini engel sanma | Işınsal yürüyüş |\n|---|---|---|\n" + "\n".join("| %%%.0f | %%%s | %%%s |" % (float(p), y["sabit 0,3 m" + p]["zemini_engel_sanma_yuzde"], y["ışınsal yürüyüş" + p]["zemini_engel_sanma_yuzde"]) for p in ("0.0", "2.9", "5.9"))
    K = {"B4": bolum(b4, "| Senaryolar", "\nTemiz varmayan"), "SON": "**İkinci sınav (son sürüm, tohum 45000+; karar buna göre):**\n\n" + bolum(son2, "| Senaryolar", "\nTemiz varmayan") + "\n\nBirleşik beynin temiz varamadığı koşular:\n" + ("\n".join(q for q in son2.split("\n") if q.startswith("- Birleşik") and ": " in q and "sn" not in q[:14]) or "- yok") + "\n\n**İlk sınav (önceki sürüm, tohum 41000+):**\n\n" + bolum(son, "| Senaryolar", "\nTemiz varmayan"), "YOKUS": ytab + "\n\nSınav (20 yeni yolculuk, dalgalı arazi, gezen hata):\n\n" + bolum(yok, "| Senaryolar", "\n| Beyin"), "PARCA": par.strip(), "DAR": dar}
    for f in ("BIRLESIM.md", "RAPOR3.md"):
        p = os.path.join(KOK, f)
        t = open(p, encoding="utf-8").read()
        for k, s in K.items():
            t = t.replace("@@%s@@" % k, s)
        open(p, "w", encoding="utf-8").write(t)
        print(f, "kalan:", t.count("@@"))


if __name__ == "__main__":
    main()
