"""Tur 4, A4: GERCEK yikik binalar + modelin GERCEK isaretleriyle uydu yarisi (OLCUTLER4.md, 1).

  ./py -m araclar.gercek_yaris duman              kod denemesi: hasar SAHTE (isaretlerin kendisi), sure yazmaz
  ./py -m araclar.gercek_yaris sinav 50000 200    bir kez -> sonuclar/gercek_yaris.csv, gercek_yaris_eslesme.csv
  ./py -m araclar.gercek_yaris tablo
Yikik dosyasi git'te yoktur (veri/maras_gercek_yikik.geojson). Kapanma hala varsayimdir: yol basina tek zar.
"""
import argparse
import csv
import hashlib
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from araclar import dunya as W
from araclar.istatistik import ortalama_ga
from araclar.uydu_yarisi import cift, graf, servis_yap, surus
from beyin.haritalar import KOK

DOSYA = os.path.join(KOK, "veri", "maras_gercek_yikik.geojson")
OZET = "81d3d649806e1113b292e3d0fa75accb8150ddcf777c7cf9157796604fc1cb5e"
KESISIM, KUTU = 0.30, 520.0                       # esleme: kesisim / kucuk alan; harita kutusunun yarisi
MODEL = (0.47, 0.65)                              # onceden yazili: isaretlerin dogrulugu, yikiklarin bulunma orani
ORANLAR = (0.3, 0.4, 0.5, 0.6, 0.7)
YONTEM = ("a_uydu_yok", "b2_s7_yedekli", "c1_beklenen", "d_gercegi_bilen")
CIKTI = os.path.join(KOK, "sonuclar", "gercek_yaris.csv")
D = {}


def esle(B, P):
    """Her parca icin eslesen bina numaralari."""
    from shapely import STRtree
    T = STRtree(B)
    return [[int(i) for i in T.query(p, predicate="intersects") if B[i].intersection(p).area >= KESISIM * min(B[i].area, p.area)] for p in P]


def kur(yikik):
    """yikik: gercek yikik poligonlar (harita ekseni). Bina listesini genisletir. -> sayilar"""
    from araclar.maras import binalar as isaretler
    ic = lambda p: abs(p.centroid.x) < KUTU and abs(p.centroid.y) < KUTU
    W.ek_koy([])
    B = list(W.binalar())
    n0 = len(B)
    Y = [p for p in yikik if ic(p)]
    M = [(p.buffer(0), s) for p, s, _ in isaretler() if ic(p)]
    say = {"yikik_dosyada": len(yikik), "yikik_haritada": len(Y), "isaret_haritada": len(M), "osm_bina": n0}
    e = esle(B, Y)
    ek = [p for p, q in zip(Y, e) if not q]
    say["eslesmeyen_yikik_eklendi"] = len(ek)
    B += ek
    e = esle(B, [p for p, _ in M])
    ek2 = [p for (p, _), q in zip(M, e) if not q]
    say["eslesmeyen_isaret_eklendi"] = len(ek2)
    B += ek2
    W.ek_koy(B[n0:])
    B = W.binalar()
    yik, isa = np.zeros(len(B), bool), np.zeros(len(B), int)
    for q in esle(B, Y):
        yik[q] = True
    for (_, s), q in zip(M, esle(B, [p for p, _ in M])):
        isa[q] = np.maximum(isa[q], 2 if s == "kapat" else 1)
    say.update(yikik_bina=int(yik.sum()), isaretli_bina=int((isa > 0).sum()), kapat_isaretli=int((isa == 2).sum()), isaretli_ve_yikik=int((yik & (isa > 0)).sum()))
    say["isaretlerin_dogrulugu"] = round(say["isaretli_ve_yikik"] / max(1, say["isaretli_bina"]), 3)
    say["yikiklarin_bulunan_orani"] = round(say["isaretli_ve_yikik"] / max(1, say["yikik_bina"]), 3)
    D.update(yik=yik, isa=isa)
    V, no = W.yerler(), W.yol_no()
    s, b = np.array([y.sinif == "kapat" for y in V]), np.array([y.bina for y in V])
    say["yol_parcasi"] = int(no.max()) + 1
    say["kapanabilecek_yol"] = len(np.unique(no[yik[b] & s]))
    say["yalniz_belirsiz_yol"] = len(set(np.unique(no[yik[b] & ~s])) - set(np.unique(no[yik[b] & s])))
    return say


