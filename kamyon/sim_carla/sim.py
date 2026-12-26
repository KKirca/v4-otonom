"""CARLA baglantisi: hafif simulatorle AYNI arayuz (gozlem / uygula). Senkron kip, sabit adim 0,05 sn.

Eksen: harita_y = -carla_y, harita_aci = -carla_aci. Konum = arka dingilin ortasi.
"""
import math
import os
import queue
from collections import deque
import carla
import numpy as np
from beyin.arac import AracOlcu
from beyin.arayuz import Gozlem

DT = 0.05
KAMYON = "vehicle.carlamotors.carlacola"
BUYUK = "vehicle.carlamotors.european_hgv"        # 7,94 x 2,89 m
GAZ = {KAMYON: (0.42, 0.35, 0.0), BUYUK: (0.05, 0.25, 0.03)}      # gaz pedali = a + b * istenen + c * hiz (arac basina olculdu)
KAYMA = {KAMYON: (0.168, -0.100), BUYUK: (0.306, -0.133)}  # donuste yana kayma (beyin/konum.py); gelistirme yolculuklarindan olculdu
YER_ALT, YER_UST = 0.3, 3.0      # lidarda tutulan yukseklik araligi (m)
YER_SAYILMAZ = ("static.road", "static.roadline", "static.ground", "static.terrain")
GECIKME = 0.05                   # komut kuyrugu; CARLA direksiyonunun kendi gecikmesiyle (yaklasik 0,15 sn) toplam 0,2 sn


def baglan(port=2000, sure=60.0):
    c = carla.Client("127.0.0.1", port)
    c.set_timeout(sure)
    return c


def senkron(w, ac=True):
    s = w.get_settings()
    s.synchronous_mode, s.fixed_delta_seconds = ac, DT if ac else None
    s.substepping, s.max_substep_delta_time, s.max_substeps = True, 0.01, 10
    w.apply_settings(s)


def kasaba(c, ad):
    """Kasabayi (gerekirse) yukler, park etmis araclari kaldirir, haritayi diske yazar."""
    from beyin.haritalar import KLASOR
    w = c.get_world()
    if w.get_map().name.split("/")[-1] != ad:
        w = c.load_world(ad)
    if ad.endswith("_Opt"):
        w.unload_map_layer(carla.MapLayer.ParkedVehicles)
    yol = os.path.join(KLASOR, ad + ".xodr")
    if not os.path.exists(yol):
        open(yol, "w").write(w.get_map().to_opendrive())
    return w


def temizle(w):
    for a in w.get_actors():
        if a.type_id.startswith(("vehicle.", "sensor.", "static.prop.")):
            if a.type_id.startswith("sensor."):
                a.stop()
            a.destroy()
    w.tick()


def poz(t, ileri=0.0):
    a = math.radians(t.rotation.yaw)
    return t.location.x + ileri * math.cos(a), -(t.location.y + ileri * math.sin(a)), -a


def olc(v):
    """Aracin gercek olculeri (sinir kutusu, dingil). Direksiyon siniri 35 derece tutulur (tekerlek 70'e kadar donuyor)."""
    bb, t = v.bounding_box, v.get_transform()
    f, W = t.get_forward_vector(), []
    for q in v.get_physics_control().wheels:
        d = carla.Location(q.position.x / 100, q.position.y / 100, q.position.z / 100) - t.location
        W.append((d.x * f.x + d.y * f.y, q.max_steer_angle, abs(d.x * f.y - d.y * f.x)))
    on = np.mean([x for x, s, _ in W if s > 1])
    ar = np.mean([x for x, s, _ in W if s <= 1])
    iz = 2 * np.mean([y for _, s, y in W if s > 1])
    arka = ar + bb.extent.x - bb.location.x
    return AracOlcu(round(2 * bb.extent.x, 3), round(2 * bb.extent.y, 3), round(float(on - ar), 3), round(float(arka), 3)), float(ar), max(s for _, s, _ in W), float(iz)


