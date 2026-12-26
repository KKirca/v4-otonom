"""Asama 14: gercekci Kahramanmaras sahnesi. Zemin = uydu fotografi (11 Subat 2023), ayakta binalar = OSM izleri + CARLA'nin hazir bina modelleri, yikiklar = moloz.

  ./py -m sim_carla.sahne --port 2010 --foto      sahneyi kurar, 6 aciyla fotograf ceker (logs/sahne_*.png), hizini olcer
GORSEL VARSAYIM: kat sayisi (2-6, sabit tohum), bina gorunusu ve yukseklikleri. Bina yerleri OSM 2023-04-01 izleridir. Zemin duzdur (egim yok).
Fotograf: Maxar Open Data (CC BY-NC 4.0, ticari kullanilamaz).
"""
import argparse
import math
import os
import queue
import time
import carla
import numpy as np
from araclar import maras as M
from beyin.haritalar import KOK, yukle
from sim_carla import sim as S

FOTO = os.path.join(KOK, "veri", "osm", "maras_uydu_2023-02-11.tif")
FOTO_KAYMA = (-3.35, 0.61)                      # son_olcum_kayma.json; gozle dogrulandi (yollar sokaklarin ortasina oturuyor)
OPT = "/Game/Carla/Static/Building/00_Opt/"
# model: (yol, en x, boy y, yukseklik, merkez x, merkez y) metre; bounding box'tan olculdu
MODEL = [("SM_Block01_fixed_Opt", 13.2, 20.2, 14.4, -0.2, -0.1), ("SM_Block05_Opt", 7.6, 9.8, 25.2, 0, 0), ("SM_Block08_Opt", 11.8, 29.6, 11.0, 0, 0.3),
         ("SM_Block07_1_fixed_Opt", 9.6, 29.0, 8.6, 0, 0), ("SM_TerracedHouse02_1_Opt", 9.8, 9.0, 7.4, 0, 0), ("SM_TerracedHouse02_2_Opt", 9.8, 9.0, 7.4, 0, 0),
         ("SM_House12_1_Opt", 10.4, 9.8, 6.4, -0.1, 0), ("SM_Apartment02_1_Opt", 12.0, 9.4, 7.6, 0.3, 0)]
ZEMIN = "/Game/Carla/Static/SideWalk/Unique/SM_basketFloor.SM_basketFloor"
DOSEME = "/Game/Carla/Static/SideWalk/SideWalk/Town03_SideWalk/SM_Road_Grass_Town03_1.SM_Road_Grass_Town03_1"      # 22,6 x 14,8 x 3,4 m levha: yikilan kat dosemesi
KUP = "/Engine/BasicShapes/Cube.Cube"


def _mesh(bl, yol, x, y, z, boy=1.0, aci=0.0, yat=0.0, dev=0.0):
    b = bl.find("static.prop.mesh")
    b.set_attribute("mesh_path", yol)
    b.set_attribute("scale", "%.3f" % boy)
    return carla.command.SpawnActor(b, carla.Transform(carla.Location(float(x), float(-y), float(z)), carla.Rotation(yaw=-math.degrees(aci), pitch=yat, roll=dev)))


def _toplu(c, K, n=250):
    ids = []
    for i in range(0, len(K), n):
        ids += [(r.actor_id if not r.error else 0) for r in c.apply_batch_sync(K[i:i + n], True)]
    return ids


def _doku(A):
    """(h,w,3) uint8 -> carla.TextureColor"""
    h, w = A.shape[:2]
    t = carla.TextureColor(w, h)
    ilk = int(0.45 * w) if h == w else 0                      # zemin modelinde dokunun yalniz u > 0,466 bolumu gorunur
    for j, s in enumerate(A.tolist()):
        for i in range(ilk, w):
            r, g, b = s[i]
            t.set(i, j, carla.Color(r, g, b, 255))
    return t


