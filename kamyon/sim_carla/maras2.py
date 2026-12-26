"""Gercekci Kahramanmaras sahnesinde yolculuklar (Asama 14, 12, 11).

  ./py -m sim_carla.maras2 gercek 0 4                       gelistirme (gercek uydu isaretleri; tek tohumlarda bizim ekledigimiz engel)
  ./py -m sim_carla.maras2 gercek 25000 12 --sinav 1        -> sonuclar/maras_gercekci.csv
  ./py -m sim_carla.maras2 dunya 23007 1 --yontem c1_beklenen --video     Asama 12'nin uretilmis dunyasi
Konum: 0,6 m sabit kayma + kaldirimla duzeltme (TUR2 ayari).
"""
import argparse
import csv
import json
import math
import os
import sys
import time
import numpy as np
from araclar import maras as M, zincir as Z
from beyin import ayar as AY
from beyin.haritalar import KOK, yukle
from sim_carla import enkaz, sahne as SH, sim as S
from sim_carla.maras import bellek, dunya

ALAN = ["sinav", "sahne", "tohum", "yontem", "kamyon", "engel", "vardi", "carpti", "yol_disi", "sure_sn", "yol_m", "en_yakin_m", "en_cok_tasma_m", "yan_hata_ort_m", "yan_hata_p95_m", "bildirim", "bitis", "carpanlar", "kare_sn", "olaylar"]
KAMERA = {"arka": ((-10.5, 0, 5.6), (-14, 0, 0), 88), "kus": ((4, 0, 42), (-90, 0, 0), 78), "surucu": ((1.2, 0, 2.6), (-4, 0, 0), 95)}


