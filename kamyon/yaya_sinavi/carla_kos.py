"""Yaya denemesi, CARLA (OLCUT.md): T4, sim_carla baglantisi. Yatan insan (gercek yaya modeli yatirilir) ve kosan insan.

  ./py -m yaya_sinavi.carla_kos yatan 0 9        gelistirme (tohum 0-99); yukseklik 25, 30, 45 cm sirayla
  ./py -m yaya_sinavi.carla_kos kosan 0 6        cocuk, yetiskin sirayla
  ./py -m yaya_sinavi.carla_kos --final          FINAL (70000-70005, ikisi de): BIR kez
Cikti: logs/yaya/carla.csv (git'e girmez).
"""
import argparse
import csv
import json
import math
import os
import sys
import time
import carla
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from beyin import ayar as AY
from beyin.haritalar import KOK, yukle
from beyin.karar import Beyin
from sim_carla import sim as S
from sim_carla.sinav import KASABA

YER = os.path.join(KOK, "logs", "yaya")
FINAL = 70000
ALAN = ["ne", "tohum", "harita", "kisi", "tepe_cm", "olculen_cm", "carpti", "durulamaz", "olay_oldu", "en_yakin_m", "hiz_basta", "carpma_hizi", "ilk_engel_m", "alcak_algi_m", "insan_olayi_m", "bitis", "sure_sn", "kare_sn", "olaylar"]
YETISKIN, COCUK = "walker.pedestrian.0001", "walker.pedestrian.0014"      # ayakta olculen boy: 1,82 m ve 1,24 m
YATIS = {25: ("pitch", 0.10), 30: ("pitch", 0.15), 45: ("roll", 0.15)}      # sirtustu ya da yan yatis + yukseklik (lidarla olculup ayarlandi)


class Bitti(Exception):
    pass


def _boy_olc(w, v, z0):
    """Gecici bir lidarla yatan yayanin yerden yuksekligi (cm). Kosudan once denetim; surucuye verilmez."""
    import queue
    lb = w.get_blueprint_library().find("sensor.lidar.ray_cast")
    for k, d in dict(channels=64, range=12, rotation_frequency=20, points_per_second=64 * 1440 * 20, upper_fov=0, lower_fov=-60, noise_stddev=0.0, dropoff_general_rate=0.0, dropoff_intensity_limit=1.0, dropoff_zero_intensity=0.0).items():
        lb.set_attribute(k, str(d))
    l, q, Z = v.get_location(), queue.Queue(), []
    for dx, dy in ((3, 0), (-3, 0), (0, 3), (0, -3)):
        s = w.spawn_actor(lb, carla.Transform(carla.Location(l.x + dx, l.y + dy, z0 + 2.0)))
        s.listen(q.put)
        for _ in range(3):
            f = w.tick()
        m = None
        while m is None or m.frame < f:
            m = q.get(timeout=5)
        s.stop()
        s.destroy()
        w.tick()
        P, M = np.frombuffer(m.raw_data, dtype=np.float32).reshape(-1, 4)[:, :3].astype(float), np.array(m.transform.get_matrix())
        D = P @ M[:3, :3].T + M[:3, 3] - [l.x, l.y, z0]
        Z += list(D[(np.hypot(D[:, 0], D[:, 1]) < 1.2) & (D[:, 2] < 2.2), 2])
        while not q.empty():
            q.get()
    return round(100 * max(Z, default=0.0))