def zemin(c, w, foto=True, olcek=8.0, piksel=448, adet=(7, 13)):
    """Uydu fotografi kapli duz zemin. Kucuk levhalar: buyukler uzaktan cizilmiyor (motorun uzaklik siniri). Yol yuzeyinin 10 cm altinda."""
    import rasterio
    from pyproj import Transformer
    bl, h = w.get_blueprint_library(), yukle("maras")
    r = rasterio.open(FOTO)
    im = np.moveaxis(r.read(), 0, -1)
    tr = Transformer.from_crs(h.izdusum, 32637, always_xy=True)
    ex, ey, ust = 226.54 / 20 * olcek, 121.36 / 20 * olcek, 7.796 / 20 * olcek
    gx, gy = 2 * ex - 6.0, 2 * ey - 6.0                       # kenarlari ustuste binsin
    ids = _toplu(c, [_mesh(bl, "/Engine/BasicShapes/Plane.Plane", 0, 0, -0.45, 2400.0)])      # ufka kadar duz taban
    for a in range(adet[0]):
        for b in range(adet[1]):
            x, y = (a - (adet[0] - 1) / 2) * gx, (b - (adet[1] - 1) / 2) * gy
            once = set(w.get_names_of_all_objects())
            i = _toplu(c, [_mesh(bl, ZEMIN, x, y, -0.10 - ust - 0.004 * ((a + b) % 2), olcek)])
            ids += i
            w.tick()
            if not foto:
                continue
            ad = [q for q in w.get_names_of_all_objects() if q not in once]
            n = m = piksel
            U, V = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(m) + 0.5) / m)
            X, Y = x + (0.49917 - V) / 0.0444 * olcek, y + (0.73537 - U) / 0.0444 * olcek      # doku eslemesi olculdu (KARARLAR.md 15)
            ux, uy = tr.transform(X + FOTO_KAYMA[0], Y + FOTO_KAYMA[1])
            q, s = ~r.transform * (ux, uy)
            ic = (q >= 0) & (q < im.shape[1] - 1) & (s >= 0) & (s < im.shape[0] - 1)
            A = np.full((m, n, 3), (120, 112, 98), np.uint8)
            A[ic] = im[s[ic].astype(int), q[ic].astype(int)]
            A = (A.astype(float) * 0.6).astype(np.uint8)      # gunes isigiyla patlamasin
            t = _doku(A)
            for z in ad:
                w.apply_color_texture_to_object(z, carla.MaterialParameter.Diffuse, t)
            w.tick()
    return ids


def varsayilan_yikik():
    """Uydu modelinin 'yikik' dedigi binalar ve varsayilan enkaz (9,4 m)."""
    return [p for p, sev, _ in M.binalar() if sev == "kapat"], M.enkaz()


def bina_plani(tohum=11, yikik=None, enk=None):
    """Ayakta binalar icin [(model no, olcek, x, y, aci)] (CARLA'siz; testte de kullanilir). Yola girmez, yikik isaretlileri atlar."""
    from shapely import STRtree
    from shapely.affinity import rotate, translate
    from shapely.geometry import box
    from araclar.dunya import binalar
    h, r = yukle("maras"), np.random.default_rng(tohum)
    if yikik is None:
        yikik, enk = varsayilan_yikik()
    from shapely.geometry import Polygon
    Yk = [p.buffer(0) for p in yikik] + [Polygon(e).buffer(0) for e in enk]
    T, L, konan = STRtree(Yk), [], []
    for p in binalar():
        if p.area < 45 or any(Yk[i].intersects(p) for i in T.query(p)):
            continue
        q = p.minimum_rotated_rectangle
        c = np.array(q.exterior.coords)
        k = np.hypot(*np.diff(c[:3], axis=0).T)
        a = math.atan2(*(c[1] - c[0])[::-1]) if k[0] >= k[1] else math.atan2(*(c[2] - c[1])[::-1])
        U, W_ = max(k), min(k)
        x, y = q.centroid.x, q.centroid.y
        for kis in (1.0, 0.85, 0.7, 0.55):                     # yola degiyorsa kucult
            kose = np.array(translate(rotate(box(-U * kis / 2, -W_ * kis / 2, U * kis / 2, W_ * kis / 2).segmentize(1.0), a, (0, 0), use_radians=True), x, y).exterior.coords)
            if h.disari(kose).min() > 1.0:
                break
        else:
            continue
        U, W_, t = U * kis, W_ * kis, 3.1 * int(r.integers(2, 7))
        if W_ < 4.5:
            continue
        aday = []
        for m, (_, ax, by, hz, _, _) in enumerate(MODEL):
            for d in (0, 1):                                    # model x'i uzun kenara (0) ya da kisa kenara (1)
                u, v = (ax, by) if d == 0 else (by, ax)
                n = max(1, int(round(U / (u * W_ / v))))
                s = min(W_ / v, U / (n * u))
                if 0.35 < s < 2.2:
                    aday.append((2 * (1 - n * u * v * s * s / (U * W_)) + abs(math.log(hz * s / t)), m, d, n, s))
        if not aday:
            continue
        aday.sort()
        _, m, d, n, s = aday[int(r.integers(min(3, len(aday))))]
        u = MODEL[m][1] if d == 0 else MODEL[m][2]
        for j in range(n):
            e = (j - (n - 1) / 2) * u * s
            L.append((m, s, x + e * math.cos(a), y + e * math.sin(a), a + d * math.pi / 2))
    return L


