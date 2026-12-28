"""Yaya denemesi, hafif simulator (ortak hakem). OLCUT.md.

  ./py -m yaya_sinavi.kos                         gelistirme: 10 durum x 10 kosu x 2 surucu (tohum 0-9)
  ./py -m yaya_sinavi.kos --yalniz yatan25 --ilk 0 --adet 3 --beyin T4
  ./py -m yaya_sinavi.kos --beyin KOR --cikti kor  hakemin denetimi: insani goremeyen surucu carpmali
  ./py -m yaya_sinavi.kos ... --cikti ad --surdur  yarida kalan olcum: yazilmis satirlar atlanir
  bash yaya_sinavi/final.sh hafif                 FINAL (tohum 70000-70029): yalniz BIR kez; kesilirse ayni komut yalniz eksikleri kosar
Cikti: logs/yaya/<ad>.csv (her kosu biter bitmez bir satir), <ad>.jsonl ve <ad>.json (git'e girmez), ekrana tablo.
"""
import argparse
import functools
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from concurrent.futures.process import BrokenProcessPool
import numpy as np
import ortak.cekirdek as C
from yaya_sinavi import kayit, senaryo as Y

YER = os.path.join(C.KOK, "logs", "yaya")
FINAL = kayit.FINAL
FINAL_BEYIN, FINAL_ADET, YOL_DISI = "T4,T5,kuzey", 30, 0.30            # teker yol disina 0,30 m'den cok cikarsa "yol disi"
ALAN = ["beyin", "tur", "tohum", "carpti", "temas", "durulamaz", "olay_oldu", "en_yakin_m", "hiz_basta", "carpma_hizi", "cisme_carpti", "yol_disi", "bitis", "sure_sn", "bildirim", "duvar_sn", "olaylar"]


def _iz_oku(b, g):
    """Neden incelemesi icin: surucu o anda insani ne saniyor? (yalniz okur)"""
    q = [z.yer for z in g.L] or ([np.array(g.o["yatan"].centroid.coords[0])] if g.o["yatan"] is not None else [])
    if not q:
        return {}
    if hasattr(b, "b"):                                         # T4
        B = b.b
        iz = [(float(np.hypot(*(z.xy - p))), z) for z in B.takip.izler for p in q]
        d, z = min(iz, key=lambda k: k[0], default=(99, None))
        E = B.algi.engel
        return {"durum": B.durum, "iz": None if d > 1.5 else {"tur": z.tur, "v": round(float(np.hypot(*z.v)), 2), "boy": round(z.boy, 2), "tepe": round(z.tepe, 2), "kare": z.kare, "kayip": z.kayip}, "v_ek": B.surucu.v_ek if B.surucu.v_ek is None else round(float(B.surucu.v_ek), 2),
                "engel_m": round(float(min((np.hypot(*(E - p).T).min() for p in q), default=99)), 2) if len(E) else 99.0}
    H = b.s.harita
    u = H.uzaklik_oku(np.array([p[0] for p in q]), np.array([p[1] for p in q])) if H.i0 is not None else [99]
    return {"durum": b.s.durum, "engel_m": round(float(np.min(u)), 2), "hareketli_iz": [[round(float(np.hypot(*z["v"])), 2), z["n"]] for z in H.izler if min(np.hypot(*(z["p"] - p)) for p in q) < 1.5]}


