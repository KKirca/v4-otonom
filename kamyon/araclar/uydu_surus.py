"""Asama 12'nin graf benzetimini tam surusle dogrular (hafif simulator, Kahramanmaras, 5,2 m'lik kamyon).

  ./py -m araclar.uydu_surus gelistirme 0 12
  ./py -m araclar.uydu_surus sinav 23000 24 --sinav 1       (iki oran takimi) -> sonuclar/uydu_tam_surus.csv
"""
import argparse
import csv
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from araclar import dunya as W, uydu_yarisi as U
from araclar.istatistik import ortalama_ga, topla
from beyin.haritalar import KOK

YONTEM = ("a_uydu_yok", "c1_beklenen", "d_gercegi_bilen")


def engeller(d):
    """Gercekten kapali yerlere yolu boydan boya kesen moloz. -> [(N,2)]"""
    from araclar.senaryo import engel_yap, yol_araligi
    h, E = U.graf()[0], []
    for y in W.yerler():
        if d.kapali[y.no]:
            p, i = y.nokta[0]
            x, z, a = *h.parcalar[p].xy[i], float(h.parcalar[p].aci[i])
            r, l = yol_araligi(h, x, z, a)
            E.append(engel_yap(np.random.default_rng(d.tohum * 5000 + y.no), x, z, a, max(r, -8) - 0.4, min(l, 8) + 0.4, "moloz"))
    return E


def beyin_yap(d, yontem, A, H, tohum, ayar=None, bildirim=None):
    from araclar.zincir import CARLA_ARAC
    from beyin.ayar import TUR2
    from beyin.karar import Beyin
    h = U.graf()[0]
    P = h.parcalar
    s = U.servis_yap(yontem, d, bildirim_yolu=bildirim)
    a, b = (*P[A[0]].xy[A[1]], P[A[0]].aci[A[1]]), (*P[H[0][0]].xy[H[0][1]], P[H[0][0]].aci[H[0][1]])
    return Beyin(h, CARLA_ARAC, tuple(map(float, b)), servis=s, ayar=ayar or TUR2), tuple(map(float, a)), s


def tek(a):
    tohum, ad, y = a
    from araclar.kosu import kos
    from araclar.zincir import CARLA_ARAC
    from sim_hafif.sim import HafifSim
    d = W.uret(tohum, *W.ORAN[ad])
    A, H, uz = U.cift(d, tohum)
    g = U.surus(U.servis_yap(y, d), d.kapali, A, H)
    t0 = time.time()
    b, a_, s = beyin_yap(d, y, A, H, tohum)
    try:
        r = kos(HafifSim(CARLA_ARAC, *a_, engeller=engeller(d), tohum=tohum), b, sure_sinir=1800)
    except Exception as e:
        import traceback
        traceback.print_exc()
        r = {"vardi": 0, "carpti": 0, "yol_disi": 0, "sure_sn": 1800, "yol_m": 0, "bitis": "HATA " + str(e)}
    return dict(oran=ad, tohum=tohum, yontem=y, vardi=r["vardi"], carpti=r["carpti"], yol_disi=r["yol_disi"], sure_sn=r["sure_sn"], yol_m=r["yol_m"], cikmaz=len(b.servis.bildirimler), bitis=r["bitis"],
                graf_vardi=g["vardi"], graf_sure_sn=round(g["sure"], 1), graf_yol_m=round(g["yol"]), graf_cikmaz=g["cikmaz"], en_kisa_m=round(uz), islem_sn=round(time.time() - t0),
                olaylar=" ".join("%s@%.0f" % (o["olay"], o["t"]) for o in b.olay)[:500])


def ozet(R):
    v = [r for r in R if int(r["vardi"]) and int(r["graf_vardi"])]
    f = np.array([float(r["sure_sn"]) - float(r["graf_sure_sn"]) for r in v])
    o = np.array([float(r["sure_sn"]) / float(r["graf_sure_sn"]) for r in v])
    ayni = [r for r in v if int(r["cikmaz"]) == int(r["graf_cikmaz"])]
    print("tam surus vardi %d/%d, carpma %d, yol disi %d | graf vardi %d" % (sum(int(r["vardi"]) for r in R), len(R), sum(int(r["carpti"]) for r in R), sum(int(r["yol_disi"]) for r in R), sum(int(r["graf_vardi"]) for r in R)))
    print("tam - graf sure farki: ortanca %.0f sn, ortalama %+.0f, %%80'i %.0f … %+.0f | oran ortanca %.2f | cikmaz sayisi ayni %d/%d; onlarda oran ortanca %.2f" % (np.median(f), f.mean(), *np.percentile(f, [10, 90]), np.median(o), len(ayni), len(v), np.median([float(r["sure_sn"]) / float(r["graf_sure_sn"]) for r in ayni])))
    for ad in dict.fromkeys(r["oran"] for r in R):
        S = {y: {int(r["tohum"]): (float(r["sure_sn"]) if int(r["vardi"]) else 1800.0, float(r["graf_sure_sn"])) for r in R if r["oran"] == ad and r["yontem"] == y} for y in YONTEM}
        T = sorted(set.intersection(*(set(q) for q in S.values())))
        for y in YONTEM[1:]:
            for k, n in ((0, "tam sürüş"), (1, "graf")):
                print("%s | %s - a, %s: %+.0f (%+.0f … %+.0f) sn, n=%d" % (ad, y, n, *ortalama_ga([S[y][t][k] - S["a_uydu_yok"][t][k] for t in T]), len(T)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ne", choices=["gelistirme", "sinav"])
    ap.add_argument("ilk", type=int)
    ap.add_argument("adet", type=int)
    ap.add_argument("--sinav", type=int, default=0)
    a = ap.parse_args()
    if (a.ilk >= 1000) != bool(a.sinav):
        sys.exit("Tohum 1000+ yalniz --sinav ile")
    W.yerler(), U.graf()
    is_ = [(t, ad, y) for t in range(a.ilk, a.ilk + a.adet) for ad in W.ORAN for y in YONTEM]
    t = time.time()
    with ProcessPoolExecutor(int(os.environ.get("SUREC", 12))) as e:
        R = topla(e, tek, is_)
    yol = os.path.join(KOK, "sonuclar", "uydu_tam_surus.csv") if a.sinav else os.path.join(KOK, "logs", "uydu_tam_surus.csv")
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, R[0])
        w.writeheader()
        w.writerows(R)
    ozet(R)
    print("%.0f sn (yolculuk ort. %.0f) | %s" % (time.time() - t, np.mean([r["islem_sn"] for r in R]), yol))


if __name__ == "__main__":
    main()