def binalar(c, w, yikik=None, enk=None):
    bl, K = w.get_blueprint_library(), []
    for m, s, x, y, a in bina_plani(yikik=yikik, enk=enk):
        ad, _, _, _, mx, my = MODEL[m]
        K.append(_mesh(bl, OPT + ad + "." + ad, x, y, -0.10, s, a))
    return _toplu(c, K), len(K)


def moloz(c, w, yikik=None, enk=None):
    """Yikik isaretli binalar: yolda sik kucuk bloklar (maras.kur ile ayni), govdede egik doseme levhalari + iri bloklar."""
    from shapely import contains_xy, points
    from shapely.geometry import Polygon
    if yikik is None:
        yikik, enk = varsayilan_yikik()
    bl, h, rng, K = w.get_blueprint_library(), yukle("maras"), np.random.default_rng(5), []
    for e in enk:
        p = Polygon(e)
        x0, y0, x1, y1 = p.bounds
        X, Y = np.meshgrid(np.arange(x0, x1, 1.0), np.arange(y0, y1, 1.0))
        q = np.c_[X.ravel(), Y.ravel()] + rng.uniform(-0.15, 0.15, (X.size, 2))
        ic = p.buffer(-0.62)
        q = q[contains_xy(ic, q[:, 0], q[:, 1])]
        if not len(q):
            continue
        kenar = np.array([ic.exterior.distance(points(z)) for z in q])
        for z in q[(h.disari(q) < 1.5) & (kenar < 1.6)]:
            K.append(_mesh(bl, KUP, *z, 0.42, float(rng.uniform(0.8, 1.0)), float(rng.uniform(0, 1.5)), float(rng.uniform(-12, 12))))
    for p in yikik:
        ic, (x0, y0, x1, y1) = p.buffer(-1.0), p.bounds
        for x in np.arange(x0, x1, 5.0):
            for y in np.arange(y0, y1, 5.0):
                if contains_xy(ic, x, y) and h.disari(np.array([x, y])) > 4.5:
                    if rng.random() < 0.65:
                        K.append(_mesh(bl, DOSEME, x, y, float(rng.uniform(0.2, 2.4)), float(rng.uniform(0.18, 0.32)), float(rng.uniform(0, 3.1)), float(rng.uniform(-24, 24)), float(rng.uniform(-24, 24))))
                    K.append(_mesh(bl, KUP, x + rng.uniform(-2, 2), y + rng.uniform(-2, 2), float(rng.uniform(0.1, 0.9)), float(rng.uniform(1.2, 2.6)), float(rng.uniform(0, 1.5)), float(rng.uniform(-30, 30)), float(rng.uniform(-30, 30))))
    return _toplu(c, K), len(K)


def hava(w):
    q = w.get_weather()                                           # butun alanlar elle verilince isik patliyor; yalniz degisenler
    q.sun_altitude_angle, q.sun_azimuth_angle, q.cloudiness, q.fog_density, q.fog_distance = 38.0, 120.0, 35.0, 3.0, 40.0
    w.set_weather(q)


