"""Tur 5, b: CARLA'da yanlış alarm. Engelsiz, insansız yolculuklar (S1); gereksiz durma ve "insan olabilir" sayısı.

  ./py -m sim_carla.yanlis_alarm T5 0 20 --km 5 --cikti yanlis_carla      (geliştirme tohumları, 0-99; km dolunca durur)
"""
import argparse
import csv
import math
import os
import time
import numpy as np
from beyin import ayar as AY
from beyin.haritalar import KOK, yukle
from beyin.karar import Beyin
from sim_carla import sim as S
from sim_carla.sinav import KASABA

ALAN = ["ayar", "tohum", "harita", "vardi", "yol_m", "sure_sn", "durma", "bekleme_sn", "insan_olabilir", "alcak_engel", "son_an_freni", "insan", "bitis", "yerler", "olaylar"]


def tek(w, h, arac, ad, tohum):
    from araclar.konum_hatasi import yap
    from araclar.kosu import kos
    from araclar.senaryo import senaryo
    sn = senaryo("S1", tohum, haritalar=(h.ad,), arac=arac)
    S.temizle(w)
    for a in w.get_actors().filter("walker.*"):
        a.destroy()
    sim = S.CarlaSim(w, *sn["A"], kamyon=S.BUYUK, kaldirim=True, zemin_isin=True)
    b = Beyin(h, arac, sn["B"], ayar=getattr(AY, ad), kayma=S.KAYMA[S.BUYUK])
    D, N, d, asil = [], [], {"gitti": False, "basladi": False, "dur_t": 0.0, "yazildi": False, "bekleme": 0.0}, sim.uygula

    def uygula(k):
        if abs(sim.hiz) > 1.0:
            d["gitti"] = True
        elif d["gitti"] and abs(sim.hiz) < 0.1:
            d["gitti"] = False
            if math.dist((sim.x, sim.y), sn["B"][:2]) > 12:
                D.append((round(sim.t), round(sim.x), round(sim.y)))
        if abs(sim.hiz) > 0.3 or not d["basladi"]:
            d["dur_t"], d["yazildi"] = sim.t, False
            d["basladi"] = d["basladi"] or abs(sim.hiz) > 1.0
        elif not b.bitti:
            d["bekleme"] += S.DT
            if sim.t - d["dur_t"] > 0.4 and not d["yazildi"]:             # neden duruyor? (yalniz okur)
                d["yazildi"] = True
                s, E = b.surucu, b.algi.engel
                iz = [(z.tur, [round(float(q), 1) for q in (*z.xy, *z.v)], round(z.boy, 1), round(z.tepe, 1)) for z in b.takip.izler if z.tur and math.dist(z.xy, (sim.x, sim.y)) < 16]
                N.append("t%.0f %s v_ek %s v_ust %s hiz %.1f fren_t %s suphe %d bekle %s catisma %s gaz %.2f fren %.2f engel %.1f iz %s" % (sim.t, b.durum, s.v_ek, s.v_ust, s.hiz[min(s.i, len(s.hiz) - 1)], b.fren_t, len(b.algi.suphe), b.bekle, b.catisma, k.gaz, k.fren, np.hypot(*(E - (sim.x, sim.y)).T).min() if len(E) else 99, iz))
        asil(k)
    sim.uygula = uygula
    try:
        r = kos(sim, b, hata=yap("sabit", 0.6, tohum), sure_sinir=400)
    finally:
        sim.kapat()
    say = lambda o: sum(q["olay"] == o for q in b.olay)
    Y = ["%s %.0f,%.0f kenara %.2f %s" % (q["olay"][:6], *q["yer"], -float(h.disari(np.array([q["yer"]]))[0]), {k: q[k] for k in ("boy", "yukseklik", "uzaklik") if k in q}) for q in b.olay if q["olay"] in ("insan_olabilir", "alcak_engel")]
    return {"ayar": ad, "tohum": tohum, "harita": h.ad, "vardi": int(r["vardi"]), "yol_m": round(r["yol_m"], 1), "sure_sn": r["sure_sn"], "durma": len(D), "bekleme_sn": round(d["bekleme"], 1), **{o: say(o) for o in ("insan_olabilir", "alcak_engel", "son_an_freni", "insan")}, "bitis": r["bitis"],
            "yerler": " | ".join(map(str, D + Y + N))[:2500], "olaylar": " ".join("%s@%.0f" % (q["olay"], q["t"]) for q in b.olay)[-300:]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ayar")
    ap.add_argument("ilk", type=int)
    ap.add_argument("adet", type=int)
    ap.add_argument("--km", type=float, default=99.0)
    ap.add_argument("--port", type=int, default=2000)
    ap.add_argument("--cikti", default="yanlis_carla")
    q = ap.parse_args()
    assert 0 <= q.ilk <= q.ilk + q.adet <= 100
    yol = os.path.join(KOK, "logs", q.cikti + ".csv")
    R = list(csv.DictReader(open(yol, encoding="utf-8"))) if os.path.exists(yol) else []
    var, km = {int(r["tohum"]) for r in R}, sum(float(r["yol_m"]) for r in R) / 1000
    c, w, ad = S.baglan(q.port), None, None
    for kas, t in sorted((KASABA[(t // 5) % 2], t) for t in range(q.ilk, q.ilk + q.adet)):
        if t in var or km >= q.km:
            continue
        if kas != ad:
            w, h, ad = S.kasaba(c, kas), yukle(kas), kas
            S.senkron(w)
            S.temizle(w)
            p = next(p for p in h.parcalar if not p.kavsak and p.uz > 30)
            s = S.CarlaSim(w, *p.xy[10], p.aci[10], lidar=False, kamyon=S.BUYUK)
            arac = s.arac
            s.kapat()
        t0 = time.time()
        r = tek(w, h, arac, q.ayar, t)
        km += r["yol_m"] / 1000
        yeni = not os.path.exists(yol)
        with open(yol, "a", newline="", encoding="utf-8") as f:
            d = csv.DictWriter(f, ALAN)
            if yeni:
                d.writeheader()
            d.writerow(r)
        print({k: r[k] for k in ALAN if k != "olaylar"}, "%.0f sn, toplam %.2f km" % (time.time() - t0, km), flush=True)
    S.senkron(w, False) if w else None
    print("KOSU BITTI", flush=True)


if __name__ == "__main__":
    main()
