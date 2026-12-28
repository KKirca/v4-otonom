"""Final tablolari ve olcutun hesabi (OLCUT.md, "Final"). Olcumden once yazildi; yalniz ham CSV'den okur.

  ./py -m yaya_sinavi.final_tablo logs/yaya/final.csv logs/yaya/carla_final.csv
"""
import csv
import sys

EN_AZ_OLAY = 24                                                 # 30 kosuluk durumda


def _i(r, k):
    return int(r[k] or 0)


def hata(r):
    return str(r["bitis"]).startswith("HATA")


def gecersiz(r):
    return bool(r.get("gecersiz"))


def say(q, carla=False):
    """Bir satir kumesinin sayilari. Durulabilir kosu: olay oldu, durulamaz degil, HATA degil; CARLA'da yol disi bitis de payda disi (kosu orada kesilir)."""
    q = [r for r in q if not gecersiz(r)]
    e = [float(r["en_yakin_m"]) for r in q if not _i(r, "carpti") and not hata(r) and _i(r, "olay_oldu")]
    pay = [r for r in q if _i(r, "carpti") and not _i(r, "durulamaz")]
    payda = [r for r in q if r in pay or (_i(r, "olay_oldu") and not _i(r, "durulamaz") and not hata(r) and not (carla and _i(r, "yol_disi")))]
    return {"kosu": len(q), "olay": sum(_i(r, "olay_oldu") for r in q), "olay_yok": sum(not _i(r, "olay_oldu") for r in q), "durulamaz": sum(_i(r, "durulamaz") for r in q), "durulabilir": len(payda), "carpma": len(pay),
            "carpma_durulamaz": sum(_i(r, "carpti") and _i(r, "durulamaz") for r in q), "cisim": sum(_i(r, "cisme_carpti") for r in q), "yol_disi": sum(_i(r, "yol_disi") for r in q), "hata": sum(hata(r) for r in q),
            "en_yakin": min(e) if e else None}


def kayip(s):
    return s["carpma"] + s["cisim"] + s["hata"]


def ust_sinir(n):
    """n kosuda 0 carpma cikarsa carpma oraninin %95 ust siniri (tek yanli, tam binom)."""
    return 1 - 0.05 ** (1 / n) if n else 1.0


BASLIK = "Koşu | Olay oldu | Olay yok | Durulamaz | Durulabilir | Çarpma (durulabilir) | Çarpma (durulamaz) | Cisme çarptı | Yol dışı | HATA | En yakın (m)"


def _satir(s):
    return "%d | %d | %d | %d | %d | **%d** | %d | %d | %d | %d | %s" % (*(s[k] for k in ("kosu", "olay", "olay_yok", "durulamaz", "durulabilir", "carpma", "carpma_durulamaz", "cisim", "yol_disi", "hata")), "–" if s["en_yakin"] is None else ("%.2f" % s["en_yakin"]).replace(".", ","))


def hafif(R):
    T = ["| Durum | Sürücü | %s |" % BASLIK, "|---|---|" + "---|" * 11]
    from yaya_sinavi.senaryo import TURLER
    B = [b for b in ("T4", "T5", "kuzey", "KOR") if any(r["beyin"] == b for r in R)]
    for t in [t for t in TURLER if any(r["tur"] == t for r in R)] + ["Toplam"]:
        for b in B:
            q = [r for r in R if r["beyin"] == b and t in (r["tur"], "Toplam")]
            if q:
                s = say(q)
                T.append("| %s | %s | %s |%s" % (t, b, _satir(s), " yeterli veri yok" if t != "Toplam" and s["kosu"] == 30 and s["olay"] < EN_AZ_OLAY else ""))
    return "\n".join(T)


def carla(R):
    T = ["| Durum | Ayar | %s |" % BASLIK, "|---|---|" + "---|" * 11]
    G = [("yatan %s cm" % c, lambda r, c=c: r["ne"] == "yatan" and str(r["tepe_cm"]) == c) for c in ("25", "30", "45")] + [("koşan, %s m" % c, lambda r, c=c: r["ne"] == "kosan" and str(r["uzaklik_m"]) == c) for c in ("14", "12", "11", "10")]
    G += [("yatan, toplam", lambda r: r["ne"] == "yatan"), ("koşan, toplam", lambda r: r["ne"] == "kosan"), ("Toplam", lambda r: True)]
    for a in dict.fromkeys(r["ayar"] for r in R):
        for ad, f in G:
            q = [r for r in R if r["ayar"] == a and f(r) and not gecersiz(r)]
            if q:
                T.append("| %s | %s | %s |" % (ad, a, _satir(say(q, True))))
    T += ["", "Geçersiz satır: %d" % sum(gecersiz(r) for r in R)] + ["- %s %s: %s" % (r["ne"], r["tohum"], r["gecersiz"]) for r in R if gecersiz(r)]
    return "\n".join(T)


def karar(ad, R, beklenen, carla=False):
    s = say(R, carla)
    k = kayip(s)
    tam = s["kosu"] == beklenen
    m = "%s, T5: %s. Çarpma %d / %d durulabilir koşu; cisme çarpma %d, HATA %d (geçerli koşu %d / %d)." % (ad, ("EKSİK" if not tam else "ölçüt TUTTU" if k == 0 and s["durulabilir"] else "ölçüt TUTMADI"), s["carpma"], s["durulabilir"], s["cisim"], s["hata"], s["kosu"], beklenen)
    if s["carpma"] == 0 and s["durulabilir"]:
        m += " 0 çarpmanın %%95 üst sınırı: %%%s." % ("%.1f" % (100 * ust_sinir(s["durulabilir"]))).replace(".", ",")
    return m


def main():
    H, K = [list(csv.DictReader(open(y, encoding="utf-8"))) for y in sys.argv[1:3]]
    print("## Hafif simülatör\n\n%s\n\n## CARLA\n\n%s\n\n## Ölçüt\n" % (hafif(H), carla(K)))
    print("- " + karar("Hafif simülatör", [r for r in H if r["beyin"] == "T5"], 390))
    print("- " + karar("CARLA", [r for r in K if r["ayar"] == "T5"], 24, True))


if __name__ == "__main__":
    main()