def yigin(c, w, poligonlar, tohum=9):
    """Bizim koydugumuz engeller: poligonun icini dolduran sik moloz (iri ve ufak bloklar, egik levhalar). Hepsi poligonun ICINDE kalir."""
    from shapely import contains_xy
    from shapely.geometry import Polygon
    bl, r, K = w.get_blueprint_library(), np.random.default_rng(tohum), []
    for e in poligonlar:
        p = Polygon(e).buffer(0)
        x0, y0, x1, y1 = p.bounds
        for boy, ara in ((1.05, 0.95), (0.6, 0.6), (0.4, 0.45)):
            ic = p.buffer(-0.72 * boy)
            for x in np.arange(x0, x1, ara):
                for y in np.arange(y0, y1, ara):
                    q = np.array([x, y]) + r.uniform(-0.12, 0.12, 2)
                    if not ic.is_empty and contains_xy(ic, *q):
                        b = boy * float(r.uniform(0.75, 1.0))
                        K.append(_mesh(bl, KUP, *q, b * float(r.uniform(0.3, 0.5)) + (0.35 if boy < 1 and r.random() < 0.5 else 0.0), b, float(r.uniform(0, 1.5)), float(r.uniform(-25, 25)), float(r.uniform(-25, 25))))
    return [q for q in _toplu(c, K) if q]


def kur(c, w, foto=True, yikik=None, enk=None):
    """-> (kurulan parca, istenen, ayrinti)"""
    t = time.time()
    z = zemin(c, w, foto)
    b, nb = binalar(c, w, yikik, enk)
    m, nm = moloz(c, w, yikik, enk)
    hava(w)
    w.tick()
    return sum(1 for q in z + b + m if q), len(z) + nb + nm, {"bina": sum(1 for q in b if q), "moloz": sum(1 for q in m if q), "sn": round(time.time() - t)}


def fotograf(w, ad, x, y, z, bak, pitch=-12.0, boy=(1280, 720), fov=85):
    from PIL import Image
    cb = w.get_blueprint_library().find("sensor.camera.rgb")
    for k, v in dict(image_size_x=boy[0], image_size_y=boy[1], fov=fov).items():
        cb.set_attribute(k, str(v))
    s, q = w.spawn_actor(cb, carla.Transform(carla.Location(x, -y, z), carla.Rotation(yaw=-math.degrees(bak), pitch=pitch))), queue.Queue()
    s.listen(q.put)
    for _ in range(25):
        w.tick()
    m = None
    while not q.empty():
        m = q.get()
    s.stop()
    s.destroy()
    a = np.frombuffer(m.raw_data, np.uint8).reshape(boy[1], boy[0], 4)[:, :, 2::-1]
    if ad:
        Image.fromarray(a).save(ad)
    return a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=2000)
    ap.add_argument("--foto", action="store_true")
    ap.add_argument("--kurma", action="store_true", help="sahne zaten kurulu, yalniz fotograf")
    a = ap.parse_args()
    from sim_carla.maras import dunya
    c = S.baglan(a.port)
    c.set_timeout(200)
    if a.kurma:
        w = c.get_world()
        S.senkron(w)
    else:
        w = dunya(c, 0.0)
        S.senkron(w)
        w.tick()
        print("kuruldu", *kur(c, w), flush=True)
    if a.foto:
        fotograf(w, os.path.join(KOK, "logs", "sahne_kus.png"), 85, 0, 95.0, math.pi / 2, -90.0, boy=(900, 900), fov=90)
        h = yukle("maras")
        for i, (x, y) in enumerate([(85, 0), (-60, 90), (-200, -120), (180, 200), (0, -230), (240, -60)]):
            p, j = h.bul(x, y, yari=80, kavsak=False)
            q = h.parcalar[p]
            fotograf(w, os.path.join(KOK, "logs", "sahne_%d.png" % i), *q.xy[j], 5.0 if i % 2 else 28.0, q.aci[j], -8 if i % 2 else -28)
    S.senkron(w, False)


if __name__ == "__main__":
    main()