def yolculuk(tohum, arac, bos_kapali=()):
    """Gercek uydu bilgisiyle surulebilen rastgele A-B; tek tohumlarda rotanin ortasina yakin, baska yolu olan bir engel yeri."""
    from araclar.senaryo import _yer
    h, rng = yukle("maras"), np.random.default_rng(tohum * 17 + 3)
    for _ in range(400):
        A, B = _yer(h, rng, True), _yer(h, rng)
        if math.dist(A[:2], B[:2]) < 300 or not (Z._uygun(h, *A) and Z._uygun(h, *B)):
            continue
        y = Z._rota(h, arac, A, B)
        if not y or not 450 < y[0].uz < 1300:
            continue
        if tohum % 2 == 0:
            return A, B, y[0], None
        Y, _ = Z._yerler(h, arac, A, B, y[0])
        if Y:
            return A, B, y[0], Y[len(Y) // 2]
    raise RuntimeError("yolculuk yok")


def kos_bir(w, sahne, tohum, yontem, arac, kamyon=S.KAMYON, engeller=(), video=None, ayar="TUR2", kayit_yolu=None):
    from araclar.konum_hatasi import yap
    from araclar.kosu import kos
    from beyin.karar import Beyin
    from sim_carla.sinav import Film
    h, ak, K, tur = yukle("maras"), [], [], ""
    kayma = S.KAYMA.get(kamyon, (0.0, 0.0))
    if sahne == "gercek":
        A, B, _, yer = yolculuk(tohum, arac)
        if yer:
            x, y, a, (r, l), _ = yer
            ak, K, tur, _ = enkaz.koy(w, np.random.default_rng(700 + tohum), (x, y, a), r + 0.02, l - 0.02, tur=enkaz.TURLER[(tohum // 2) % 5])
        b = Beyin(h, arac, B, servis=M.servis(None, arac), ayar=getattr(AY, ayar), kayma=kayma)
    else:
        from araclar import dunya as W, uydu_surus as US, uydu_yarisi as U
        d = W.uret(tohum, *W.ORAN["maras"])
        A_, H, _ = U.cift(d, tohum)
        b, A, _ = US.beyin_yap(d, yontem, A_, H, tohum)
        b.konum.kayma = kayma
    sim, olu = None, False
    try:
        sim = S.CarlaSim(w, *A, poligonlar=list(engeller) + K, kamera={k: KAMERA[k] for k in video.split(",")} if video else None, kamyon=kamyon, kaldirim=True)
        film = Film(sim, os.path.join(KOK, "videolar", "maras2_%s_%d_%s" % (sahne, tohum, yontem))) if video else None
        if film:
            asil = sim.uygula

            def uygula(k):
                asil(k)
                film.topla()
            sim.uygula = uygula
        from araclar.kayit import Canli
        H_, yan, onc = yap("sabit", 0.6, tohum), [], [None]
        kayit = Canli(h, arac, b, list(engeller) + K, "Canlı: CARLA, Kahramanmaraş")

        def hata(g):
            q, p, e = H_(g), b.konum.poz, onc[0]
            if p and e:
                yan.append(abs(-(p[0] - e.x) * math.sin(e.aci) + (p[1] - e.y) * math.cos(e.aci)))
            onc[0] = g
            return q
        t = time.time()
        r = kos(sim, b, hata=hata, sure_sinir=1200, kayit=kayit)
        r["kare_sn"] = round(sim.adim_no / (time.time() - t), 1)
        r["carpanlar"] = " ".join(sorted({q for _, q in sim.carpanlar}))
        if film:
            film.yaz()
        if kayit_yolu:
            from araclar.kayit import yaz
            yaz(kayit_yolu, kayit, h, arac, b, list(engeller) + K, "CARLA, " + sahne + " " + str(tohum))
    except RuntimeError:
        olu = True
        raise
    finally:
        if not olu:
            if sim:
                sim.kapat()
            for q in ak:
                q.destroy()
            w.tick()
    y = yan[25:] or [0.0]
    r.update(sahne=sahne, tohum=tohum, yontem=yontem, kamyon=kamyon.split(".")[-1], engel=tur or ("" if sahne == "gercek" else "dunya"), yan_hata_ort_m=round(float(np.mean(y)), 2), yan_hata_p95_m=round(float(np.percentile(y, 95)), 2),
             olaylar=" ".join("%s@%.0f" % (o["olay"], o["t"]) for o in b.olay)[:400])
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sahne", choices=["gercek", "dunya"])
    ap.add_argument("ilk", type=int)
    ap.add_argument("adet", type=int)
    ap.add_argument("--sinav", type=int, default=0)
    ap.add_argument("--yontem", default="")
    ap.add_argument("--video", default="", help="ornek: arka,kus,surucu")
    ap.add_argument("--kamyon", default=S.KAMYON)
    ap.add_argument("--port", type=int, default=2000)
    ap.add_argument("--dosya", default="maras_gercekci")
    a = ap.parse_args()
    if (a.ilk >= 1000) != bool(a.sinav):
        sys.exit("Tohum 1000+ yalniz --sinav ile")
    yol = os.path.join(KOK, "sonuclar" if a.sinav else "logs", a.dosya + ".csv")
    Y = a.yontem.split(",") if a.yontem else ["s7" if a.sahne == "gercek" else "c1_beklenen"]
    try:
        c, var, kurulu, w, arac = S.baglan(a.port), set(), None, None, None
        if os.path.exists(yol):
            var = {(r["sahne"], int(r["tohum"]), r["yontem"], r["kamyon"]) for r in csv.DictReader(open(yol, encoding="utf-8"))}
        for t in range(a.ilk, a.ilk + a.adet):
            for y in Y:
                if (a.sahne, t, y, a.kamyon.split(".")[-1]) in var and not a.video:
                    continue
                k = "gercek" if a.sahne == "gercek" else t
                if kurulu != k:
                    t0 = time.time()
                    c.set_timeout(200)
                    w = dunya(c, 0.0)
                    S.senkron(w)
                    w.tick()
                    if a.sahne == "gercek":
                        E = M.enkaz()
                        n = SH.kur(c, w)
                    else:
                        from araclar import dunya as W, uydu_surus as US
                        d = W.uret(t, *W.ORAN["maras"])
                        E = US.engeller(d)
                        n = SH.kur(c, w, yikik=[p for p, z in zip(W.binalar(), d.yikik) if z], enk=E)
                    c.set_timeout(60)
                    kurulu = k
                    print("sahne %.0f sn, parca %d / %d %s, bellek %s GB, ekran karti %d MB" % (time.time() - t0, *n, *bellek()), flush=True)
                    p = next(p for p in yukle("maras").parcalar if not p.kavsak and p.uz > 30)
                    s = S.CarlaSim(w, *p.xy[10], p.aci[10], lidar=False, kamyon=a.kamyon)
                    arac = s.arac
                    s.kapat()
                r = kos_bir(w, a.sahne, t, y, arac if a.kamyon != S.KAMYON else Z.CARLA_ARAC, a.kamyon, E, a.video)
                r["sinav"] = a.sinav or ""
                if not a.video:
                    yeni = not os.path.exists(yol)
                    with open(yol, "a", newline="", encoding="utf-8") as f:
                        q = csv.DictWriter(f, ALAN, extrasaction="ignore")
                        if yeni:
                            q.writeheader()
                        q.writerow(r)
                print({k: r.get(k) for k in ALAN[2:]}, flush=True)
        S.senkron(w, False) if w else None
    except RuntimeError as e:
        print("SUNUCU HATASI:", e, flush=True)
        os._exit(3)
    print("KOSU BITTI", flush=True)


if __name__ == "__main__":
    main()