def tek(w, h, arac, ne, tohum, izle=None):
    from araclar.konum_hatasi import yap
    from araclar.kosu import kos
    from araclar.senaryo import _engel_yeri, yol_araligi, yolculuk
    S.temizle(w)
    for a in w.get_actors().filter("walker.*"):
        a.destroy()
    w.tick()
    rng = np.random.default_rng([72, 0 if ne == "yatan" else 1, tohum])
    for _ in range(50):
        A, B, yol = yolculuk(h, arac, rng, en_az=130, en_cok=420, donus=0)
        yer = _engel_yeri(h, yol, rng, arac, en_dar=6.4)
        if yer:
            break
    x, y, a = yer[:3]
    p, u, n = np.array([x, y]), np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    sag, sol = yol_araligi(h, x, y, a)
    sim = S.CarlaSim(w, *A, kamyon=S.BUYUK, kaldirim=True, zemin_isin=True)
    b = Beyin(h, arac, B, ayar=AY.T4, kayma=S.KAYMA[S.BUYUK])
    bl, tepe, olculen = w.get_blueprint_library(), 0, ""
    g_ = w.ground_projection(carla.Location(float(x), float(-y), 3.0), 10.0)
    z0 = g_.location.z if g_ else sim._zemin(x, y)
    if ne == "yatan":
        tepe, kisi = (25, 30, 45)[tohum % 3], YETISKIN
        p = p + n * float(rng.uniform(-0.3, 0.3))
        f, (nasil, dz) = float(rng.uniform(0, 2 * math.pi)), YATIS[tepe]
        v = w.spawn_actor(bl.find(kisi), carla.Transform(carla.Location(float(p[0]), float(-p[1]), z0 + 2.0)))
        w.tick()                                                                # konan yaya bir kare gecmeden yatirilamiyor (olculdu: ayakta kaliyordu)
        v.set_simulate_physics(False)
        w.tick()
        for _ in range(3):
            v.set_transform(carla.Transform(carla.Location(float(p[0]), float(-p[1]), z0 + dz), carla.Rotation(yaw=-math.degrees(f), **{nasil: 90})))
            w.tick()
        olculen = _boy_olc(w, v, z0)
        if not tepe - 6 <= olculen <= tepe + 6:
            v.destroy()
            sim.kapat()
            raise RuntimeError("yatan insanin boyu yanlis: %s yerine %s cm" % (tepe, olculen))
        e = f if nasil == "pitch" else f + math.pi / 2                         # govdenin uzun ekseni
        i, j = np.array([math.cos(e), math.sin(e)]), np.array([-math.sin(e), math.cos(e)])
        sekil = Polygon([p + i * q * 0.85 + j * r * 0.25 for q, r in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
    else:
        kisi = COCUK if tohum % 2 == 0 else YETISKIN
        yan = -1 if rng.random() < 0.5 else 1
        bas, son = (sag - 1.0, sol + 1.0) if yan < 0 else (sol + 1.0, sag - 1.0)
        q = p + n * bas
        for dz in (1.0, 1.4, 2.0):
            v = w.try_spawn_actor(bl.find(kisi), carla.Transform(carla.Location(float(q[0]), float(-q[1]), z0 + dz), carla.Rotation(yaw=-math.degrees(a - yan * math.pi / 2))))
            if v:
                break
        if v is None:
            sim.kapat()
            raise ValueError("yaya konamadi")
    w.tick()
    o = {"en": 99.0, "en_v": 0.0, "v": 0.0, "basladi": None, "hiz": 0.0, "durulamaz": 0, "girdi": False, "carpti": None, "ilk": "", "son": 99.0, "bitti": False, "ins": ""}
    asil = sim.uygula

    def uygula(k):
        gec = np.array([sim.x, sim.y])
        G = Polygon(arac.kose(sim.x, sim.y, sim.aci))
        on, yanal = (p - gec) @ u - arac.on, abs((p - gec) @ n)
        yonu = abs(math.remainder(sim.aci - a, 2 * math.pi)) < 0.6
        if ne == "kosan":
            l = v.get_location()
            kon = np.array([l.x, -l.y])
            sekil_ = Point(kon).buffer(0.25)
            if o["basladi"] is None and yonu and yanal < 6 and 0 < on <= 14.0 + max(sim.hiz, 0) / 3.0:
                o["basladi"], o["hiz"] = sim.t, sim.hiz
            if o["basladi"] is not None and not o["bitti"]:
                e = (kon - p) @ n
                d = 1 if son > bas else -1
                hz = 3.0 if (son - e) * d > 0 else 0.0
                o["bitti"] = hz == 0.0
                if abs(sim.hiz) < 0.1 and LineString([kon, kon + n * d]).distance(G) < 0.55:      # duran kamyona kosmaz (OLCUT.md)
                    hz = 0.0
                v.apply_control(carla.WalkerControl(carla.Vector3D(float(n[0] * d), float(-n[1] * d), 0.0), hz))
                if not o["girdi"] and abs(e - (gec - p) @ n) < arac.genislik / 2 + 0.3:
                    o["girdi"], o["durulamaz"] = True, int(on < 0.5 * sim.hiz + sim.hiz ** 2 / 8.0 and sim.hiz > 0.5)
        else:
            sekil_ = sekil
            kon = p
        uz = G.distance(sekil_)
        o["son"] = min(o["son"], uz)
        if abs(sim.hiz) > 0.1 and uz < o["en"]:
            o["en"] = uz
        E = b.algi.engel
        if o["ilk"] == "" and ne == "yatan" and len(E) and np.hypot(*(E - p).T).min() < 1.3:
            o["ilk"] = round(uz, 1)
        if o["ins"] == "" and any(q["olay"] in ("insan", "arac") for q in b.olay):
            o["ins"] = round(uz, 1)
        if izle is not None and uz < 25:
            izle.append((round(sim.t, 2), round(uz, 2), round(sim.hiz, 2), b.durum, round(k.fren, 2), b.surucu.v_ek))
        if uz <= 0 and abs(sim.hiz) > 0.05 and o["carpti"] is None:
            o["carpti"] = round(sim.hiz, 1)
            sim.carpti = True
        asil(k)
        if any(q.startswith("walker") for _, q in sim.carpanlar) and o["carpti"] is None and abs(sim.hiz) > 0.05:
            o["carpti"] = round(sim.hiz, 1)
        if yonu and yanal < 8 and on < -(arac.on + arac.arka) - 8:
            raise Bitti
    sim.uygula = uygula
    t = time.time()
    try:
        r = kos(sim, b, hata=yap("sabit", 0.6, tohum), sure_sinir=150)
        bitis = r["bitis"]
    except Bitti:
        bitis = "geçti"
    finally:
        try:
            v.destroy()
            sim.kapat()
        except RuntimeError:
            pass
    al = [q for q in b.olay if q["olay"] == "alcak_engel" and math.dist(q["yer"], p) < 1.8]
    return {"ne": ne, "tohum": tohum, "harita": h.ad, "kisi": kisi[-4:], "tepe_cm": tepe or "", "olculen_cm": olculen, "carpti": int(o["carpti"] is not None), "durulamaz": o["durulamaz"], "olay_oldu": int(o["son"] < 20 if ne == "yatan" else o["basladi"] is not None), "en_yakin_m": round(o["en"], 2),
            "hiz_basta": round(o["hiz"], 1), "carpma_hizi": o["carpti"] if o["carpti"] is not None else "", "ilk_engel_m": o["ilk"], "alcak_algi_m": al[0]["uzaklik"] if al else "", "insan_olayi_m": o["ins"] if ne == "kosan" else "", "bitis": bitis, "sure_sn": round(sim.adim_no * S.DT, 1),
            "kare_sn": round(sim.adim_no / (time.time() - t), 1), "olaylar": " ".join("%s@%.0f" % (q["olay"], q["t"]) for q in b.olay)[-250:]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ne", nargs="?", choices=["yatan", "kosan"])
    ap.add_argument("ilk", nargs="?", type=int, default=0)
    ap.add_argument("adet", nargs="?", type=int, default=6)
    ap.add_argument("--final", action="store_true")
    ap.add_argument("--port", type=int, default=2000)
    ap.add_argument("--cikti", default="carla")
    q = ap.parse_args()
    yol = os.path.join(YER, ("carla_final" if q.final else q.cikti) + ".csv")
    if q.final:
        if os.path.exists(yol):
            sys.exit("Final bir kez koşulur; %s zaten var." % yol)
        L = [(ne, t) for ne in ("yatan", "kosan") for t in range(FINAL, FINAL + 6)]
    elif q.ne is None or not 0 <= q.ilk <= q.ilk + q.adet <= 100:
        sys.exit("Geliştirme: yatan|kosan, tohum 0-99. 70000+ yalnız --final ile.")
    else:
        L = [(q.ne, t) for t in range(q.ilk, q.ilk + q.adet)]
    os.makedirs(YER, exist_ok=True)
    c, w, ad = S.baglan(q.port), None, None
    for kas, ne, t in sorted((KASABA[(t // 3) % 2], ne, t) for ne, t in L):
        if kas != ad:
            w, h, ad = S.kasaba(c, kas), yukle(kas), kas
            S.senkron(w)
            S.temizle(w)
            p = next(p for p in h.parcalar if not p.kavsak and p.uz > 30)
            s = S.CarlaSim(w, *p.xy[10], p.aci[10], lidar=False, kamyon=S.BUYUK)
            arac = s.arac
            s.kapat()
        iz = []
        r = tek(w, h, arac, ne, t, iz)
        yeni = not os.path.exists(yol)
        with open(yol, "a", newline="", encoding="utf-8") as f:
            d = csv.DictWriter(f, ALAN)
            if yeni:
                d.writeheader()
            d.writerow(r)
        json.dump(iz, open(yol[:-4] + "_%s_%d.json" % (ne, t), "w"), default=str)
        print(r, flush=True)
    S.senkron(w, False)
    print("KOSU BITTI", flush=True)


if __name__ == "__main__":
    main()
