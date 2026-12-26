"""Ortak sinav: senaryolari dosyaya yazar, disaridan verilen senaryolari kosar.

  ./py -m araclar.dis_senaryo yaz                         senaryolar/*.json (S1-S3, 20'ser; tohum 31000+) ve senaryolar/harita/*.xodr
  ./py -m araclar.dis_senaryo kos senaryolar [--ayar VARSAYILAN] -> sonuclar/ortak_sinav_<ad>.csv    (klasor ya da tek dosya)
  ./py -m araclar.dis_senaryo kos baska.json

Bicim (metre, radyan; x dogu, y kuzey; aci saat yonunun tersi):
  {"ad", "asama", "harita": "harita/izgara.xodr", "A": [x, y, aci], "B": [x, y, aci], "engeller": [[[x, y], ...], ...],
   "arac": {"uzunluk", "genislik", "dingil", "arka", "direksiyon"}, "sure_siniri_sn", "varis_yaricapi_m", "yol_disi_siniri_m"}
A ve B: arka dingilin ortasi. "arka": arka dingilden arka tampona. Engeller yere oturan, lidarin gordugu cisimlerdir; surucuye yerleri SOYLENMEZ.
"""
import argparse
import csv
import json
import os
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from beyin.haritalar import KLASOR, KOK

YER = os.path.join(KOK, "senaryolar")


def yaz():
    from araclar.senaryo import senaryo
    from beyin.arac import AracOlcu
    os.makedirs(os.path.join(YER, "harita"), exist_ok=True)
    a = AracOlcu()
    for s in ("S1", "S2", "S3"):
        for t in range(31000, 31020):
            sn = senaryo(s, t, arac=a)
            d = {"ad": "%s_%d" % (s, t), "asama": s, "aciklama": {"S1": "engelsiz yolculuk", "S2": "yanindan gecilebilen engel", "S3": "yol kapali, baska yol var"}[s], "harita": "harita/%s.xodr" % sn["harita"],
                 "A": [round(float(v), 4) for v in sn["A"]], "B": [round(float(v), 4) for v in sn["B"]], "engeller": [np.round(e, 3).tolist() for e in sn["engeller"]],
                 "arac": {"uzunluk": a.uzunluk, "genislik": a.genislik, "dingil": a.dingil, "arka": a.arka, "direksiyon": round(a.direksiyon, 5)}, "sure_siniri_sn": 600, "varis_yaricapi_m": 6.0, "yol_disi_siniri_m": 0.5}
            json.dump(d, open(os.path.join(YER, d["ad"] + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            y = os.path.join(YER, d["harita"])
            if not os.path.exists(y):
                shutil.copy(os.path.join(KLASOR, sn["harita"] + ".xodr"), y)
    print(len(os.listdir(YER)) - 1, "senaryo yazildi")


def tek(q):
    yol, ayar = q
    from araclar.kosu import kos
    from beyin import ayar as AY
    from beyin.arac import AracOlcu
    from beyin.harita import Harita
    from beyin.karar import Beyin
    from sim_hafif.sim import HafifSim
    d = json.load(open(yol, encoding="utf-8"))
    h = Harita(open(os.path.join(os.path.dirname(os.path.abspath(yol)), d["harita"]), encoding="utf-8").read(), os.path.basename(d["harita"])[:-5], onbellek=KLASOR)
    a = AracOlcu(**d["arac"])
    b = Beyin(h, a, tuple(d["B"]), ayar=getattr(AY, ayar))
    try:
        r = kos(HafifSim(a, *d["A"], engeller=[np.array(e) for e in d["engeller"]], tohum=0), b, sure_sinir=d.get("sure_siniri_sn", 600))
    except Exception as e:
        r = {"vardi": 0, "bitis": "HATA %s: %s" % (type(e).__name__, e)}
    return {"senaryo": d["ad"], "asama": d.get("asama", ""), **{k: r.get(k, "") for k in ("vardi", "carpti", "yol_disi", "sure_sn", "yol_m", "en_yakin_m", "en_cok_tasma_m", "bildirim", "bitis")}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ne", choices=["yaz", "kos"])
    ap.add_argument("yol", nargs="?", default=YER)
    ap.add_argument("--ayar", default="VARSAYILAN")
    a = ap.parse_args()
    if a.ne == "yaz":
        return yaz()
    F = sorted(os.path.join(a.yol, f) for f in os.listdir(a.yol) if f.endswith(".json")) if os.path.isdir(a.yol) else [a.yol]
    if not F:
        sys.exit("senaryo yok: " + a.yol)
    with ProcessPoolExecutor(int(os.environ.get("SUREC", min(12, len(F))))) as e:
        R = list(e.map(tek, [(f, a.ayar) for f in F]))
    c = os.path.join(KOK, "sonuclar", "ortak_sinav_%s.csv" % os.path.basename(os.path.normpath(a.yol)).replace(".json", ""))
    with open(c, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, R[0])
        w.writeheader()
        w.writerows(R)
    for s in dict.fromkeys(r["asama"] for r in R):
        q = [r for r in R if r["asama"] == s]
        print("%s: vardı %d/%d, çarpma %d, ortalama süre %.0f sn" % (s, sum(int(r["vardi"]) for r in q), len(q), sum(int(r["carpti"] or 0) for r in q), np.mean([float(r["sure_sn"] or 600) for r in q])))
    print(c)


if __name__ == "__main__":
    main()