def dunya(tohum, pi):
    return W.Dunya(tohum, D["yik"], D["isa"], W._kapat_yol(np.random.default_rng(tohum * 104729 + 7), D["yik"], pi), *MODEL)


def tek(a):
    tohum, pi = a
    d = dunya(tohum, pi)
    A, H, uz = cift(d, tohum)
    R = []
    for y in YONTEM:
        r = surus(servis_yap(y, d, yol_pi=pi), d.kapali, A, H)
        R.append(dict(oran=pi, tohum=tohum, yontem=y, vardi=r["vardi"], sure_sn=round(r["sure"], 1), yol_m=round(r["yol"]), cikmaz=r["cikmaz"], neden=r["neden"], en_kisa_m=round(uz), kapali_yol=int(d.kapali.sum())))
    return R


def tablo(R):
    f = lambda x: "%+.0f (%+.0f … %+.0f)%s" % (*(g := ortalama_ga(x)), " **kesin**" if g[2] < 0 or g[1] > 0 else "")
    print("| Kapanma oranı | Kapalı yol (ort.) | Uydu yok | S7 yedekli | Yeni yöntem | Gerçeği bilen | Yeni − uydusuz | Yeni − S7 yedekli | Vardı (yeni) |\n|---|---|---|---|---|---|---|---|---|")
    for p in ORANLAR:
        S = {y: {int(r["tohum"]): r for r in R if float(r["oran"]) == p and r["yontem"] == y} for y in YONTEM}
        T = sorted(S[YONTEM[0]])
        a, b, c, d = (np.array([float(S[y][t]["sure_sn"]) for t in T]) for y in YONTEM)
        print("| %%%.0f | %.0f | %.0f | %.0f | %.0f | %.0f | %s | %s | %d/%d |" % (100 * p, np.mean([int(S[YONTEM[0]][t]["kapali_yol"]) for t in T]), a.mean(), b.mean(), c.mean(), d.mean(), f(c - a), f(c - b), sum(int(S["c1_beklenen"][t]["vardi"]) for t in T), len(T)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ne", choices=["duman", "sinav", "tablo"])
    ap.add_argument("ilk", type=int, nargs="?", default=0)
    ap.add_argument("adet", type=int, nargs="?", default=2)
    a = ap.parse_args()
    if a.ne == "tablo":
        return tablo(list(csv.DictReader(open(CIKTI, encoding="utf-8"))))
    if a.ne == "duman":
        from araclar.maras import binalar as isaretler
        say = kur([p.buffer(0) for p, _, _ in isaretler()][::2])
        assert say["isaretlerin_dogrulugu"] < 0.8 and D["yik"].any()
        R = [r for t in range(a.adet) for r in tek((t, 0.5))]
        assert all(r["sure_sn"] > 0 for r in R) and len(R) == 4 * a.adet
        return print("duman testi tamam (sahte hasar):", say)
    if a.ilk < 1000 or os.path.exists(CIKTI):
        sys.exit("sinav tohumu 50000+ ve BIR KEZ kosulur")
    assert hashlib.sha256(open(DOSYA, "rb").read()).hexdigest() == OZET, "dosya ozeti tutmuyor"
    from shapely.geometry import Polygon
    from araclar.maras import metre
    say = kur([Polygon(metre(np.array(f["geometry"]["coordinates"][0])[:, :2])).buffer(0) for f in json.load(open(DOSYA))["features"]])
    graf()
    with ProcessPoolExecutor(int(os.environ.get("SUREC", 14))) as e:
        R = [r for q in e.map(tek, [(t, p) for p in ORANLAR for t in range(a.ilk, a.ilk + a.adet)], chunksize=4) for r in q]
    for yol, S in ((CIKTI, R), (CIKTI.replace(".csv", "_eslesme.csv"), [say])):
        with open(yol, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, S[0])
            w.writeheader()
            w.writerows(S)
    print("\n".join("%s: %s" % q for q in say.items()) + "\n")
    tablo(R)


if __name__ == "__main__":
    main()
