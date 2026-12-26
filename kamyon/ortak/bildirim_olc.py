"""Tur 4 (a): "yol kapali" bildirimi DOGRU yola mi yaziliyor? Her bildirimde kapatilan serit parcalari gercekten engelli yolla karsilastirilir.

  ./py -m ortak.bildirim_olc gel_bizim,gel_kuzey --beyin SAKIN --hata beyaz,gezen --yalniz S3,K,E
dogru: kapatilan yollarin hepsi gercekten engelli | yanlis: engelsiz bir yol da kapatilmis | bos: hicbir yol kapatilmamis (yalniz kavsak ici) | gecilir: ortada kapatan engel yok (yanlis "kapali")
"""
import argparse
import functools
import os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from ortak.cekirdek import kos, yukle
from ortak.kos import YER


def gercek_yollar(h, sn):
    """Kapatan engelin uzerinde oldugu (kavsak disi) serit parcalari."""
    import shapely
    from shapely import wkt
    if not sn["kapatan"]:
        return set()
    U = shapely.union_all([wkt.loads(w) for w in sn["kapatan"]])
    G = {p.no for p in h.parcalar if not p.kavsak and len(p.xy) > 1 and shapely.LineString(p.xy).distance(U) < 0.8}
    for p in list(G):                                             # karsi serit ayni yoldur (engel oraya az tasmis olabilir)
        q = h.parcalar[p]
        i = int(np.argmin(shapely.distance(U, shapely.points(q.xy))))
        k = h.karsi_serit(*q.xy[i], q.aci[i], yari=8.0)
        if k and not h.parcalar[k[0]].kavsak:
            G.add(k[0])
    return G


def tek(a):
    takim, ad, beyin, hata = a
    from ortak.bizim import Bizim, harita
    sn = yukle(os.path.join(YER, takim, ad))
    tohum = int("".join(c for c in sn["ad"].split("-")[0] if c.isdigit())[-5:])
    h, L, tut = harita(sn), [], {}
    G = gercek_yollar(h, sn)

    def yap(sn_, poz):
        b = Bizim(sn_, poz, ayar=beyin, tohum=tohum)
        tut["b"] = b
        asil = b.b.servis.bildir

        def bildir(t, x, y, aci, *k, **m):
            r = asil(t, x, y, aci, *k, **m)
            K = {p for p in range(len(h.parcalar)) if "%d/%d/%d" % h.parcalar[p].anahtar in r["kapanan_yol"]}
            yol = {p for p in K if not h.parcalar[p].kavsak}
            gx, gy, ga = b.gercek
            on = np.array([gx + 3 * np.cos(ga), gy + 3 * np.sin(ga)])
            i = h.agac.query_ball_point(on, 6.0)
            L.append({"senaryo": sn["ad"], "hata": hata, "t": round(t, 1), "sonuc": "gecilir" if not G else "bos" if not yol else "yanlis" if yol - G else "dogru",
                      "kavsakta": bool(i and h.Nk[i].any()), "donusten_sonra": any(o["olay"] in ("manevra", "geri") for o in b.b.olay), "x": x, "y": y, "kapanan": sorted(yol), "gercek": sorted(G)})
            return r
        b.b.servis.bildir = bildir
        return b
    r = kos(sn, yap, hata, tohum)
    for q in L:
        q["vardi"] = r["vardi"]
    return L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("takim")
    ap.add_argument("--beyin", default="SAKIN")
    ap.add_argument("--hata", default="beyaz,gezen")
    ap.add_argument("--yalniz", default="S3,K,E")
    a = ap.parse_args()
    I = [(t, f, a.beyin, x) for t in a.takim.split(",") for f in sorted(os.listdir(os.path.join(YER, t))) if f.startswith(tuple(a.yalniz.split(","))) for x in a.hata.split(",")]
    with ProcessPoolExecutor(min(len(I), int(os.environ.get("SUREC", 16)))) as e:
        R = [q for L in e.map(tek, I) for q in L]
    print("bildirim:", len(R), dict(Counter(q["sonuc"] for q in R)))
    print("donusten sonra:", dict(Counter(q["sonuc"] for q in R if q["donusten_sonra"])), "| kavsakta dururken:", dict(Counter(q["sonuc"] for q in R if q["kavsakta"])))
    for q in R:
        if q["sonuc"] != "dogru":
            print(q)


if __name__ == "__main__":
    main()