def tek(a):
    tur, tohum, beyin = a
    kayit.tohum_denetle(tohum)
    t0 = time.time()
    sn, o = Y.yap(tur, tohum)
    g = Y.Gozcu(sn, o)
    import sim.dunya
    sinif, sira = sim.dunya.Hareketli, [g]

    class Liste(list):                                          # geri giderken insan sonradan eklenir
        pass
    nesne = {"b": None}
    if beyin == "kuzey":
        from ortak.kuzey import Kuzey as K
    else:
        from ortak.bizim import Bizim
        K = functools.partial(Bizim, ayar="T4" if beyin == "KOR" else beyin, tohum=tohum % 100000)
    izler = []

    def yap_(s, p):
        b = nesne["b"] = K(s, p)
        asil = b.adim

        def adim(t, dt, gnss, hiz, donme, yon, lidar):
            if beyin == "KOR" and lidar is not None:            # hakemin denetimi: insanin noktalari silinir, carpmasi beklenir
                c, s_ = math.cos(g.poz[2]), math.sin(g.poz[2])
                W = np.c_[g.poz[0] + lidar[:, 0] * c - lidar[:, 1] * s_, g.poz[1] + lidar[:, 0] * s_ + lidar[:, 1] * c]
                for q in g.sekiller():
                    lidar = lidar[(m := Y.shapely.distance(q, Y.shapely.points(W)) > 0.4)]
                    W = W[m]
            iv, di = asil(t, dt, gnss, hiz, donme, yon, lidar)
            if lidar is not None and (g.basladi is not None or o["yatan"] is not None):
                izler.append({"t": round(t, 2), "v": round(hiz, 2), "ivme": round(float(iv), 2), "uzak": round(min((Y.Polygon(C.dik(*g.poz)).distance(q) for q in g.sekiller()), default=99.0), 2), **_iz_oku(b, g)})
            return iv, di
        b.adim = adim
        return b
    n = 5                                                       # cekirdege 5 yer: gozcu + en cok 4 insan (olmayan insan uzakta durur)
    bos = lambda i: g if i == 0 else _Yer(g, i - 1)
    sn["hareketli"] = [{"izler": [(i,)], "r": 0, "yukseklik": 0, "tur": "insan", "tetik": None} for i in range(n)]
    sim.dunya.Hareketli = lambda izler, *k: bos(izler[0][0])
    r, neden = {}, ""
    try:
        r = C.kos(sn, yap_, "beyaz", tohum % 100000, sure=120.0)
        neden = r["neden"]
    except Y.Bitti as e:
        neden = str(e)
    except Exception as e:                                      # surucu hatasi: carpma yok sayilmaz, ayri yazilir
        import traceback
        neden = "HATA %s: %s | %s" % (type(e).__name__, e, traceback.format_exc()[-300:])
    finally:
        sim.dunya.Hareketli = sinif
    temas = g.son_degme() if r.get("carpti") else None
    b = nesne["b"]
    olay = (g.burun < 20) if o["yatan"] is not None else g.basladi is not None
    return {"beyin": beyin, "tur": tur, "tohum": tohum, "carpti": int(temas is not None), "temas": temas or "", "durulamaz": g.durulamaz, "olay_oldu": int(olay), "en_yakin_m": 0.0 if temas else round(g.en, 2), "hiz_basta": round(g.hiz_basta, 1),
            "carpma_hizi": round(g.v, 1) if temas else "", "cisme_carpti": int(bool(r.get("carpti")) and temas is None), "yol_disi": int(g.disari > YOL_DISI), "bitis": neden, "sure_sn": round(g.t, 1), "bildirim": len(b.bildirim) if b else "", "duvar_sn": round(time.time() - t0, 1),
            "olaylar": b.olay_metni()[-300:] if b else ""}, izler


def tek_yaz(a):
    """tek() + duzenegin kendi hatasi: satir yine yazilir, HATA sayilir (kayip)."""
    try:
        return tek(a)
    except Exception as e:
        return {**dict.fromkeys(ALAN, ""), "beyin": a[2], "tur": a[0], "tohum": a[1], "carpti": 0, "durulamaz": 0, "olay_oldu": 0, "en_yakin_m": 99.0, "cisme_carpti": 0, "yol_disi": 0, "bitis": "HATA duzenek %s: %s" % (type(e).__name__, e)}, []


