"""Yaya sinavi, CARLA (OLCUT.md): sim_carla baglantisi. Yatan insan (gercek yaya modeli yatirilir) ve kosan insan.

  ./py -m yaya_sinavi.carla_kos yatan 0 9 --cikti ad       gelistirme (tohum 0-99); yukseklik 25, 30, 45 cm sirayla
  ./py -m yaya_sinavi.carla_kos kosan 0 8 --cikti ad       cocuk, yetiskin sirayla; 14, 12, 11, 10 m kala
  ... --ayar T4                                            baska surucu ayari (varsayilan T5); --surdur: yazilmis satirlar atlanir
  bash yaya_sinavi/final.sh carla                          FINAL (70000-70011, ikisi de): BIR kez
Cikti: logs/yaya/<ad>.csv (git'e girmez), her kosu biter bitmez bir satir. Sunucu hatasinda satir yazilmaz, kod 3 ile cikilir.
"""
import argparse
import json
import math
import os
import queue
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
from yaya_sinavi import kayit

YER = os.path.join(KOK, "logs", "yaya")
FINAL, FINAL_ADET, FINAL_AYAR = kayit.FINAL, 12, "T5"
UZAKLIK = (14.0, 12.0, 11.0, 10.0)                                         # kosan insan: kamyonun onu kac metre kala yola girer
ALAN = ["ayar", "ne", "tohum", "gecersiz", "harita", "kisi", "tepe_cm", "olculen_cm", "uzaklik_m", "carpti", "cisme_carpti", "yol_disi", "durulamaz", "olay_oldu", "basta_m", "en_yakin_m", "hiz_basta", "carpma_hizi", "ilk_engel_m", "alcak_algi_m", "insan_olayi_m", "bitis", "sure_sn", "kare_sn", "olaylar"]
YETISKIN, COCUK = "walker.pedestrian.0001", "walker.pedestrian.0014"      # ayakta olculen boy: 1,82 m ve 1,24 m
YATIS = {25: ("pitch", 0.10), 30: ("pitch", 0.15), 45: ("roll", 0.15)}      # sirtustu ya da yan yatis + yukseklik (lidarla olculup ayarlandi)


class Bitti(Exception):
    pass


class SurucuHatasi(Exception):
    """Beynin icinde cikan kod hatasi (sunucu hatasindan ayri): satira HATA yazilir, kayiptir."""


class Gecersiz(Exception):
    """Yaya (ya da kamyon) konamadi, boyu yanlis: surucuyle ilgisi yok, yerine siradaki tohum kosulur."""


