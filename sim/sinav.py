"""Sinav: senaryolari paralel kosar, sim/OLCUTLER.md kurallariyla degerlendirir.

python -m sim.sinav enkaz 0 21              # gelistirme tohumlari
python -m sim.sinav --sinav                 # asil sinav (bir kez): logs/sim_sinav.md ve .json"""
import argparse
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

SINAV = {"surus": range(1000, 1030), "enkaz": range(1000, 1070), "kapali": range(1000, 1050)}
ESIK = {"surus": 1.0, "enkaz": 0.95, "kapali": 0.90}


def bir(aile, tohum):
    from sim import kosu, senaryo
    t = time.time()
    s = senaryo.AILE[aile](tohum)
    r = kosu.kos(s.G, s.dunya, s.bas, s.hedef, s.poz, tohum=tohum, yol=s.yol, sure=900.0)
    k = senaryo.degerlendir(s, r)
    return {"ad": s.ad, "aile": aile, "tur": s.tur, "tohum": tohum, "bilgi": str(s.bilgi), **k, **r, "duvar_sn": round(time.time() - t)}


def satir(r):
    return "{:14s} {} t={:5.0f} L={:4.0f} boşluk={:.2f} dışı={:.2f} iz={:.2f}/{:.2f} bild={} man={} sn={} {} {}".format(
        r["ad"], "GEÇTİ" if r["gecti"] else "KALDI", r["sure"], r["mesafe"], r["en_az_bosluk"], r["yol_disi"], r["izleme_ort"], r["izleme_maks"],
        len(r["bildirimler"]), r["manevra"], r["duvar_sn"], "; ".join(r["neden"]), r["carpisma"] or "")


def kos(isler, surec, ayrinti=True):
    out = []
    with ProcessPoolExecutor(surec) as ex:
        for f in as_completed([ex.submit(bir, *i) for i in isler]):
            r = f.result(); out.append(r)
            if ayrinti:
                print(satir(r), flush=True)
                if not r["gecti"]:
                    print("     ", r["bilgi"], [tuple(v for q, v in o.items() if q not in "xy") for o in r["olaylar"][-7:]], flush=True)
    return sorted(out, key=lambda r: (r["aile"], r["tohum"]))


def tablo(out):
    s = ["| Aile | Tür | Geçen / toplam | Çarpışma | Yanlış kapalı | En az boşluk (m) | Yol dışı en çok (m) | Ort. süre (s) |", "|---|---|---|---|---|---|---|---|"]
    for a in dict.fromkeys(r["aile"] for r in out):
        R = [r for r in out if r["aile"] == a]
        for tur in [*dict.fromkeys(r["tur"] for r in R), None]:
            Q = [r for r in R if tur in (None, r["tur"])]
            s.append("| {} | {} | {} / {} | {} | {} | {:.2f} | {:.2f} | {:.0f} |".format(
                a, tur or "**toplam**", sum(r["gecti"] for r in Q), len(Q), sum(bool(r["carpisma"]) for r in Q), sum("yanlış kapalı bildirimi" in r["neden"] for r in Q),
                min(r["en_az_bosluk"] for r in Q), max(r["yol_disi"] for r in Q), sum(r["sure"] for r in Q) / len(Q)))
    return "\n".join(s)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("aile", nargs="?"); p.add_argument("bas", type=int, nargs="?"); p.add_argument("son", type=int, nargs="?")
    p.add_argument("--sinav", action="store_true"); p.add_argument("--surec", type=int, default=14)
    p.add_argument("--ilk", type=int, default=1000, help="sınavın ilk tohumu (ikinci sınav: 2000)")
    p.add_argument("--egri", action="store_true", help="dar geçit eğrisi (yalnız rapor)")
    a = p.parse_args()
    if a.egri:
        R = kos([("gecit", t * 100 + b) for b in range(27, 37) for t in range(1000, 1012)], a.surec, False)
        print("| Boşluk (m) | Yanından geçti | Kapalı dedi, başka yoldan vardı | Çarpışma | Varamadı |\n|---|---|---|---|---|")
        for b in range(27, 37):
            Q = [r for r in R if r["tohum"] % 100 == b]
            print("| {:.1f} | {} | {} | {} | {} |".format(b / 10, sum(r["vardi"] and not r["bildirimler"] for r in Q), sum(r["vardi"] and bool(r["bildirimler"]) for r in Q),
                                                       sum(bool(r["carpisma"]) for r in Q), sum(not r["vardi"] and not r["carpisma"] for r in Q)))
        return
    if not a.sinav and a.son > 1000:
        raise SystemExit("1000 ve üstü tohumlar sınava ayrılmıştır (--sinav).")
    isler = [(k, t - 1000 + a.ilk) for k, v in SINAV.items() for t in v] if a.sinav else [(a.aile, t) for t in range(a.bas, a.son)]
    t = time.time(); out = kos(isler, a.surec)
    print(tablo(out)); print("süre {:.0f} sn".format(time.time() - t))
    if a.sinav:
        ad = "logs/sim_sinav"
        if os.path.exists(ad + ".json"):
            ad += time.strftime("_%H%M%S")
        with open(ad + ".json", "w") as f:
            json.dump(out, f, default=str, ensure_ascii=False)
        karar = ["- {}: {} / {} (eşik %{:.0f}) → **{}**".format(k, g, len(v), 100 * ESIK[k], "GEÇTİ" if g / len(v) >= ESIK[k] else "KALDI")
                 for k, v in SINAV.items() for g in [sum(r["gecti"] for r in out if r["aile"] == k)]]
        with open(ad + ".md", "w") as f:
            f.write("# Simülasyon sınavı\n\n" + tablo(out) + "\n\n" + "\n".join(karar) + "\n\nKalanlar:\n" + "\n".join("- " + satir(r) for r in out if not r["gecti"]) + "\n")
        print("\n".join(karar)); print(ad + ".md")


if __name__ == "__main__":
    main()
