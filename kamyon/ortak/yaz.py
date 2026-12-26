"""Senaryolari ortak bicime cevirir: logs/ortak/<takim>/<ad>.json

  ./py -m ortak.yaz bizim_dosya                     senaryolar/*.json (60)            [bizim ortam]
  ./py -m ortak.yaz bizim <ilk> <adet> <klasor>     bizim uretecten yeni S1-S3        [bizim ortam]
  ortam/kuzey ... -m ortak.yaz kuzey <ilk> <adet> <klasor>   Kuzey'in ureteci: surus, enkaz, kapali   [ortam/kuzey]
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from ortak.cekirdek import KOK

YER = os.path.join(KOK, "logs", "ortak")


def _koy(klasor, d):
    os.makedirs(os.path.join(YER, klasor), exist_ok=True)
    json.dump(d, open(os.path.join(YER, klasor, d["ad"] + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
    return d["ad"]


def bizim(a):
    klasor, sn, h_ad = a
    from shapely.geometry import Polygon
    from beyin.haritalar import KLASOR, yukle
    from ortak.harita_kur import grafa
    h = yukle(h_ad)
    G, b, z, uz = grafa(h, sn["A"], sn["B"])
    E = [Polygon(np.array(e)).buffer(0) for e in sn["engeller"]]
    d = {"ad": sn["ad"], "takim": "bizim", "tur": sn["asama"], "harita": h_ad, "yol_wkt": h.yol_poligonu().wkt, "engeller": [[e.wkt, 1.5, "enkaz"] for e in E], "hareketli": [],
         "A": [float(q) for q in sn["A"]], "B": [[float(sn["B"][0]), float(sn["B"][1])]], "B_poz": [float(q) for q in sn["B"]], "cikmaz": False, "kapatan": [e.wkt for e in E] if sn["asama"] == "S3" else [],
         "G": G, "bas": b, "hedef": z, "yol": None, "esleme_m": uz}
    return _koy(klasor, d)


def _uret(a):
    klasor, asama, t = a
    from araclar.senaryo import senaryo
    s = senaryo(asama, t)
    return bizim((klasor, {**s, "ad": "%s_%d" % (asama, t)}, s["harita"]))


def kuzey(a):
    klasor, aile, t = a
    from sim import rota, senaryo
    s = senaryo.AILE[aile](t)
    n = s.G.nodes[s.hedef]
    B = []
    for u in s.G.predecessors(s.hedef):
        c = rota.cizgi(s.G, u, s.hedef, rota.secilen(s.G, u, s.hedef)[1])
        p = c.interpolate(c.length - 5.0)
        B.append([p.x, p.y])
    d = {"ad": s.ad, "takim": "kuzey", "tur": aile, "alt_tur": s.tur, "harita": None, "yol_wkt": s.dunya.yol.wkt, "engeller": [[e.sekil.wkt, e.yukseklik, e.tur] for e in s.dunya.engeller],
         "hareketli": [{"izler": [[float(q) for q in z] for z in h.izler], "r": h.r, "yukseklik": h.yukseklik, "tur": h.tur, "tetik": h.tetik} for h in s.dunya.hareketli],
         "A": [float(q) for q in s.poz], "B": B, "B_poz": None, "cikmaz": not s.varis_beklenir, "kapatan": [e.sekil.wkt for e in s.dunya.engeller if e.tur == "enkaz"] if s.kapali else [],
         "G": {"nodes": {str(k): [v["x"], v["y"]] for k, v in s.G.nodes(data=True)}, "edges": [[u, v, float(q["width"]), q["geometry"].wkt] for u, v, q in s.G.edges(data=True)]},
         "bas": s.bas, "hedef": s.hedef, "yol": [int(q) for q in s.yol]}
    return _koy(klasor, d)


def main():
    ne = sys.argv[1]
    if ne == "bizim_dosya":
        K = os.path.join(KOK, "senaryolar")
        L = []
        for f in sorted(os.listdir(K)):
            if f.endswith(".json"):
                s = json.load(open(os.path.join(K, f), encoding="utf-8"))
                L.append(("bizim60", s, os.path.basename(s["harita"])[:-5]))
        f = bizim
    else:
        ilk, n, k = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        L = [(k, a, t) for a in (("S1", "S2", "S3") if ne == "bizim" else ("surus", "enkaz", "kapali")) for t in range(ilk, ilk + n)]
        f = _uret if ne == "bizim" else kuzey
    with ProcessPoolExecutor(int(os.environ.get("SUREC", 12))) as e:
        R = list(e.map(f, L))
    print(len(R), "senaryo yazildi:", L[0][0])


if __name__ == "__main__":
    main()
