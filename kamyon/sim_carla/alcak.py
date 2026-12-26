"""Asama 17: alcak enkaz (CARLA).

  ./py -m sim_carla.alcak engel 0 8                gelistirme: 8 yolculuk, seridin ortasinda 10-30 cm'lik parca dizisi
  ./py -m sim_carla.alcak engel 28000 10 --sinav 1 -> sonuclar/alcak_carla.csv       (15-30 cm)
  ./py -m sim_carla.alcak on 28100 5 --sinav 1     10 cm'lik parcalar (olcut degil)
  ./py -m sim_carla.alcak bos 28200 8 --sinav 1    engelsiz surus: yanlis alarm
"""
import argparse
import csv
import math
import os
import sys
import time
import carla
import numpy as np
from beyin.haritalar import KOK, yukle
from sim_carla import sim as S
from sim_carla.sahne import KUP, _mesh
from sim_carla.sinav import KASABA

ALAN = ["sinav", "ne", "tohum", "harita", "yukseklik_m", "goruldu", "ilk_gorulme_m", "ustunden_gecti", "vardi", "carpti", "yol_disi", "en_yakin_m", "yanlis_alarm", "sure_sn", "yol_m", "bitis", "olaylar"]


def tek(c, w, h, arac, ne, tohum, kamyon, ayar="TUR4"):
    from shapely.geometry import Polygon
    from araclar.konum_hatasi import yap
    from araclar.kosu import kos
    from araclar.senaryo import _engel_yeri, yolculuk
    from beyin import ayar as AY
    from beyin.karar import Beyin
    S.temizle(w)
    rng = np.random.default_rng(tohum * 1000 + 17)
    for _ in range(50):
        A, B, yol = yolculuk(h, arac, rng, en_az=160 if ne != "bos" else 250, en_cok=420, donus=0 if ne != "bos" else 1)
        yer = _engel_yeri(h, yol, rng, arac, en_dar=6.4) if ne != "bos" else 1
        if yer:
            break
    K, ids, boy = [], [], 0.0
    sim = S.CarlaSim(w, *A, kamyon=kamyon, kaldirim=True)
    if ne != "bos":
        boy = 0.10 if ne == "on" else float(rng.uniform(0.15, 0.30)) if tohum >= 1000 else (0.1, 0.15, 0.2, 0.3)[tohum % 4]
        x, y, a = yer[:3]
        u, n = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        m = max(3, int(round(float(rng.uniform(0.6, 1.2)) / boy)))
        g_ = w.ground_projection(carla.Location(float(x), float(-y), 3.0), 10.0)      # gercek yuzey: Town02'de yol, haritadaki yukseklikten 19 cm yukarida
        z0 = g_.location.z if g_ else sim._zemin(x, y)
        kom = []
        for j in range(m):                                        # yan yana kupler: 0,6-1,2 m genis, 'boy' yuksekliginde dizi
            q = np.array([x, y]) + n * (j - (m - 1) / 2) * boy * 1.02 + u * float(rng.uniform(-0.05, 0.05))
            kom.append(_mesh(w.get_blueprint_library(), KUP, *q, z0 + boy / 2 + 0.005, boy, a))
        ids = [r.actor_id for r in c.apply_batch_sync(kom, True) if not r.error]
        g = m * boy * 1.02 / 2
        K = [np.array([x, y]) + i * boy / 2 * u + k * g * n for i, k in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        assert len(ids) == m
    b = Beyin(h, arac, B, ayar=getattr(AY, ayar), kayma=S.KAYMA.get(kamyon, (0.0, 0.0)))
    P = Polygon(K) if len(K) else None
    en, asil = [99.0], sim.uygula

    def uygula(k):
        asil(k)
        if P is not None:
            en[0] = min(en[0], Polygon(arac.kose(sim.x, sim.y, sim.aci)).distance(P))
    sim.uygula = uygula
    sim.poli = []
    t = time.time()
    try:
        r = kos(sim, b, hata=yap("sabit", 0.6, tohum), sure_sinir=300)
    finally:
        sim.kapat()
        for i in ids:
            q = w.get_actor(i)
            if q:
                q.destroy()
        w.tick()
    O = [q for q in b.olay if q["olay"] == "alcak_engel"]
    dogru = [q for q in O if P is not None and math.dist(q["yer"], yer[:2]) < 2.5]
    r.update(ne=ne, tohum=tohum, harita=h.ad, yukseklik_m=round(boy, 2), goruldu=int(bool(dogru)), ilk_gorulme_m=dogru[0]["uzaklik"] if dogru else "", ustunden_gecti=int(en[0] <= 0), en_yakin_m=round(en[0], 2), yanlis_alarm=len(O) - len(dogru),
             olaylar=" ".join("%s@%.0f" % (q["olay"], q["t"]) for q in b.olay)[:300], kare_sn=round(sim.adim_no / (time.time() - t), 1))
    if len(O) > len(dogru):
        print("   yanlis:", [q for q in O if q not in dogru][:5], flush=True)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ne", choices=["engel", "on", "bos"])
    ap.add_argument("ilk", type=int)
    ap.add_argument("adet", type=int)
    ap.add_argument("--sinav", type=int, default=0)
    ap.add_argument("--port", type=int, default=2000)
    ap.add_argument("--kamyon", default=S.BUYUK)
    a = ap.parse_args()
    if (a.ilk >= 1000) != bool(a.sinav):
        sys.exit("Tohum 1000+ yalniz --sinav ile")
    yol = os.path.join(KOK, "sonuclar" if a.sinav else "logs", "alcak_carla.csv")
    var = {(r["ne"], int(r["tohum"])) for r in csv.DictReader(open(yol, encoding="utf-8"))} if os.path.exists(yol) and a.sinav else set()
    try:
        c, w, ad = S.baglan(a.port), None, None
        for kas, t in sorted((KASABA[(t // 2) % 2], t) for t in range(a.ilk, a.ilk + a.adet) if (a.ne, t) not in var):
            if kas != ad:
                w, h, ad = S.kasaba(c, kas), yukle(kas), kas
                S.senkron(w)
                S.temizle(w)
                p = next(p for p in h.parcalar if not p.kavsak and p.uz > 30)
                s = S.CarlaSim(w, *p.xy[10], p.aci[10], lidar=False, kamyon=a.kamyon)
                arac = s.arac
                s.kapat()
            r = tek(c, w, h, arac, a.ne, t, a.kamyon)
            r["sinav"] = a.sinav or ""
            yeni = not os.path.exists(yol)
            with open(yol, "a", newline="", encoding="utf-8") as f:
                q = csv.DictWriter(f, ALAN, extrasaction="ignore")
                if yeni:
                    q.writeheader()
                q.writerow(r)
            print({k: r.get(k) for k in ALAN[1:] + ["kare_sn"]}, flush=True)
        S.senkron(w, False) if w else None
    except RuntimeError as e:
        print("SUNUCU HATASI:", e, flush=True)
        os._exit(3)
    print("KOSU BITTI", flush=True)


if __name__ == "__main__":
    main()