def uzaklik(tohum):
    return UZAKLIK[(tohum // 2) % 4]


class Kosan:
    """Kosan insanin baslama ani. Durulamaz hesabi O ANDA yapilir (sonra yapilirsa hic fren yapmayan surucu mazur gorunur):
    0,5 sn tepki + v^2/8 (4 m/sn^2). on: kamyonun onunden insanin gectigi cizgiye (m)."""

    def __init__(self, uzak):
        self.uzak, self.basladi, self.hiz, self.on, self.durulamaz = uzak, None, 0.0, 0.0, 0

    def adim(self, t, on, yanal, yonu, hiz):
        if self.basladi is None and yonu and yanal < 6 and 0 < on <= self.uzak + max(hiz, 0) / 3.0:
            self.basladi, self.hiz, self.on = t, hiz, on
            self.durulamaz = int(on < 0.5 * hiz + hiz ** 2 / 8.0 and hiz > 0.5)
        return self.basladi is not None


def cisme_carpti(carpanlar):
    """Insan ve zemin disinda bir seye carpma (CARLA carpma sensoru)."""
    return int(any(not a.startswith("walker") and a not in S.YER_SAYILMAZ for _, a in carpanlar))


def _boy_olc(w, v, z0):
    """Gecici bir lidarla yatan yayanin yerden yuksekligi (cm). Kosudan once denetim; surucuye verilmez."""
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


def tek(w, h, arac, ne, tohum, izle=None, ayar=FINAL_AYAR):
    kayit.tohum_denetle(tohum)
    try:
        return _tek(w, h, arac, ne, tohum, izle, ayar)
    except Gecersiz as e:
        S.temizle(w)
        for a in w.get_actors().filter("walker.*"):
            a.destroy()
        w.tick()
        return {**dict.fromkeys(ALAN, ""), "ayar": ayar, "ne": ne, "tohum": tohum, "gecersiz": str(e), "harita": h.ad}


def _tek(w, h, arac, ne, tohum, izle, ayar):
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
    if not yer:
        raise Gecersiz("olay yeri bulunamadi")
    x, y, a = yer[:3]
    p, u, n = np.array([x, y]), np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    sag, sol = yol_araligi(h, x, y, a)
    try:
        sim = S.CarlaSim(w, *A, kamyon=S.BUYUK, kaldirim=True, zemin_isin=True)
    except RuntimeError as e:
        if "kamyon konamadi" in str(e):
            raise Gecersiz(str(e))
        raise
    b = Beyin(h, arac, B, ayar=getattr(AY, ayar), kayma=S.KAYMA[S.BUYUK])
    bl, tepe, olculen = w.get_blueprint_library(), 0, ""
    g_ = w.ground_projection(carla.Location(float(x), float(-y), 3.0), 10.0)
    z0 = g_.location.z if g_ else sim._zemin(x, y)
    if ne == "yatan":
        tepe, kisi = (25, 30, 45)[tohum % 3], YETISKIN
        p = p + n * float(rng.uniform(-0.3, 0.3))
        f, (nasil, dz) = float(rng.uniform(0, 2 * math.pi)), YATIS[tepe]
        v = w.try_spawn_actor(bl.find(kisi), carla.Transform(carla.Location(float(p[0]), float(-p[1]), z0 + 2.0)))
        if v is None:
            sim.kapat()
            raise Gecersiz("yaya konamadi")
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
            raise Gecersiz("yatan insanin boyu yanlis: %s yerine %s cm" % (tepe, olculen))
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
            raise Gecersiz("yaya konamadi")
    w.tick()
    o = {"en": 99.0, "en_v": 0.0, "v": 0.0, "carpti": None, "ilk": "", "son": 99.0, "bitti": False, "ins": ""}
    K = Kosan(uzaklik(tohum))
    asil, beyin_adim = sim.uygula, b.adim

    def adim(g):
        try:
            return beyin_adim(g)
        except Exception as e:
            import traceback
            raise SurucuHatasi("%s: %s | %s" % (type(e).__name__, e, traceback.format_exc()[-300:]))
    b.adim = adim

    def uygula(k):
        gec = np.array([sim.x, sim.y])
        G = Polygon(arac.kose(sim.x, sim.y, sim.aci))
        on, yanal = (p - gec) @ u - arac.on, abs((p - gec) @ n)
        yonu = abs(math.remainder(sim.aci - a, 2 * math.pi)) < 0.6
        if ne == "kosan":
            l = v.get_location()
            kon = np.array([l.x, -l.y])
            sekil_ = Point(kon).buffer(0.25)
            if K.adim(sim.t, on, yanal, yonu, sim.hiz) and not o["bitti"]:
                e = (kon - p) @ n
                d = 1 if son > bas else -1
                hz = 3.0 if (son - e) * d > 0 else 0.0
                o["bitti"] = hz == 0.0
                if abs(sim.hiz) < 0.1 and LineString([kon, kon + n * d]).distance(G) < 0.55:      # duran kamyona kosmaz (OLCUT.md)
                    hz = 0.0
                v.apply_control(carla.WalkerControl(carla.Vector3D(float(n[0] * d), float(-n[1] * d), 0.0), hz))
        else:
            sekil_ = sekil
            kon = p
        uz = G.distance(sekil_)
        o["son"] = min(o["son"], uz)
        if abs(sim.hiz) > 0.1 and uz < o["en"]:
            o["en"] = uz
        E = b.algi.engel_ham                                                    # algi.engel'de T5'in 0,8 m'lik hayali halkasi da var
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
    t, disi = time.time(), 0
    try:
        r = kos(sim, b, hata=yap("sabit", 0.6, tohum), sure_sinir=150)
        bitis, disi = r["bitis"], r["yol_disi"]
        if bitis == "carpma" and o["carpti"] is None and not cisme_carpti(sim.carpanlar):
            bitis = "yaya duran kamyona değdi"
    except Bitti:
        bitis = "geçti"
    except SurucuHatasi as e:
        bitis = "HATA %s" % e
    finally:
        try:
            v.destroy()
            sim.kapat()
        except RuntimeError:
            pass
    al = [q for q in b.olay if q["olay"] == "alcak_engel" and math.dist(q["yer"], p) < 1.8]
    return {"ayar": ayar, "ne": ne, "tohum": tohum, "gecersiz": "", "uzaklik_m": int(K.uzak) if ne == "kosan" else "", "cisme_carpti": cisme_carpti(sim.carpanlar), "yol_disi": disi, "basta_m": round(K.on, 1) if ne == "kosan" else "", "harita": h.ad, "kisi": kisi[-4:], "tepe_cm": tepe or "", "olculen_cm": olculen, "carpti": int(o["carpti"] is not None), "durulamaz": K.durulamaz, "olay_oldu": int(o["son"] < 20 if ne == "yatan" else K.basladi is not None), "en_yakin_m": round(o["en"], 2),
            "hiz_basta": round(K.hiz, 1), "carpma_hizi": o["carpti"] if o["carpti"] is not None else "", "ilk_engel_m": o["ilk"], "alcak_algi_m": al[0]["uzaklik"] if al else "", "insan_olayi_m": o["ins"] if ne == "kosan" else "", "bitis": bitis, "sure_sn": round(sim.adim_no * S.DT, 1),
            "kare_sn": round(sim.adim_no / (time.time() - t), 1), "olaylar": " ".join("%s@%.0f" % (q["olay"], q["t"]) for q in b.olay)[-250:]}


def eksik(L, R, ayar, final=False):
    """Yazilmis satir asla yeniden kosulmaz. Finalde her gecersiz satirin yerine siradaki tohum (70012+) eklenir."""
    if final:
        L = [(ne, FINAL + i) for ne in ("yatan", "kosan") for i in range(FINAL_ADET + sum(1 for r in R if r["ne"] == ne and r["gecersiz"]))]
    var = {(r["ne"], int(r["tohum"])) for r in R if r["ayar"] == ayar}
    return [q for q in L if q not in var]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ne", nargs="?", choices=["yatan", "kosan"])
    ap.add_argument("ilk", nargs="?", type=int, default=0)
    ap.add_argument("adet", nargs="?", type=int, default=6)
    ap.add_argument("--final", action="store_true")
    ap.add_argument("--surdur", action="store_true")
    ap.add_argument("--ayar", default=FINAL_AYAR)
    ap.add_argument("--port", type=int, default=2000)
    ap.add_argument("--cikti", default="carla")
    q = ap.parse_args()
    if q.final:
        kayit.final_ac()
        q.cikti, q.ayar, q.surdur, L = "carla_final", FINAL_AYAR, True, None
    elif q.ne is None or not 0 <= q.ilk <= q.ilk + q.adet <= 100:
        sys.exit("Geliştirme: yatan|kosan, tohum 0-99. 70000+ yalnız final.sh ile.")
    elif q.cikti.startswith(("final", "carla_final")):
        sys.exit("'final' adı yalnız final içindir.")
    else:
        L = [(q.ne, t) for t in range(q.ilk, q.ilk + q.adet)]
    yol = os.path.join(YER, q.cikti + ".csv")
    if os.path.exists(yol) and not q.surdur:
        sys.exit("%s var: --surdur ile sürdür ya da başka --cikti ver." % yol)
    os.makedirs(YER, exist_ok=True)
    try:
        _kosular(q, L, yol)
    except (RuntimeError, queue.Empty) as e:                                   # sunucu gitti ya da cevap vermiyor
        print("KESINTI, sunucu hatasi (%s: %s); satir yazilmadi, ayni komut surdurur." % (type(e).__name__, e), flush=True)
        os._exit(3)
    print("KOSU BITTI", flush=True)


def _kosular(q, L, yol):
    c, w, ad = S.baglan(q.port), None, None
    while kalan := eksik(L, kayit.oku(yol, ALAN), q.ayar, q.final):
        for kas, ne, t in sorted((KASABA[(t // 3) % 2], ne, t) for ne, t in kalan):
            if kas != ad:
                w, h, ad = S.kasaba(c, kas), yukle(kas), kas
                S.senkron(w)
                S.temizle(w)
                p = next(p for p in h.parcalar if not p.kavsak and p.uz > 30)
                s = S.CarlaSim(w, *p.xy[10], p.aci[10], lidar=False, kamyon=S.BUYUK)
                arac = s.arac
                s.kapat()
            iz = []
            r = tek(w, h, arac, ne, t, iz, q.ayar)
            json.dump(iz, open(yol[:-4] + "_%s_%d.json" % (ne, t), "w"), default=str)
            kayit.ekle(yol, ALAN, r)
            print(r, flush=True)
    if w is not None:
        S.senkron(w, False)


if __name__ == "__main__":
    main()
