"""Asama 16: insan ve hareketli arac senaryolari (CARLA). Yalniz CARLA'nin yaya modelleri.

  ./py -m sim_carla.insan 0 8                          gelistirme -> logs/insan_carla.csv
  ./py -m sim_carla.insan 27000 20 --sinav 1           -> sonuclar/insan_carla.csv
  ... --video arka,kus
Beyin turu ve yeri bilmez. Hakem: kamyon govdesi ile yaya/arac arasi uzaklik her karede olculur, ayrica CARLA carpma sensoru.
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
from sim_carla.sinav import KASABA

TUR = ("yaya", "kalabalik", "karsidan", "geri_cikan")
ALAN = ["sinav", "tohum", "harita", "tur", "tetik_m", "vardi", "carpti", "durulamaz", "yola_girince_m", "yola_girince_hiz", "yol_disi", "en_yakin_m", "sure_sn", "yol_m", "insan_yuzunden_kapali", "kapali_bildirim", "bekledi", "bitis", "carpanlar", "kare_sn", "olaylar"]
KAMERA = {"arka": ((-13, 0, 6.2), (-13, 0, 0), 90), "kus": ((5, 0, 34), (-90, 0, 0), 78), "surucu": ((3.6, 0, 3.0), (-6, 0, 0), 95)}
ARACLAR = ("vehicle.audi.a2", "vehicle.nissan.patrol", "vehicle.toyota.prius", "vehicle.seat.leon")


class Olay:
    """Bir senaryonun hareketli oyunculari. ilerle(): her karede cagrilir."""

    def __init__(self, w, h, sim, b, yol, tur, rng):
        self.w, self.h, self.sim, self.b, self.tur, self.r, self.A = w, h, sim, b, tur, rng, []
        self.basladi, self.t, self.durulamaz, self.girdi, self.en, self.girdi_m, self.girdi_v = None, 0.0, 0, False, 99.0, 99.0, 0.0
        bl = w.get_blueprint_library()
        # olay yeri: duz, kavsaktan uzak
        for _ in range(500):
            i = int(rng.integers(np.searchsorted(yol.s, 45), max(np.searchsorted(yol.s, 45) + 1, np.searchsorted(yol.s, yol.s[-1] - 25))))
            q = h.bul(*yol.xy[i], yol.aci[i], kavsak=False, yari=2.5)
            if q and abs(yol.kappa[max(0, i - 60):i + 60]).max() < 0.02:
                p = h.parcalar[q[0]]
                if 8 < p.s[q[1]] < p.uz - 8:
                    break
        else:
            raise ValueError("olay yeri yok")
        self.yer, self.aci, self.s0 = yol.xy[i], float(yol.aci[i]), float(yol.s[i])
        self.u, self.n = np.array([math.cos(self.aci), math.sin(self.aci)]), np.array([-math.sin(self.aci), math.cos(self.aci)])
        from araclar.senaryo import yol_araligi
        self.sag, self.sol = yol_araligi(h, *self.yer, self.aci)
        self.z = sim._zemin(*self.yer)
        yaya = [q for q in bl.filter("walker.pedestrian.*")]
        kisi = lambda e, s: self._yaya(yaya[int(rng.integers(len(yaya)))], self.yer + self.u * s + self.n * e, self.aci + (math.pi / 2 if e < 0 else -math.pi / 2))
        if tur in ("yaya", "kalabalik"):
            yan = -1 if rng.random() < 0.6 else 1
            e0 = self.sag - float(rng.uniform(0.6, 1.3)) if yan < 0 else self.sol + float(rng.uniform(0.6, 1.3))
            self.tetik, self.hiz = float(rng.uniform(14, 30) if tur == "yaya" else rng.uniform(18, 32)), float(rng.uniform(1.0, 1.8))
            self.gecen, self.bas, self.son = kisi(e0, 0.0), e0, (self.sol + 1.6 if yan < 0 else self.sag - 1.6)
            if tur == "kalabalik":
                for k in range(int(rng.integers(3, 6))):
                    ya = -1 if rng.random() < 0.5 else 1
                    kisi(self.sag - float(rng.uniform(0.5, 1.4)) if ya < 0 else self.sol + float(rng.uniform(0.5, 1.4)), float(rng.uniform(-9, 9)))
            if self.gecen is None:
                raise ValueError("yaya konamadi")
        else:
            self.arac = w.try_spawn_actor(bl.find(ARACLAR[int(rng.integers(4))]), carla.Transform(carla.Location(self.yer[0], -self.yer[1], self.z + 60)))
            self.arac.set_simulate_physics(False)
            self.A.append(self.arac)
            e = self.arac.bounding_box.extent
            self.boy, self.en_ = 2 * e.x, 2 * e.y
            if tur == "karsidan":
                self.tetik, self.hiz = float(rng.uniform(50, 65)), float(rng.uniform(4, 8))
                k = h.karsi_serit(*self.yer, self.aci)
                self.serit = float((h.parcalar[k[0]].xy[k[1]] - self.yer) @ self.n) if k else 3.35
                self.s, self.dur = 28.0, 0
            else:
                self.tetik, self.hiz = float(rng.uniform(18, 32)), float(rng.uniform(1.2, 2.2))
                self.bas, self.son, self.dur = self.sag - self.boy / 2 - 0.8, min(-0.2, self.sag + self.boy / 2 + 0.6), float(rng.uniform(5, 9))
                self.e = self.bas
            self._koy()

    def _yaya(self, bp, q, aci):
        if bp.has_attribute("is_invincible"):
            bp.set_attribute("is_invincible", "false")
        for dz in (1.0, 1.3, 1.8):
            a = self.w.try_spawn_actor(bp, carla.Transform(carla.Location(float(q[0]), float(-q[1]), self.z + dz), carla.Rotation(yaw=-math.degrees(aci))))
            if a:
                self.A.append(a)
                return a
        return None

    def _koy(self):
        if self.tur == "karsidan":
            q, a = self.yer + self.u * self.s + self.n * self.serit, self.aci + math.pi
        else:
            q, a = self.yer + self.n * self.e, self.aci - math.pi / 2                       # burnu disari bakar, geri geri yola cikar
        self.poz = (q, a)
        self.arac.set_transform(carla.Transform(carla.Location(float(q[0]), float(-q[1]), self.z + 0.02), carla.Rotation(yaw=-math.degrees(a))))

    def poligon(self):
        """Hakem icin hareketlilerin yerleri: [(ad, poligon)]"""
        from shapely.geometry import Point, Polygon
        L = []
        for a in self.A:
            if a.type_id.startswith("walker"):
                l = a.get_location()
                L.append((a.type_id, Point(l.x, -l.y).buffer(0.25)))
        if self.tur in ("karsidan", "geri_cikan") and self.arac:
            q, a = self.poz
            c, s = math.cos(a), math.sin(a)
            L.append((self.arac.type_id, Polygon([(q[0] + x * c - y * s, q[1] + x * s + y * c) for x, y in ((self.boy / 2, self.en_ / 2), (-self.boy / 2, self.en_ / 2), (-self.boy / 2, -self.en_ / 2), (self.boy / 2, -self.en_ / 2))])))
        return L

    def ilerle(self):
        from shapely.geometry import Polygon
        sim, A = self.sim, self.sim.arac
        self.t += S.DT
        on = (self.yer - (sim.x, sim.y)) @ self.u - A.on                                    # kamyonun burnundan olay yerine
        yakin = abs((self.yer - (sim.x, sim.y)) @ self.n) < 8 and abs(math.remainder(sim.aci - self.aci, 2 * math.pi)) < 0.6
        if self.basladi is None and yakin and 0 < on < self.tetik:
            self.basladi = self.t
        if self.basladi is not None:
            if self.tur in ("yaya", "kalabalik"):
                l = self.gecen.get_location()
                e = (np.array([l.x, -l.y]) - self.yer) @ self.n
                d = 1 if self.son > self.bas else -1
                v = self.hiz if (self.son - e) * d > 0 else 0.0
                y = self.n * d
                self.gecen.apply_control(carla.WalkerControl(carla.Vector3D(float(y[0]), float(-y[1]), 0.0), float(v)))
                if not self.girdi and yakin and abs(e - (np.array([sim.x, sim.y]) - self.yer) @ self.n) < A.genislik / 2 + 0.3:
                    self.girdi, self.girdi_m, self.girdi_v = True, on, sim.hiz                                                       # yaya kamyonun yoluna girdi: durulabilir miydi?
                    self.durulamaz = int(on < 0.5 * sim.hiz + sim.hiz ** 2 / 8.0 and sim.hiz > 0.5)
            elif self.tur == "karsidan":
                self.s -= self.hiz * S.DT
                if self.s < -75:
                    self.arac.set_location(carla.Location(0, 0, -50))
                    self.poz = (np.array([9e4, 9e4]), 0.0)
                else:
                    self._koy()
            else:
                if self.dur > 0 and self.e < self.son:
                    self.e += self.hiz * S.DT
                elif self.dur > 0:
                    self.dur -= S.DT
                elif self.e > self.bas - 2:
                    self.e -= self.hiz * S.DT
                self._koy()
        g = Polygon(A.kose(sim.x, sim.y, sim.aci))
        for ad, p in self.poligon():
            u = g.distance(p)
            self.en = min(self.en, u)
            if u <= 0 and not sim.carpti:
                sim.carpti = True
                sim.carpanlar.append((0, ad))

    def bitir(self):
        for a in self.A:
            a.destroy()


def tek(w, h, arac, tohum, kamyon, video="", ayar="TUR3"):
    from araclar.konum_hatasi import yap
    from araclar.kosu import kos
    from araclar.senaryo import yolculuk
    from beyin import ayar as AY
    from beyin.karar import Beyin
    from sim_carla.sinav import Film
    S.temizle(w)
    rng, tur = np.random.default_rng(tohum * 1000 + 16), TUR[tohum % 4]
    for _ in range(30):
        A, B, yol = yolculuk(h, arac, rng, en_az=130, en_cok=420, donus=0)
        b = Beyin(h, arac, B, ayar=getattr(AY, ayar), kayma=S.KAYMA.get(kamyon, (0.0, 0.0)))
        sim, o = S.CarlaSim(w, *A, kamera={k: KAMERA[k] for k in video.split(",")} if video else None, kamyon=kamyon, kaldirim=True), None
        try:
            o = Olay(w, h, sim, b, yol, tur, rng)
            break
        except ValueError:
            sim.kapat()
            S.temizle(w)
    film = Film(sim, os.path.join(KOK, "videolar", "insan_%d_%s" % (tohum, tur))) if video else None
    sim.gozlem()
    asil, bek = sim.uygula, [0]

    def uygula(k):
        o.ilerle()
        asil(k)
        bek[0] += b.bekle is not None
        if film:
            film.topla()
    sim.uygula = uygula
    t, olu = time.time(), False
    try:
        r = kos(sim, b, hata=yap("sabit", 0.6, tohum), sure_sinir=300)
        if film:
            film.yaz()
    except RuntimeError:
        olu = True
        raise
    finally:
        if not olu:
            o.bitir()
            sim.kapat()
    print("   olaylar", [{k: v for k, v in q.items()} for q in b.olay if q["olay"] in ("insan", "arac")], "olay yeri", o.yer.round(1), flush=True)
    kb = [q for q in b.servis.bildirimler if math.hypot(q["x"] - o.yer[0], q["y"] - o.yer[1]) < 20]
    r.update(yola_girince_m=round(o.girdi_m, 1), yola_girince_hiz=round(o.girdi_v, 1), tohum=tohum, harita=h.ad, tur=tur, tetik_m=round(o.tetik, 1), durulamaz=o.durulamaz, en_yakin_m=round(o.en, 2), insan_yuzunden_kapali=len(kb), kapali_bildirim=len(b.servis.bildirimler),
             bekledi=round(bek[0] * S.DT, 1), kare_sn=round(sim.adim_no / (time.time() - t), 1), carpanlar=" ".join(sorted({a for _, a in sim.carpanlar})), olaylar=" ".join("%s@%.0f" % (q["olay"], q["t"]) for q in b.olay)[:400])
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ilk", type=int)
    ap.add_argument("adet", type=int)
    ap.add_argument("--sinav", type=int, default=0)
    ap.add_argument("--port", type=int, default=2000)
    ap.add_argument("--kamyon", default=S.BUYUK)
    ap.add_argument("--ayar", default="TUR3")
    ap.add_argument("--video", default="")
    a = ap.parse_args()
    if (a.ilk >= 1000) != bool(a.sinav):
        sys.exit("Tohum 1000+ yalniz --sinav ile")
    yol = os.path.join(KOK, "sonuclar" if a.sinav else "logs", "insan_carla.csv")
    var = {int(r["tohum"]) for r in csv.DictReader(open(yol, encoding="utf-8"))} if a.sinav and os.path.exists(yol) and not a.video else set()
    try:
        c, w, ad, n = S.baglan(a.port), None, None, 0
        for kas, t in sorted((KASABA[(t // 4) % 2], t) for t in range(a.ilk, a.ilk + a.adet) if t not in var):
            if kas != ad:
                w, h, ad = S.kasaba(c, kas), yukle(kas), kas
                S.senkron(w)
                S.temizle(w)
                p = next(p for p in h.parcalar if not p.kavsak and p.uz > 30)
                s = S.CarlaSim(w, *p.xy[10], p.aci[10], lidar=False, kamyon=a.kamyon)
                arac = s.arac
                s.kapat()
            r = tek(w, h, arac, t, a.kamyon, a.video, a.ayar)
            r["sinav"] = a.sinav or ""
            if not a.video:
                yeni = not os.path.exists(yol) or (n == 0 and not a.sinav)
                with open(yol, "w" if yeni else "a", newline="", encoding="utf-8") as f:
                    q = csv.DictWriter(f, ALAN, extrasaction="ignore")
                    if yeni:
                        q.writeheader()
                    q.writerow(r)
            n += 1
            print({k: r.get(k) for k in ALAN[1:]}, flush=True)
        S.senkron(w, False) if w else None
    except RuntimeError as e:
        print("SUNUCU HATASI:", e, flush=True)
        os._exit(3)
    print("KOSU BITTI", flush=True)


if __name__ == "__main__":
    main()
