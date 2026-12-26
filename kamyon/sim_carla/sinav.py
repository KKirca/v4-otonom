"""CARLA'da sinav / gelistirme kosusu. Yarim kalirsa kaldigi senaryodan surer (CSV'de olan tohum atlanir).

  ./py -m sim_carla.sinav S1 0 6                       gelistirme -> logs/gelistirme_S1_carla.csv
  ./py -m sim_carla.sinav S1 1000 10 --sinav 1         sinav      -> sonuclar/S1_carla.csv
  ... --video                                          videolar/<asama>_carla_<tohum>_{arka,kus}.mp4
"""
import argparse
import csv
import math
import os
import subprocess
import sys
import time
import numpy as np
from beyin.haritalar import KOK, yukle
from sim_carla import enkaz, sim as S

KASABA = ("Town02_Opt", "Town01_Opt")
ALAN = ["sinav", "tohum", "harita", "tur", "bosluk_m", "vardi", "carpti", "yol_disi", "sure_sn", "yol_m", "en_yakin_m", "en_cok_tasma_m",
        "sapma_p95_m", "bildirim", "bitis", "carpanlar", "kare_sn", "olaylar"]
KAMERA = {"arka": ((-9.5, 0, 5.0), (-14, 0, 0), 90), "kus": ((3, 0, 32), (-90, 0, 0), 75)}


class Film:
    """Kare kuyruklarini mp4'e yazar; en cok 60 sn olacak bicimde sonradan hizlandirilir."""

    def __init__(self, sim, kok):
        self.sim, self.kok, self.F = sim, kok, {k: [] for k in sim.kamera}

    def topla(self):
        from PIL import Image
        for ad, q in self.sim.kamera.items():
            while not q.empty():
                m = q.get()
                a = np.frombuffer(m.raw_data, dtype=np.uint8).reshape(m.height, m.width, 4)[:, :, 2::-1]
                self.F[ad].append(np.asarray(Image.fromarray(a).resize((960, 544))))

    def yaz(self, en_cok=58, fps=20):
        import imageio.v2 as imageio
        for ad, F in self.F.items():
            if F:
                k = max(1, math.ceil(len(F) / (en_cok * fps)))
                w = imageio.get_writer("%s_%s.mp4" % (self.kok, ad), fps=fps, codec="libx264", quality=6, macro_block_size=16)
                for f in F[::k]:
                    w.append_data(f)
                w.close()


