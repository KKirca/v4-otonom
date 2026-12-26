"""Kahramanmaras kopyasi CARLA'da: yol yuzeyi OpenDRIVE'dan uretilir, yikik binalar ve enkaz beton bloklardan (kup) kurulur.

  ./py -m sim_carla.maras --kur            sahneyi kurar, hizini ve bellegini olcer
  ./py -m sim_carla.maras                  Asama 7: engelsiz + 5 engel x (acik/kapali) -> sonuclar/zincir_carla.csv (yarim kalirsa surer)
  ./py -m sim_carla.maras --yalniz 2 --video
"""
import argparse
import csv
import math
import os
import time
import carla
import numpy as np
from araclar import maras as M, zincir as Z
from beyin.haritalar import KOK, yukle
from sim_carla import enkaz, sim as S

KUP = "/Engine/BasicShapes/Cube.Cube"


def dunya(c, ek_genislik=0.6):
    """ek_genislik: ilk turda 0,6 m idi; gercekci sahnede 0 (yoksa kaldirimsiz yolda asfalt haritadan 0,6 m genis olur)."""
    h = yukle("maras")
    c.set_timeout(300)
    w = c.generate_opendrive_world(h.xodr, carla.OpendriveGenerationParameters(vertex_distance=2.0, max_road_length=500.0, wall_height=0.0,
                                   additional_width=ek_genislik, smooth_junctions=True, enable_mesh_visibility=True))
    c.set_timeout(60)
    w.set_weather(carla.WeatherParameters(sun_altitude_angle=55, sun_azimuth_angle=140, cloudiness=30))
    return w


def _kup(w, x, y, z, boy, aci=0.0, yat=0.0):
    b = w.get_blueprint_library().find("static.prop.mesh")
    b.set_attribute("mesh_path", KUP)
    b.set_attribute("scale", "%.3f" % boy)
    return carla.command.SpawnActor(b, carla.Transform(carla.Location(float(x), float(-y), float(z)), carla.Rotation(yaw=-math.degrees(aci), pitch=yat)))


def kur(c, w):
    """Enkaz yiginlarini kurar. Bloklar yigin poligonunun ICINDE kalir. Yola yakin serit sik, bina govdesi buyuk bloklarla."""
    from shapely import contains_xy
    from shapely.geometry import Polygon
    h, rng, K = yukle("maras"), np.random.default_rng(5), []
    for e in M.enkaz():
        p = Polygon(e)
        x0, y0, x1, y1 = p.bounds
        X, Y = np.meshgrid(np.arange(x0, x1, 1.0), np.arange(y0, y1, 1.0))
        q = np.c_[X.ravel(), Y.ravel()] + rng.uniform(-0.15, 0.15, (X.size, 2))
        ic = p.buffer(-0.72)
        q = q[contains_xy(ic, q[:, 0], q[:, 1])]
        kenar = np.array([ic.exterior.distance(__import__("shapely").Point(z)) for z in q]) if len(q) else np.zeros(0)
        yakin = (h.disari(q) < 1.5) & (kenar < 1.6) if len(q) else np.zeros(0, bool)
        for z in q[yakin]:                                        # yoldaki yigin kenari: ~1 m'lik bloklar
            K.append(_kup(w, *z, 0.42, float(rng.uniform(0.8, 1.0)), float(rng.uniform(0, 1.5))))
    for p, sev, _ in M.binalar():                                 # yikik bina: egri buyuk bloklar
        if sev != "kapat":
            continue
        ic, (x0, y0, x1, y1) = p.buffer(-1.5), p.bounds
        for x in np.arange(x0, x1, 4.0):
            for y in np.arange(y0, y1, 4.0):
                if contains_xy(ic, x, y):
                    K.append(_kup(w, x, y, float(rng.uniform(0.3, 1.6)), float(rng.uniform(2.5, 4.0)), float(rng.uniform(0, 1.5)), float(rng.uniform(-18, 18))))
    b = w.get_blueprint_library().find("static.prop.mesh")        # zemin: yol yuzeyinin 12 cm altinda duz levha
    b.set_attribute("mesh_path", "/Engine/BasicShapes/Plane.Plane")
    b.set_attribute("scale", "1400")
    K.append(carla.command.SpawnActor(b, carla.Transform(carla.Location(0, 0, -0.12))))
    ids = [r.actor_id for r in c.apply_batch_sync(K, True) if not r.error]
    return ids, len(K)


def bellek():
    import subprocess
    pid = open(os.path.join(KOK, "logs", "carla.pid")).read().strip()
    r = subprocess.run(["ps", "-o", "rss=", "-p", pid], capture_output=True, text=True).stdout.strip()
    g = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.strip()
    return round(int(r or 0) / 1e6, 2), int(g or 0)


