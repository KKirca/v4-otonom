"""Ortak sinav kosucusu. Her beyin kendi sanal ortaminda ayni komutla kosar:

  ./py -m ortak.kos bizim60,kuzey60 --beyin bizim --hata beyaz,gezen --cikti b4_bizim
  ortam/kuzey/bin/python -m ortak.kos ... --beyin kuzey ...
--engelsiz: ceviri denetimi (engelsiz, konum hatasiz). Cikti: logs/ortak/sonuc/<cikti>.csv
"""
import argparse
import csv
import functools
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from ortak.cekirdek import KOK, kos, yukle

YER = os.path.join(KOK, "logs", "ortak")
ALAN = ["beyin", "takim", "senaryo", "tur", "alt_tur", "hata", "engelsiz", "vardi", "carpti", "teker_disi", "govde_disi", "en_yakin", "yanlis_kapali", "dar_girdi", "bildirim", "manevra", "sure_sn", "yol_m", "hedefe_m", "neden", "duvar_sn", "olay"]


def klasor(t):
    """Senaryo klasoru: logs/ortak/<t> ya da verilen yol (or. senaryolar_ortak/tur4_bizim)."""
    return os.path.join(YER, t) if os.path.isdir(os.path.join(YER, t)) else os.path.join(KOK, t)


def tek(a):
    takim, ad, beyin, hata, engelsiz, yokus = a
    t0 = time.time()
    sn = yukle(os.path.join(klasor(takim), ad), engelsiz)
    sn["yokus"] = yokus
    tohum = int("".join(c for c in sn["ad"].split("-")[0] if c.isdigit())[-5:])
    if beyin == "kuzey":
        from ortak.kuzey import Kuzey as K
    else:
        from ortak.bizim import Bizim
        ay, *ek = beyin.split("+")
        K = functools.partial(Bizim, ayar=ay, kaldirim="kaldirimsiz" not in ek, tohum=tohum)
    try:
        r = kos(sn, K, hata, tohum)
    except Exception as e:
        import traceback
        r = {"vardi": 0, "neden": "HATA %s: %s" % (type(e).__name__, e), "olay": traceback.format_exc()[-400:]}
    return {"beyin": beyin, "takim": takim, "senaryo": sn["ad"], "tur": sn["tur"], "alt_tur": sn.get("alt_tur", ""), "hata": hata, "engelsiz": int(engelsiz), **r, "duvar_sn": round(time.time() - t0, 1)}


def temiz(r, sinir=0.30):
    f = lambda k: float(r.get(k) or 0)
    return int(f("vardi") and not f("carpti") and f("teker_disi") <= sinir and not f("yanlis_kapali"))


def ozet(R):
    print("| Beyin | Takım | Hata | Temiz ≤0,30 | Temiz ≤0,50 | Vardı | Çarptı | Teker dışı en çok | Yanlış kapalı | Ort. süre (varan) |\n|---|---|---|---|---|---|---|---|---|---|")
    for k in dict.fromkeys((r["beyin"], r["takim"], r["hata"]) for r in R):
        for tur in [*sorted({r["tur"] for r in R if (r["beyin"], r["takim"], r["hata"]) == k}), None]:
            q = [r for r in R if (r["beyin"], r["takim"], r["hata"]) == k and tur in (None, r["tur"])]
            v = [float(r["sure_sn"]) for r in q if int(r["vardi"])]
            f = lambda a: sum(float(r.get(a) or 0) > 0 for r in q)
            print("| %s | %s %s | %s | %d/%d | %d | %d | %d | %.2f | %d | %.0f |" % (k[0], k[1], tur or "**hepsi**", k[2], sum(temiz(r) for r in q), len(q), sum(temiz(r, 0.5) for r in q), f("vardi"), f("carpti"), max(float(r.get("teker_disi") or 0) for r in q), f("yanlis_kapali"), sum(v) / max(len(v), 1)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("takim")
    ap.add_argument("--beyin", default="TUR4")
    ap.add_argument("--hata", default="beyaz,gezen")
    ap.add_argument("--engelsiz", action="store_true")
    ap.add_argument("--yalniz", default="", help="ad on eki")
    ap.add_argument("--yokus", type=float, default=0.0, help="dalgali arazi genligi (m); 1.4 = en cok ~%%6 yokus")
    ap.add_argument("--cikti", default="son")
    a = ap.parse_args()
    L = [(t, f, b, h, a.engelsiz, a.yokus) for b in a.beyin.split(",") for t in a.takim.split(",") for f in sorted(os.listdir(klasor(t))) for h in a.hata.split(",") if f.endswith((".json", ".json.gz")) and f.startswith(tuple(a.yalniz.split(",")))]
    t0, R = time.time(), []
    with ProcessPoolExecutor(min(int(os.environ.get("SUREC", 14)), len(L))) as e:
        for f in as_completed([e.submit(tek, q) for q in L]):
            r = f.result()
            R.append(r)
            if not temiz(r):
                print("KALDI %s %s %s v=%s ç=%s td=%s yk=%s t=%s %s | %s" % (r["beyin"], r["senaryo"], r["hata"], r["vardi"], r.get("carpti"), r.get("teker_disi"), r.get("yanlis_kapali"), r.get("sure_sn"), r["neden"], r.get("olay", "")[-230:]), flush=True)
    R.sort(key=lambda r: (r["beyin"], r["takim"], r["hata"], r["senaryo"]))
    os.makedirs(os.path.join(YER, "sonuc"), exist_ok=True)
    with open(os.path.join(YER, "sonuc", a.cikti + ".csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ALAN, extrasaction="ignore")
        w.writeheader()
        w.writerows(R)
    ozet(R)
    print("%.0f sn, koşu başına %.0f sn" % (time.time() - t0, sum(r["duvar_sn"] for r in R) / len(R)))


if __name__ == "__main__":
    main()