def tek(w, asama, tohum, h, arac, video=False, kayit=None, kamyon=S.KAMYON, konum=None, ayar="TUR1"):
    """konum: (hata turu, metre, duzeltme acik mi) -> Asama 9"""
    from araclar.kosu import kos
    from araclar.senaryo import senaryo
    from beyin import ayar as AY
    from beyin.karar import Beyin
    sn = senaryo(asama, tohum, haritalar=(h.ad,), arac=arac)
    S.temizle(w)
    A, K, tur, bosluk = [], [], "", ""
    if asama != "S1":
        d0, d1 = sn["aralik"]
        r, l = sn["kenar"]
        d0, d1 = max(d0, r + 0.02), min(d1, l - 0.02)
        A, K, tur, (e0, e1) = enkaz.koy(w, np.random.default_rng(tohum * 1000 + 9), sn["engel_yeri"], d0, d1)
        bosluk = round(max(l - e1, e0 - r), 2)
    sim, b, olu = None, None, False
    try:
        sim = S.CarlaSim(w, *sn["A"], poligonlar=K, kamera=KAMERA if video else None, kamyon=kamyon, kaldirim=bool(konum), zemin_isin=getattr(AY, ayar).zemin_isin)
        b = Beyin(h, arac, sn["B"], konum_duzelt=bool(konum and konum[2]), kayma=S.KAYMA.get(kamyon, (0.0, 0.0)), ayar=getattr(AY, ayar))
        hata, yan = None, []
        if konum:
            from araclar.konum_hatasi import yap
            H, onc = yap(konum[0], konum[1], tohum), [None]

            def hata(g):
                q = H(g) if H else g
                p, e = (b.konum.poz, onc[0]) if konum[2] else ((q.x, q.y), g)
                if p and e:                                       # yalniz olcum
                    yan.append(abs(-(p[0] - e.x) * math.sin(e.aci) + (p[1] - e.y) * math.cos(e.aci)))
                onc[0] = g
                return q
        film = Film(sim, os.path.join(KOK, "videolar", "%s_carla_%d" % (asama, tohum))) if video else None
        if film:
            asil = sim.uygula

            def uygula(k):
                asil(k)
                film.topla()
            sim.uygula = uygula
        t = time.time()
        r = kos(sim, b, kayit=kayit, hata=hata)
        if konum:
            y = yan[25:] or [0.0]
            r.update(ayar=ayar, asama=asama, hata=konum[0], hata_m=konum[1], duzeltme="açık" if konum[2] else "kapalı", yan_hata_ort_m=round(float(np.mean(y)), 2), yan_hata_p95_m=round(float(np.percentile(y, 95)), 2))
        r["kare_sn"] = round(sim.adim_no / (time.time() - t), 1)
        if film:
            film.yaz()
        r["carpanlar"] = " ".join(sorted({a for _, a in sim.carpanlar}))
    except RuntimeError:                                                  # sunucu cevap vermiyor: her silme 60 sn bekler, temizlige girme
        olu = True
        raise
    finally:
        if not olu:
            if sim:
                sim.kapat()
            for a in A:
                a.destroy()
            w.tick()
    r.update(tohum=tohum, harita=h.ad, tur=tur, bosluk_m=bosluk, olaylar=" ".join("%s@%.0f" % (o["olay"], o["t"]) for o in b.olay))
    sn["engeller"] = K
    return r, sn


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("asama")
    ap.add_argument("ilk", type=int)
    ap.add_argument("adet", type=int)
    ap.add_argument("--sinav", type=int, default=0)
    ap.add_argument("--video", action="store_true", help="yalniz video icin; CSV'ye yazmaz")
    ap.add_argument("--resim", action="store_true")
    ap.add_argument("--port", type=int, default=2000)
    ap.add_argument("--ayar", default="VARSAYILAN")
    ap.add_argument("--kamyon", default=S.KAMYON)
    ap.add_argument("--dosya", default="", help="CSV adi (konum kipinde)")
    ap.add_argument("--konum", default="", help="Asama 9: sabit:0.6:acik ya da sabit:0.6:kapali")
    ap.add_argument("--kasaba", default="", help="tek kasaba (gelistirmede)")
    a = ap.parse_args()
    if (a.ilk >= 1000) != bool(a.sinav):
        sys.exit("Tohum 1000+ yalniz --sinav ile kosulur; gelistirme 0-99")
    dosya = os.path.join(KOK, "sonuclar", a.asama + "_carla.csv") if a.sinav else os.path.join(KOK, "logs", "gelistirme_%s_carla.csv" % a.asama)
    konum, alan = None, ALAN
    if a.konum:
        from araclar.konum_sinav import ALAN as alan
        q = a.konum.split(":")
        konum = (q[0], float(q[1]), q[2] == "acik")
        dosya = os.path.join(KOK, "sonuclar", "konum_carla.csv") if a.sinav else os.path.join(KOK, "logs", "gelistirme_konum_carla.csv")
        if a.dosya:
            dosya = os.path.join(KOK, "sonuclar" if a.sinav else "logs", a.dosya + ".csv")
    var = set()
    devam = bool(a.sinav) or os.environ.get("NOBET_DENEME", "1") != "1"    # nobetci yeniden actiysa gelistirme kosusu da kaldigi yerden surer
    if devam and os.path.exists(dosya):
        var = {(int(r["sinav"] or 0), int(r["tohum"])) for r in csv.DictReader(open(dosya, encoding="utf-8"))
               if not konum or (r["asama"], r["hata"], float(r["hata_m"]), r["duzeltme"]) == (a.asama, konum[0], konum[1], "açık" if konum[2] else "kapalı")}
    is_ = [(KASABA[t % 2] if not a.kasaba else a.kasaba, t) for t in range(a.ilk, a.ilk + a.adet)]
    is_ = sorted([q for q in is_ if a.video or (a.sinav, q[1]) not in var], key=lambda q: (q[0] != KASABA[0], q[1]))
    try:
        c = S.baglan(a.port)
        w, ad, n = None, None, 0
        for kas, t in is_:
            if kas != ad:
                w = S.kasaba(c, kas)
                S.senkron(w)
                S.temizle(w)
                ad, h = kas, yukle(kas)
                p = next(p for p in h.parcalar if not p.kavsak and p.uz > 30)
                s = S.CarlaSim(w, *p.xy[10], p.aci[10], lidar=False, kamyon=a.kamyon)
                arac = s.arac
                s.kapat()
            kayit = [] if a.resim else None
            r, sn = tek(w, a.asama, t, h, arac, a.video, kayit, konum=konum, ayar=a.ayar, kamyon=a.kamyon)
            r["sinav"] = a.sinav or ""
            if kayit:
                from araclar.ciz import ozet
                ozet(os.path.join(KOK, "logs", "%s_carla_%d.png" % (a.asama, t)), kayit, h, arac, sn, "CARLA %s tohum %d: %s" % (a.asama, t, r["bitis"]))
            if not a.video:
                yeni = not os.path.exists(dosya) or (n == 0 and not devam and not konum)
                with open(dosya, "w" if yeni else "a", newline="", encoding="utf-8") as f:
                    y = csv.DictWriter(f, alan, extrasaction="ignore")
                    if yeni:
                        y.writeheader()
                    y.writerow(r)
            n += 1
            print("%5d %-11s %-14s boşluk %-5s vardı %d  %5.1f sn %6.1f m yakın %-5s taşma %-5s sapma %-5s %5.1f kare/sn | %s %s [%s]" % (t, kas, r["tur"], r["bosluk_m"],
                  r["vardi"], r["sure_sn"], r["yol_m"], r["en_yakin_m"], r["en_cok_tasma_m"], r["sapma_p95_m"], r["kare_sn"], r["bitis"], r["carpanlar"], r["olaylar"]) + (" | yan hata %.2f/%.2f" % (r["yan_hata_ort_m"], r["yan_hata_p95_m"]) if konum else ""), flush=True)
        S.senkron(w, False) if w else None
    except RuntimeError as e:
        print("SUNUCU HATASI:", e, flush=True)
        os._exit(3)                                                       # nobetci sunucuyu yeniden acar; sys.exit CARLA nesnelerini kapatirken yine beklerdi
    print("KOSU BITTI", flush=True)


if __name__ == "__main__":
    main()
