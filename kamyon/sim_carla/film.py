"""Tanitim videosunun ham cekimi: buyuk kamyon, gercekci Kahramanmaras sahnesi, logs/tanitim_yolu.json'daki yolculuk.

  KALITE=Epic bash sim_carla/baslat.sh ; ./py -m sim_carla.film          -> logs/film/<kamera>.mp4 (20 kare/sn), logs/film/kayit.json, panel/kayitlar/carla_tanitim.json
  ./py -m sim_carla.film insan 27017                                     -> insan senaryosundan kisa cekim (Town02)
"""
import json
import math
import os
import queue
import sys
import time
import carla
import numpy as np
from araclar import maras as M
from beyin.haritalar import KOK, yukle
from sim_carla import sahne as SH, sim as S

CIKTI = os.path.join(KOK, "logs", "film")
KAM = {"arka": ((-14.0, 0, 7.0), (-13, 0, 0), 80), "kus": ((6, 0, 46), (-90, 0, 0), 75), "surucu": ((3.7, 0, 2.9), (-5, 0, 0), 92)}


class Cekim:
    """Kameralari sensor kuyrugundan okuyup dogrudan mp4'e yazar (bellekte tutmaz)."""

    def __init__(self, sim, kam, sabit=(), boy=(1280, 720), ad=""):
        import imageio.v2 as imageio
        self.sim, self.Q, self.W, self.A = sim, {}, {}, []
        bl = sim.w.get_blueprint_library()
        os.makedirs(CIKTI, exist_ok=True)

        def ekle(k, t, fov, bagli):
            b = bl.find("sensor.camera.rgb")
            for x, y in dict(image_size_x=boy[0], image_size_y=boy[1], fov=fov, motion_blur_intensity=0.15).items():
                b.set_attribute(x, str(y))
            s = sim.w.spawn_actor(b, t, attach_to=sim.v) if bagli else sim.w.spawn_actor(b, t)
            q = queue.Queue()
            s.listen(q.put)
            self.Q[k], self.W[k] = q, imageio.get_writer(os.path.join(CIKTI, ad + k + ".mp4"), fps=20, codec="libx264", quality=8, macro_block_size=16)
            self.A.append(s)
        for k, (yer, bak, fov) in kam.items():
            ekle(k, carla.Transform(carla.Location(*yer), carla.Rotation(*bak)), fov, True)
        for k, (x, y, z, aci, pitch, fov) in dict(sabit).items():
            ekle(k, carla.Transform(carla.Location(x, -y, z), carla.Rotation(yaw=-math.degrees(aci), pitch=pitch)), fov, False)

    def topla(self):
        for k, q in self.Q.items():
            try:
                m = q.get(timeout=20)
            except queue.Empty:
                continue
            self.W[k].append_data(np.frombuffer(m.raw_data, np.uint8).reshape(m.height, m.width, 4)[:, :, 2::-1])

    def bitir(self):
        for s in self.A:
            s.stop()
            s.destroy()
        for w in self.W.values():
            w.close()


def sokak_kamerasi(h, x, y, aci, uzak=17.0, yan=5.5, z=3.4):
    """Yolun kenarindan, gelen kamyona bakan sabit kamera; binaya girmeyen yani secer."""
    from araclar.dunya import binalar
    from shapely.geometry import Point
    B = binalar()
    for s in (1, -1):
        for d in (uzak, uzak - 5):
            p = np.array([x, y]) + d * np.array([math.cos(aci), math.sin(aci)]) + s * yan * np.array([-math.sin(aci), math.cos(aci)])
            if not any(b.distance(Point(p)) < 1.5 for b in B):
                v = np.array([x, y]) - 6 * np.array([math.cos(aci), math.sin(aci)]) - p
                return float(p[0]), float(p[1]), z, math.atan2(v[1], v[0]), -7.0, 82
    return float(x + uzak * math.cos(aci)), float(y + uzak * math.sin(aci)), 6.0, aci + math.pi, -14.0, 82