class CarlaSim:
    """engeller: engel aktorleri zaten dunyada (sim_carla.enkaz). poligonlar: hakem icin gercek yerleri."""

    def __init__(self, w, x, y, aci, poligonlar=(), kamera=None, kamyon=KAMYON, lidar=True, kaldirim=False, zemin_isin=False):
        self.zemin_isin = zemin_isin                         # Tur 3 C3: yokusta zemini isin boyunca yuruyerek ayir
        from shapely.geometry import Polygon
        self.w, self.adim_no, self.carpti, self.carpanlar, self.en_yakin = w, 0, False, [], float("inf")
        self.yol_dz, self.yol_n = None, 0
        self.pay = (0.6, 0.2) if kamyon == BUYUK else (0.15, 0.15)      # kendi govdesi (buyukte ceki kancasi ve aynalar disari tasiyor)
        self.gaz = GAZ.get(kamyon, GAZ[KAMYON])
        self.kaldirim, self.kenar = kaldirim, None           # kaldirim: lidar halkalarindan kaldirim basamagi da cikarilir
        self.engeller = [np.asarray(e, float) for e in poligonlar]
        self.poli = [Polygon(e) for e in self.engeller]
        self.hareketli = []
        self.aktor, self.kuyruk = [], deque([(0.0, 0.0, 1.0, False)] * int(round(GECIKME / DT)))
        bl = w.get_blueprint_library()
        b = bl.find(kamyon)
        z = self._zemin(x, y)
        t = carla.Transform(carla.Location(x, -y, z + 0.6), carla.Rotation(yaw=-math.degrees(aci)))
        self.v = w.try_spawn_actor(b, t)
        if self.v is None:
            raise RuntimeError("kamyon konamadi: %.1f %.1f" % (x, y))
        self.aktor.append(self.v)
        w.tick()
        self.arac, self.arka_x, self.tam, self.iz_gen = olc(self.v)
        t.location.x -= self.arka_x * math.cos(aci)          # arka dingil tam (x,y)'ye gelsin
        t.location.y += self.arka_x * math.sin(aci)
        self.v.set_transform(t)
        bb = self.v.bounding_box
        self.lz = bb.location.z + bb.extent.z + 0.35
        self.tarama, self.kare_no = queue.Queue(), 0
        if lidar:
            lb = bl.find("sensor.lidar.ray_cast")
            for k, d in dict(channels=32, range=40, rotation_frequency=1 / DT, points_per_second=int(32 * 720 / DT), upper_fov=2, lower_fov=-32,
                             horizontal_fov=360, dropoff_general_rate=0.0, dropoff_intensity_limit=1.0, dropoff_zero_intensity=0.0, noise_stddev=0.03).items():
                lb.set_attribute(k, str(d))
            if kamyon == BUYUK:                              # uzun tavan onunu golgeliyordu: biri onde biri arkada, 2 m yukseklikte iki lidar
                yer = [(bb.location.x + bb.extent.x + 0.12, 2.0), (bb.location.x - bb.extent.x - 0.12, 2.0)]
            else:
                yer = [(bb.location.x, self.lz)]
            self.taramalar = []
            for i, (lx, lz) in enumerate(yer):
                if kamyon == BUYUK and i == 0:               # on lidar 64 halka: alcak enkaz icin
                    lb.set_attribute("channels", "64")
                    lb.set_attribute("points_per_second", str(int(64 * 720 / DT)))
                else:
                    lb.set_attribute("channels", "32")
                    lb.set_attribute("points_per_second", str(int(32 * 720 / DT)))
                self.lidar = w.spawn_actor(lb, carla.Transform(carla.Location(lx, 0, lz)), attach_to=self.v)
                self.aktor.append(self.lidar)
                q = self.tarama if i == 0 else queue.Queue()
                self.taramalar.append(q)
                self.lidar.listen(q.put)
        else:
            self.lidar = None
        cs = w.spawn_actor(bl.find("sensor.other.collision"), carla.Transform(), attach_to=self.v)
        self.aktor.append(cs)
        cs.listen(self._carpma)
        self.kamera = {}
        for ad, (yer, bak, fov) in (kamera or {}).items():
            cb = bl.find("sensor.camera.rgb")
            for k, d in dict(image_size_x=960, image_size_y=540, fov=fov).items():
                cb.set_attribute(k, str(d))
            cb.set_attribute("sensor_tick", "0.1")
            s = w.spawn_actor(cb, carla.Transform(carla.Location(*yer), carla.Rotation(*bak)), attach_to=self.v)
            q = queue.Queue()
            s.listen(q.put)
            self.kamera[ad] = q
            self.aktor.append(s)
        self.v.apply_control(carla.VehicleControl(brake=1.0))
        for _ in range(20):                                  # yere otursun
            w.tick()
        self.t0 = w.get_snapshot().timestamp.elapsed_seconds
        self.carpti, self.carpanlar = False, []
        self._bosalt()

    def _zemin(self, x, y):
        p = self.w.get_map().get_waypoint(carla.Location(x, -y, 0), project_to_road=True)
        return p.transform.location.z if p else 0.0

    def _carpma(self, e):
        ad = e.other_actor.type_id if e.other_actor else "?"
        self.carpanlar.append((e.frame, ad))
        if ad not in YER_SAYILMAZ:
            self.carpti = True

    def _bosalt(self):
        for q in getattr(self, "taramalar", [self.tarama]):
            while not q.empty():
                q.get_nowait()

    def _oku(self):
        """Bu karenin taramasi: yer elenir, noktalar arac eksenine (arka dingil) cevrilir."""
        f, T = self.w.get_snapshot().frame, []
        try:
            for q in self.taramalar:
                while True:
                    m = q.get(timeout=2.0)
                    if m.frame >= f:
                        break
                P = np.frombuffer(m.raw_data, dtype=np.float32).reshape(-1, 4)[:, :3].astype(float)
                M = np.array(m.transform.get_matrix())
                T.append((m, P @ M[:3, :3].T + M[:3, 3]))
        except queue.Empty:
            return None
        D = np.vstack([q[1] for q in T])
        z = D[:, 2] - self.zemin_z
        if self.kaldirim:                                    # yol duzeyi lidardan olculur: her arac yere farkli oturur (buyuk kamyonda 22 cm)
            ca, sa = math.cos(self.aci), math.sin(self.aci)
            ex, ey = D[:, 0] - self.x, -D[:, 1] - self.y
            yak = z[(np.abs(z) < 0.35) & (np.abs(ex * ca + ey * sa) < 16) & (np.abs(-ex * sa + ey * ca) < 1.8)]      # yalniz kendi seridimiz: kaldirim karismasin
            if len(yak) > 50:
                m0 = float(np.median(yak))
                self.yol_n += 1                              # lidarin yerden yuksekligi araca sabittir: ilk 10 taramada olculur, sonra ancak cok yavas degisir
                self.yol_dz = m0 if self.yol_dz is None else self.yol_dz + (0.2 * (m0 - self.yol_dz) if self.yol_n < 10 else 0.02 * float(np.clip(m0 - self.yol_dz, -0.02, 0.02)))
            z = z - (self.yol_dz or 0.0)
            K, i = [], 0
            for m, d in T:
                K.append(self._basamak(m, d, z[i:i + len(d)]))
                i += len(d)
            self.kenar = np.vstack(K)
            self.alcak = self._alcak(D, z)
        m = (z > YER_ALT) & (z < YER_UST)
        if self.zemin_isin:
            from beyin.zemin import zemin_ayir
            ex, ey = D[:, 0] - self.x, -D[:, 1] - self.y
            c, s = math.cos(self.aci), math.sin(self.aci)
            m = zemin_ayir(np.c_[ex * c + ey * s, -ex * s + ey * c, z], YER_ALT, YER_UST)
        D = D[m]
        x, y, a = self.x, self.y, self.aci
        dx, dy = D[:, 0] - x, -D[:, 1] - y
        c, s = math.cos(a), math.sin(a)
        L = np.c_[dx * c + dy * s, -dx * s + dy * c]
        if len(L):                                           # yarim derecede bir en yakin nokta (2 boyutlu lidar gibi)
            o = np.array([-self.arka_x, 0.0])
            v = L - o
            r, b = np.hypot(v[:, 0], v[:, 1]), np.round(np.degrees(np.arctan2(v[:, 1], v[:, 0])) * 2).astype(int)
            A = self.arac                                    # kendi kasasi
            dis = ~((L[:, 0] > -A.arka - self.pay[0]) & (L[:, 0] < A.on + self.pay[0]) & (np.abs(L[:, 1]) < A.genislik / 2 + self.pay[1]))
            L, r, b, zz = L[dis], r[dis], b[dis], z[m][dis]
            i = np.lexsort((r, b))
            L, r, b, zz = L[i], r[i], b[i], zz[i]
            if len(b):
                ilk = np.r_[True, np.diff(b) != 0]
                g = np.cumsum(ilk) - 1                       # yon grubu: en yakin noktanin 0,7 m gerisine kadar olanlarin tepesi
                yakin = r < r[ilk][g] + 0.7
                self.yuk = np.full(g[-1] + 1, 0.0)
                np.maximum.at(self.yuk, g[yakin], zz[yakin])
                L = L[ilk]
            else:
                self.yuk = np.zeros(0)
        else:
            self.yuk = np.zeros(0)
        return L

    def _alcak(self, D, z):
        """Yol duzlemi: yakin, alcak noktalara saglam duzlem oturtulur; ondan 7-30 cm yukaridaki noktalar (arac ekseninde x, y, yukseklik)."""
        dx, dy = D[:, 0] - self.x, -D[:, 1] - self.y
        c, s = math.cos(self.aci), math.sin(self.aci)
        X, Y = dx * c + dy * s, -dx * s + dy * c
        m = (np.abs(z) < 0.35) & (X > 0) & (X < 24) & (np.abs(Y) < 7)
        X, Y, Z = X[m], Y[m], z[m]
        if len(X) < 60:
            return np.zeros((0, 3))
        on = self.arac.on
        orta = (np.abs(Y) < 1.6) & (X > on + 0.3) & (X < on + 6.0)          # burnun hemen onu: kamyonun gidecegi yol
        if orta.sum() < 30:
            return np.zeros((0, 3))
        if abs(float(np.median(Z[orta]))) > 0.05:                             # burnumuzun onu yol degil (refuj, bosluk): altimizdaki yol duzeyini kullan
            y = (Z > 0.045) & (Z < 0.32)
            return np.c_[X[y], Y[y], Z[y]]
        G, k = np.c_[X, Y, np.ones(len(X))], (np.abs(Z - np.median(Z[orta])) < 0.05) & (np.abs(Y) < 3.0)
        for _ in range(3):
            if k.sum() < 40:
                return np.zeros((0, 3))
            # egim onseli: 1 derece (std); donuste karsi kaldirim duzlemi egmesin
            n = k.sum()
            H = G[k].T @ G[k] / n + np.diag([0.0004 / 0.017 ** 2, 0.0004 / 0.017 ** 2, 0.0])
            c0 = float(np.median(Z[orta]))
            q = np.linalg.solve(H + np.diag([0, 0, 1e-9]), G[k].T @ Z[k] / n)
            if abs(q @ [on + 3.0, 0.0, 1.0] - c0) > 0.03:                      # burnumuzun onundeki duzeyle uyusmuyor
                q = np.array([0.0, 0.0, c0])
            e = Z - G @ q
            k = (np.abs(e) < 0.035) & (np.abs(Y) < 4.0)
        y = (e > 0.045) & (e < 0.32)
        return np.c_[X[y], Y[y], e[y]]

    def _basamak(self, m, D, z):
        """Ayni halkada yan yana iki nokta arasinda 6-40 cm yukseklik atlamasi = kaldirim basamagi. Noktalardan biri YOL duzeyinde olmali: yukari basamak = kaldirim, asagi basamak = asfaltin bittigi yer (kaldirimin dis kenari sayilmaz). Arac ekseninde (N,2)."""
        X, Y = D[:, 0], -D[:, 1]
        n = np.array([m.get_point_count(i) for i in range(m.channels)])
        hal = np.repeat(np.arange(len(n)), n)
        dz = np.abs(np.diff(z))
        k = (hal[1:] == hal[:-1]) & (dz > 0.06) & (dz < 0.4) & (np.minimum(np.abs(z[1:]), np.abs(z[:-1])) < 0.04) & (np.maximum(z[1:], z[:-1]) < 0.45) & (np.hypot(np.diff(X), np.diff(Y)) < 0.6)
        dx, dy = (X[1:][k] + X[:-1][k]) / 2 - self.x, (Y[1:][k] + Y[:-1][k]) / 2 - self.y
        c, s = math.cos(self.aci), math.sin(self.aci)
        E = np.c_[dx * c + dy * s, -dx * s + dy * c]
        return E[np.hypot(E[:, 0], E[:, 1]) < 25]

    def gozlem(self):
        t = self.v.get_transform()
        self.x, self.y, self.aci = poz(t, self.arka_x)
        self.zemin_z = t.location.z
        v, f = self.v.get_velocity(), t.get_forward_vector()
        self.hiz = v.x * f.x + v.y * f.y + v.z * f.z
        self.t = self.adim_no * DT
        P = self._oku() if self.lidar is not None and self.adim_no % 2 == 0 else None
        return Gozlem(self.t, self.x, self.y, self.aci, self.hiz, P, self.kenar if P is not None and self.kaldirim else None, self.yuk if P is not None and self.kaldirim else None,
                      self.alcak if P is not None and self.kaldirim else None)

    def uygula(self, k):
        self.kuyruk.append((k.direksiyon, float(np.clip(k.gaz, 0, 1)), float(np.clip(k.fren, 0, 1)), k.geri))
        d, gaz, fren, geri = self.kuyruk.popleft()
        d = float(np.clip(d, -self.arac.direksiyon, self.arac.direksiyon))
        if (-1 if geri else 1) * self.hiz < -0.05:
            gaz, fren = 0.0, max(fren, 0.5)
        # CARLA aci degerini ICTEKI tekere verir (Ackermann); bisiklet modelindeki aciya cevir (olculdu: 35 dereceden 0,207 yerine 0,263 egrilik)
        td = math.tan(abs(d))
        d = math.copysign(math.atan(td / (1 - td * self.iz_gen / (2 * self.arac.dingil))), d)
        kat = float(np.interp(abs(self.hiz) * 3.6, [0, 20, 60, 120], [1, 0.9, 0.8, 0.7]))   # aracin steering_curve'u
        self.v.apply_control(carla.VehicleControl(throttle=min(1.0, self.gaz[0] + self.gaz[1] * gaz + self.gaz[2] * abs(self.hiz)) if gaz > 0.02 else 0.0, brake=fren * 0.5, steer=-math.degrees(d) / self.tam / kat, reverse=bool(geri)))
        self.w.tick()
        self.adim_no += 1
        if self.poli:
            from shapely.geometry import Polygon
            x, y, a = poz(self.v.get_transform(), self.arka_x)
            g = Polygon(self.arac.kose(x, y, a))
            u = min(g.distance(p) for p in self.poli)
            self.en_yakin = min(self.en_yakin, u)
            if u <= 0 and not self.carpti:                   # sensor yakalamasa da kutular kesisirse carpma say
                self.carpti = True
                self.carpanlar.append((0, "kutu"))

    def kapat(self):
        for a in self.aktor[::-1]:
            try:
                if a.type_id.startswith("sensor."):
                    a.stop()
                a.destroy()
            except RuntimeError:
                pass
        self.aktor = []
        try:
            self.w.tick()
        except RuntimeError:
            pass