def tek(c, w, no, acik, video=False, uydu=1):
    from araclar.kosu import kos
    from beyin.karar import Beyin
    from sim_carla.sinav import KAMERA, Film
    h, arac = yukle("maras"), Z.CARLA_ARAC
    A, B, yol, _, Y, _ = Z.ab(arac)
    E, tur, ak, K = list(M.enkaz()), "yok", [], []
    if no >= 0:
        x, y, a, (r, l), _ = Y[no]
        ak, K, tur, _ = enkaz.koy(w, np.random.default_rng(300 + no), (x, y, a), r + 0.02, l - 0.02, tur=enkaz.TURLER[no % 5])
    bd = os.path.join(KOK, "logs", "bildirim_maras_carla_%d_%d.jsonl" % (no + 1, acik))
    if os.path.exists(bd):
        os.remove(bd)
    sim, olu = None, False
    try:
        sim = S.CarlaSim(w, *A, poligonlar=E + K, kamera=KAMERA if video else None)
        sv = M.servis(bd, arac)
        if not uydu:
            sv.kapali, sv.ceza = {}, {}
        b = Beyin(h, arac, B, servis=sv, bildirim=bool(acik))
        film = Film(sim, os.path.join(KOK, "videolar", "maras_carla_engel%d_%s" % (no + 1, "uydusuz" if not uydu else "acik" if acik else "kapali"))) if video else None
        if film:
            asil = sim.uygula

            def uygula(k):
                asil(k)
                film.topla()
            sim.uygula = uygula
        kayit, t = [], time.time()
        r = kos(sim, b, kayit=kayit, sure_sinir=900)
        r["kare_sn"] = round(sim.adim_no / (time.time() - t), 1)
        r["carpanlar"] = " ".join(sorted({q for _, q in sim.carpanlar}))
        if film:
            film.yaz()
    except RuntimeError:                                                  # sunucu cevap vermiyor: temizlige girme (her silme 60 sn bekler)
        olu = True
        raise
    finally:
        if not olu:
            if sim:
                sim.kapat()
            for q in ak:
                q.destroy()
            w.tick()
    bel, kap = Z.yol_sinifi_m([(k["x"], k["y"]) for k in kayit])
    r.update(engel_no=no + 1 if no >= 0 else "-", engel_turu=tur, uydu_bilgisi="var" if uydu else "yok", bildirim_ve_yeni_rota="açık" if acik else "kapalı", belirsiz_yol_m=bel,
             kapali_yol_m=kap, olaylar=" ".join("%s@%.0f" % (o["olay"], o["t"]) for o in b.olay))
    from araclar.ciz import ozet
    ozet(os.path.join(KOK, "logs", "zincir_carla_%d_%d%d.png" % (no + 1, acik, uydu)), kayit, h, arac, {"A": A, "B": B, "engeller": E + K},
         "CARLA Maraş engel %s, bildirim %s: %s" % (r["engel_no"], r["bildirim_ve_yeni_rota"], r["bitis"]))
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kur", action="store_true")
    ap.add_argument("--yalniz", type=int, default=None, help="engel no (0: engelsiz)")
    ap.add_argument("--kapali", action="store_true")
    ap.add_argument("--uydusuz", action="store_true")
    ap.add_argument("--video", action="store_true")
    ap.add_argument("--port", type=int, default=2000)
    a = ap.parse_args()
    dosya = os.path.join(KOK, "sonuclar", "zincir_carla.csv")
    alan = Z.ALAN + ["carpanlar", "kare_sn"]
    try:
        c = S.baglan(a.port)
        t = time.time()
        w = dunya(c)
        S.senkron(w)
        w.tick()
        ids, n = kur(c, w)
        w.tick()
        print("dunya %.0f sn, enkaz blogu %d / %d kondu, sunucu bellegi %s GB, ekran karti %d MB" % (time.time() - t, len(ids), n, *bellek()), flush=True)
        if a.kur:
            t = time.time()
            for _ in range(200):
                w.tick()
            print("bos dunyada %.0f kare/sn" % (200 / (time.time() - t)))
            S.senkron(w, False)
            return
        var = set()
        if os.path.exists(dosya):
            var = {(r["engel_no"], r["uydu_bilgisi"], r["bildirim_ve_yeni_rota"]) for r in csv.DictReader(open(dosya, encoding="utf-8"))}
        is_ = [(-1, 1, 1), (-1, 1, 0)] + [(i, k, 1) for i in range(5) for k in (1, 0)] if a.yalniz is None else [(a.yalniz - 1, 0 if a.kapali else 1, 0 if a.uydusuz else 1)]
        for no, acik, uydu in is_:
            if a.yalniz is None and (str(no + 1) if no >= 0 else "-", "var" if uydu else "yok", "açık" if acik else "kapalı") in var:
                continue
            r = tek(c, w, no, acik, a.video, uydu)
            if a.yalniz is None:
                yeni = not os.path.exists(dosya)
                with open(dosya, "a", newline="", encoding="utf-8") as f:
                    y = csv.DictWriter(f, alan, extrasaction="ignore")
                    if yeni:
                        y.writeheader()
                    y.writerow(r)
            print({k: r.get(k) for k in alan}, flush=True)
        S.senkron(w, False)
    except RuntimeError as e:
        print("SUNUCU HATASI:", e, flush=True)
        os._exit(3)
    print("KOSU BITTI", flush=True)


if __name__ == "__main__":
    main()