def maras(port):
    from araclar.kayit import yaz
    from araclar.konum_hatasi import yap
    from araclar.kosu import kos
    from beyin.ayar import TUR3
    from beyin.karar import Beyin
    from sim_carla.maras import dunya
    d = json.load(open(os.path.join(KOK, "logs", "tanitim_yolu.json")))
    h, c = yukle("maras"), S.baglan(port)
    c.set_timeout(300)
    w = dunya(c, 0.0)
    S.senkron(w)
    w.tick()
    E = [np.array(e) for e in d["engel"]]
    yikik, enk = SH.varsayilan_yikik()
    print("sahne", *SH.kur(c, w, yikik=yikik, enk=enk), "yigin", len(SH.yigin(c, w, E)), flush=True)
    sim = S.CarlaSim(w, *d["A"], poligonlar=list(enk) + E, kamyon=S.BUYUK, kaldirim=True)
    b = Beyin(h, sim.arac, d["B"], servis=M.servis(None, sim.arac), ayar=TUR3, kayma=S.KAYMA[S.BUYUK])
    sab = {}
    if d["gecilebilen"]:
        sab["sokak1"] = sokak_kamerasi(h, *d["gecilebilen"][:3])
    sab["sokak2"] = sokak_kamerasi(h, *d["kapali"][:3], uzak=-26.0, yan=5.0)
    ck = Cekim(sim, KAM, sab)
    asil, kayit, t0 = sim.uygula, [], time.time()

    def uygula(k):
        asil(k)
        ck.topla()
    sim.uygula = uygula
    r = kos(sim, b, hata=yap("sabit", 0.6, 1), sure_sinir=500, kayit=kayit)
    ck.bitir()
    print({k: r[k] for k in ("vardi", "carpti", "yol_disi", "sure_sn", "yol_m", "en_yakin_m", "bitis")}, [(o["olay"], round(o["t"])) for o in b.olay], "%.1f kare/sn" % (sim.adim_no / (time.time() - t0)), flush=True)
    sim.kapat()
    K = [[q["t"], q["x"], q["y"], q["aci"], q["hiz"], *q["cumle"], q["kalan"]] for q in kayit]
    rot, son, no = [], None, []
    for q in kayit:
        if q["yol"] is not son:
            son = q["yol"]
            rot.append(son.xy[::4].tolist() if son is not None else [])
        no.append(len(rot) - 1)
    json.dump({"sonuc": {k: r[k] for k in ("vardi", "carpti", "sure_sn", "yol_m")}, "kare": K, "rota": rot, "rota_no": no, "olay": [[o["t"], o["olay"], o.get("bosluk")] for o in b.olay], "bildirim": [[q["zaman_sn"], q["x"], q["y"]] for q in b.servis.bildirimler],
               "A": d["A"], "B": d["B"], "engel": d["engel"], "arac": [sim.arac.uzunluk, sim.arac.genislik, sim.arac.dingil, sim.arac.arka]}, open(os.path.join(CIKTI, "kayit.json"), "w"))
    yaz(os.path.join(KOK, "panel", "kayitlar", "carla_tanitim.json"), kayit, h, sim.arac, b, list(enk) + E, "CARLA: büyük kamyon Kahramanmaraş'ta", yikik=[np.array(p.exterior.coords)[:-1] for p in yikik])
    S.senkron(w, False)


def insan(port, tohum):
    from sim_carla import insan as I
    kas = I.KASABA[(tohum // 4) % 2]
    c = S.baglan(port)
    w, h = S.kasaba(c, kas), yukle(kas)
    S.senkron(w)
    S.temizle(w)
    p = next(p for p in h.parcalar if not p.kavsak and p.uz > 30)
    s = S.CarlaSim(w, *p.xy[10], p.aci[10], lidar=False, kamyon=S.BUYUK)
    arac = s.arac
    s.kapat()
    tut = {}

    class F:
        def __init__(self, sim, kok):
            self.c = Cekim(sim, {"arka": KAM["arka"], "surucu": KAM["surucu"]}, ad="insan_")
            tut["t"] = []

        def topla(self):
            self.c.topla()

        def yaz(self):
            self.c.bitir()
    import sim_carla.sinav as N
    N.Film = F
    kam, I.KAMERA = I.KAMERA, {}
    r = I.tek(w, h, arac, tohum, S.BUYUK, video="arka", ayar="TUR4") if False else None
    # tek() kamera sozlugunu ister: bos birakip cekimi F ile yapiyoruz
    I.KAMERA = {"arka": kam["arka"]}
    r = I.tek(w, h, arac, tohum, S.BUYUK, video="arka", ayar="TUR4")
    json.dump({k: r[k] for k in ("vardi", "carpti", "sure_sn", "olaylar", "bekledi")}, open(os.path.join(CIKTI, "insan.json"), "w"))
    print(r["vardi"], r["carpti"], r["olaylar"])
    S.senkron(w, False)


if __name__ == "__main__":
    P = int(os.environ.get("PORT", 2000))
    insan(P, int(sys.argv[2])) if len(sys.argv) > 1 else maras(P)
