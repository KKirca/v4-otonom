"""sonuclar/*.csv -> ozet tablo (RAPOR.md'deki sayilar buradan gelir).   ./py -m araclar.tablo"""
import csv
import glob
import os
from beyin.haritalar import KOK

OLCUT = {"S1": "9/10", "S2": "8/10", "S3": "4/5"}


def oku(ad):
    y = os.path.join(KOK, "sonuclar", ad + ".csv")
    return list(csv.DictReader(open(y, encoding="utf-8"))) if os.path.exists(y) else []


def main():
    print("| Sınav | Simülatör | Kaçıncı | Vardı | Ölçüt | Çarpma | Yol dışı | En yakın geçiş (m) | En çok taşma (m) |\n|---|---|---|---|---|---|---|---|---|")
    for a in ("S1", "S2", "S3"):
        for s, ek in (("hafif", ""), ("carla", ""), ("hafif", "_genis")):
            R = oku("%s_%s%s" % (a, s, ek))
            if R:
                yk = [float(r["en_yakin_m"]) for r in R if r["en_yakin_m"]]
                print("| %s | %s | %s | %d/%d | %s | %d | %d | %s | %.2f |" % (a, "CARLA" if s == "carla" else s, "geniş ölçüm" if ek else R[-1]["sinav"], sum(r["vardi"] == "1" for r in R), len(R),
                      "–" if ek else OLCUT[a], sum(r["carpti"] == "1" for r in R), sum(r["yol_disi"] == "1" for r in R), "%.2f" % min(yk) if yk else "–", max(float(r["en_cok_tasma_m"]) for r in R)))
    for s in ("hafif", "carla"):
        R = oku("zincir_" + s)
        if R:
            print("\n**Kahramanmaraş zinciri, %s**\n\n| Engel | Uydu bilgisi | Bildirim + yeni rota | Vardı mı | Süre (sn) | Yol (m) | Çarpma | Belirsiz yolda (m) |\n|---|---|---|---|---|---|---|---|" % ("CARLA" if s == "carla" else "hafif simülatör"))
            for r in R:
                print("| %s | %s | %s | %s | %.0f | %.0f | %s | %s |" % ("yok" if r["engel_no"] == "-" else r["engel_no"] + " (" + r["engel_turu"] + ")", r["uydu_bilgisi"], r["bildirim_ve_yeni_rota"],
                      "evet" if r["vardi"] == "1" else "hayır, durdu" if r["bitis"] in ("TAKILDI", "YOL_YOK") else "hayır (%s)" % r["bitis"], float(r["sure_sn"]), float(r["yol_m"]), r["carpti"], r["belirsiz_yol_m"]))
    R = oku("S0_carla")
    if R:
        k = sorted(float(r["kare_sn"]) for r in R)
        print("\nS0: %s sn sürüş, kare/sn ortanca %.0f, en düşük %.0f; sunucu belleği %s → %s GB; ekran kartı %s → %s MB; %s hedef, %s m, çarpma %s" % (R[-1]["gecen_sn"], k[len(k) // 2], k[0],
              R[0]["sunucu_bellek_gb"], R[-1]["sunucu_bellek_gb"], R[0]["ekran_karti_mb"], R[-1]["ekran_karti_mb"], R[-1]["varilan_hedef"], R[-1]["yol_m"], R[-1]["carpma"]))


if __name__ == "__main__":
    main()