class _Yer:
    """Cekirdegin gordugu insan; gercek insan Gozcu'nun listesinde."""
    tur = "insan"

    def __init__(self, g, i):
        self.g, self.i = g, i

    @property
    def yukseklik(self):
        return self.g.L[self.i].yukseklik if self.i < len(self.g.L) else 1.0

    def izle(self, *k):
        pass

    def sekil(self, t):
        return self.g.L[self.i].sekil() if self.i < len(self.g.L) else self.g.sekil()


def tablo(R):
    from yaya_sinavi import final_tablo
    print("\n" + final_tablo.hafif(R))


def isler(a):
    return [(t, s, b) for t in (a.yalniz.split(",") if a.yalniz else Y.TURLER) for s in range(a.ilk, a.ilk + a.adet) for b in a.beyin.split(",")]


def eksik(L, R):
    """Yazilmis satir asla yeniden kosulmaz."""
    var = {(r["tur"], int(r["tohum"]), r["beyin"]) for r in R}
    return [q for q in L if q not in var]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--beyin", default="T4,kuzey")
    ap.add_argument("--yalniz", default="")
    ap.add_argument("--ilk", type=int, default=0)
    ap.add_argument("--adet", type=int, default=10)
    ap.add_argument("--final", action="store_true")
    ap.add_argument("--surdur", action="store_true")
    ap.add_argument("--cikti", default="gelistirme")
    a = ap.parse_args()
    if a.final:
        kayit.final_ac()
        a.ilk, a.adet, a.yalniz, a.beyin, a.cikti, a.surdur = FINAL, FINAL_ADET, "", FINAL_BEYIN, "final", True
    elif not 0 <= a.ilk <= a.ilk + a.adet <= 100:
        sys.exit("Geliştirme tohumları 0-99. 70000+ yalnız final.sh ile.")
    elif a.cikti.startswith(("final", "carla_final")):
        sys.exit("'final' adı yalnız final içindir.")
    os.makedirs(YER, exist_ok=True)
    yol = os.path.join(YER, a.cikti)
    if os.path.exists(yol + ".csv") and not a.surdur:
        sys.exit("%s.csv var: --surdur ile sürdür ya da başka --cikti ver." % yol)
    L = isler(a)
    R = kayit.oku(yol + ".csv", ALAN)
    kalan = sorted(eksik(L, R), key=lambda q: q[2] != "T5")     # en uzun kosular once
    print("%d koşu; %d satır yazılmış, %d koşulacak" % (len(L), len(R), len(kalan)), flush=True)
    t0 = time.time()
    if kalan:
        with ProcessPoolExecutor(min(int(os.environ.get("SUREC", 14)), len(kalan))) as e:
            for f in as_completed([e.submit(tek_yaz, q) for q in kalan]):
                try:
                    r, iz = f.result()
                except BrokenProcessPool:                       # surec disaridan olduruldu: satir yazilmaz, surdurulur
                    sys.exit("KESINTI: işçi süreç öldü; aynı komut eksikleri sürdürür.")
                kayit.ekle_metin(yol + ".jsonl", json.dumps(["%s/%s/%d" % (r["beyin"], r["tur"], r["tohum"]), iz]) + "\n")
                kayit.ekle(yol + ".csv", ALAN, r)
                if r["carpti"] or r["cisme_carpti"] or not r["olay_oldu"] or r["bitis"].startswith("HATA"):
                    print({k: r[k] for k in ALAN if k != "olaylar"}, flush=True)
    R = kayit.oku(yol + ".csv", ALAN)
    I = {}
    for s in open(yol + ".jsonl", encoding="utf-8"):            # yalniz neden incelemesi icin; kesilen kosudan yarim satir kalabilir
        try:
            k, iz = json.loads(s)
            I[k] = iz
        except ValueError:
            pass
    json.dump(I, open(yol + ".json", "w"))
    tablo(R)
    print("%d / %d satır yazıldı, bu çalıştırma %.0f sn" % (len(R), len(L), time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
