"""Ayni `Surucu` CARLA 0.9.16'da. CARLA yalniz dunya, fizik ve ham algilayici verir; `agents` ve Traffic Manager kullanilmaz.

Sunucu ayri baslatilir. `carla` ortaminda:
  LC_ALL=C python -m sim.carla_kosu --tur enkaz --tohum 0 [--video]
  LC_ALL=C python -m sim.carla_kosu --sinav

Kamyon: carlamotors.firetruck (8,46 x 2,9 m). Lidar: sensor.lidar.ray_cast (etiketsiz), biri onde biri arkada.
Eksen: CARLA sol elli; bizim y = -CARLA y, yon = -yaw."""
import argparse
import json
import os
import queue
import time

import carla
import networkx as nx
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from sim import kosu, rota
from sim.arac import Olcu
from sim.dunya import Dunya, Engel
from sim.referans import Alan
from sim.surucu import Surucu

DT = 0.05
ARKA_DINGIL = 2.68             # arac merkezinden arka dingile (olculdu)
ITFAIYE = Olcu(boy=8.46, en=2.9, dingil=5.0, arka=1.80, iz=2.2, yukseklik=3.8)
LIDARLAR = ((4.05, 3.4), (-4.55, 3.4))      # (arac merkezinden ileri, yukseklik)
MOLOZ = ("box01", "box02", "box03", "barrel", "clothcontainer", "bin", "container")
ONEMSIZ = ("static.road", "static.roadline", "static.sidewalk", "static.ground", "static.terrain")


# --- harita ---------------------------------------------------------------------------------------------------------
def harita_oku(m):
    """CARLA haritasi -> (yol agi, gidilebilir alan). Dugum: kavsak; kenar: yolun orta cizgisi."""
    w = m.generate_waypoints(1.0)
    kare = []
    for q in w:
        if q.lane_type != carla.LaneType.Driving:
            continue
        T = q.transform; a = -np.radians(T.rotation.yaw); f, s = np.array([np.cos(a), np.sin(a)]) * 0.75, np.array([-np.sin(a), np.cos(a)]) * (q.lane_width / 2 + 0.02)
        o = np.array([T.location.x, -T.location.y])
        kare.append(Polygon([o + f + s, o - f + s, o - f - s, o + f - s]))
    alan = unary_union(kare).buffer(0.4, 4).buffer(-0.4, 4)
    yollar = {}
    for a, _ in m.get_topology():
        if a.is_junction or a.road_id in yollar:
            continue
        sira = [a] + a.next_until_lane_end(1.0)
        c = []
        for q in sira:
            v, L = q.transform.get_right_vector(), q.transform.location
            c.append((L.x - v.x * q.lane_width / 2, -(L.y - v.y * q.lane_width / 2)))
        uc = []
        for q in (sira[0].previous(1.5), sira[-1].next(1.5)):
            uc.append(("J", q[0].junction_id) if q and q[0].is_junction else None)
        yollar[a.road_id] = [np.array(c), uc]
    # Kavsaksiz birlesen yollar: ucun yeri dugum olur.
    for c, uc in yollar.values():
        for i, e in ((0, c[0]), (1, c[-1])):
            if uc[i] is None:
                uc[i] = next((d for d in {u for _, q in yollar.values() for u in q if u and u[0] == "P"} if np.hypot(d[1] - e[0], d[2] - e[1]) < 3), ("P", round(float(e[0]), 1), round(float(e[1]), 1)))
    G = nx.MultiDiGraph()
    dogru = {}
    for c, uc in yollar.values():
        for u, p, q in ((uc[0], c[0], c[min(4, len(c) - 1)]), (uc[1], c[-1], c[-min(5, len(c))])):
            dogru.setdefault(u, []).append((p, (q - p) / max(np.hypot(*(q - p)), 1e-6)))
    no = {u: i for i, u in enumerate(sorted(dogru, key=str))}
    for u, L in dogru.items():          # dugum: yol uzantilarinin kesistigi yer (en kucuk kareler)
        o = np.mean([p for p, _ in L], 0)
        A, b = 0.02 * np.eye(2), 0.02 * o
        for p, d in L:
            M = np.eye(2) - np.outer(d, d); A, b = A + M, b + M @ p
        x = np.linalg.solve(A, b); G.add_node(no[u], x=float(x[0]), y=float(x[1]))
    for k, (c, uc) in yollar.items():
        u, v = no[uc[0]], no[uc[1]]
        c = np.vstack([[G.nodes[u]["x"], G.nodes[u]["y"]], c[2:-2] if len(c) > 8 else c, [G.nodes[v]["x"], G.nodes[v]["y"]]])
        g = LineString(c)
        G.add_edge(u, v, length=g.length, width=8.0, geometry=g, osmid=k)
        G.add_edge(v, u, length=g.length, width=8.0, geometry=LineString(c[::-1]), osmid=k)
    return G, alan


# --- senaryo --------------------------------------------------------------------------------------------------------
def senaryo(G, alan, tur, tohum):
    """-> dict: bas, hedef, yol, poz, moloz [(x, y, yon, ad)], kapali {(u, v)}"""
    r = np.random.default_rng([5, {"surus": 0, "enkaz": 1, "kapali": 2}[tur], tohum])
    n = sorted(G.nodes)
    for _ in range(2000):
        a, b = (int(q) for q in r.choice(n, 2, replace=False))
        yol, m = rota.kamyon_rotasi(G, a, b)
        if yol is None or not 180 < m < 420 or len(yol) < 3 or rota.secilen(G, yol[0], yol[1])[1]["length"] < 45:
            continue
        poz = kosu.bas_poz(G, yol, 14.0)
        xy, kenar = rota.rota_cizgisi(G, yol); c = LineString(xy)
        uygun = [k for k in kenar[1:] if k[4] - k[3] > 60]
        moloz, kapali = [], set()
        if tur == "surus":
            return dict(bas=a, hedef=b, yol=yol, poz=poz, moloz=moloz, kapali=kapali)
        if not uygun:
            continue
        k = uygun[int(r.integers(len(uygun)))]
        s = float(r.uniform(k[3] + 28, k[4] - 28))
        if tur == "kapali":             # yol kapaninca baska yol kalmali
            H = G.copy(); rota.yolu_kapat(H, *k[:3])
            if rota.kamyon_rotasi(H, k[0], b, gelen=yol[yol.index(k[0]) - 1])[0] is None:
                continue
            kapali.add(frozenset(k[:2]))
        p, q = c.interpolate(s), c.interpolate(s + 0.5)
        yon = np.arctan2(q.y - p.y, q.x - p.x); i, y = np.array([np.cos(yon), np.sin(yon)]), np.array([-np.sin(yon), np.cos(yon)])
        taraf = 1 if r.random() < 0.5 else -1
        bosluk = float(r.uniform(4.0, 4.8)) if tur == "enkaz" else 0.0
        boy = float(r.uniform(4, 9))
        for u in np.arange(0, boy, 1.5):
            for e in np.arange(-4.6, 4.6 - (bosluk + 1.2 if bosluk else 0), 1.5):
                m_ = np.array([p.x, p.y]) + i * (u + r.uniform(-0.15, 0.15)) + y * taraf * (e + r.uniform(0, 0.15) * (e > -4))
                moloz.append((float(m_[0]), float(m_[1]), float(r.uniform(0, 2 * np.pi)) if tur == "x" else float(yon), MOLOZ[int(r.integers(len(MOLOZ)))]))
        return dict(bas=a, hedef=b, yol=yol, poz=poz, moloz=moloz, kapali=kapali)
    raise SystemExit("senaryo bulunamadı")


# --- arac baglantisi --------------------------------------------------------------------------------------------------
class Pedal:
    """Ivme ve direksiyon istegi -> gaz, fren, vites, direksiyon orani. Yalniz kendi olctugu hizi kullanir."""

    def __init__(self, o, maks_teker):
        self.o, self.maks, self.hedef, self.toplam, self.teker = o, maks_teker, 0.0, 0.0, 0.0

    def komut(self, a, d, v):
        o = self.o
        self.teker += float(np.clip(d - self.teker, -o.direksiyon_hizi * DT, o.direksiyon_hizi * DT))
        self.hedef = float(np.clip(self.hedef + a * DT, v - 0.8, v + 0.8))
        k = carla.VehicleControl(steer=float(np.clip(-self.teker / self.maks, -1, 1)))
        h = self.hedef
        if abs(h) < 0.05 and a * np.sign(h or 1) <= 0.05:
            k.brake, self.toplam = 0.8, 0.0
            k.reverse = bool(v < -0.1)
            return k
        yon = 1 if h > 0 else -1
        if v * yon < -0.15:                 # once dur, sonra yon degistir
            k.brake, k.reverse, self.toplam = 0.6, bool(v < 0), 0.0
            return k
        e = (h - v) * yon
        self.toplam = float(np.clip(self.toplam + e * DT, -0.5, 1.0))
        u = 0.22 * a * yon + 0.7 * e + 0.5 * self.toplam + 0.12
        k.reverse = yon < 0
        k.throttle, k.brake = float(np.clip(u, 0, 0.9)), float(np.clip(-0.6 * u, 0, 1))
        return k


def poz_oku(v):
    T = v.get_transform(); a = -np.radians(T.rotation.yaw)
    return T.location.x - ARKA_DINGIL * np.cos(a), -T.location.y - ARKA_DINGIL * np.sin(a), float((a + np.pi) % (2 * np.pi) - np.pi)


def kos(dunya, G, alan, S, tohum=0, sure=400.0, video=None, gnss=0.3, olcu=ITFAIYE, menzil=60, gurultu=0.02, hiz_sayaci=None, **surucu_ayar):
    """olcu.gecikme > 0 ise pedal ve direksiyon komutu araca o kadar gec verilir. hiz_sayaci: her adimda duvar saatinin eklendigi liste."""
    from collections import deque

    from sim.arac import kose
    b, aktor, rng = dunya.get_blueprint_library(), [], np.random.default_rng(tohum + 77)
    kare, carpma = [], []
    try:
        x, y, yon = S["poz"]
        E = []
        for mx, my, myon, ad in S["moloz"]:
            z = dunya.get_map().get_waypoint(carla.Location(mx, -my, 0)).transform.location.z
            q = dunya.try_spawn_actor(b.find("static.prop." + ad), carla.Transform(carla.Location(mx, -my, z), carla.Rotation(yaw=-np.degrees(myon))))
            if q is None:
                continue
            aktor.append(q); dunya.tick()
            k = q.bounding_box.get_world_vertices(q.get_transform())
            E.append(Engel(shapely.MultiPoint([(c.x, -c.y) for c in k]).convex_hull, float(max(c.z for c in k)) - z, "moloz"))
        D = Dunya(alan, E)
        z = dunya.get_map().get_waypoint(carla.Location(x, -y, 0)).transform.location.z
        arac = dunya.spawn_actor(b.find("vehicle.carlamotors.firetruck"), carla.Transform(carla.Location(x + ARKA_DINGIL * np.cos(yon), -(y + ARKA_DINGIL * np.sin(yon)), z + 0.3), carla.Rotation(yaw=-np.degrees(yon))))
        aktor.append(arac)
        f = arac.get_physics_control(); f.steering_curve = [carla.Vector2D(0, 1), carla.Vector2D(120, 1)]; arac.apply_physics_control(f)
        kuyruk = []
        for i, h in LIDARLAR:
            L = b.find("sensor.lidar.ray_cast")
            for k, q in dict(channels=64, range=menzil, points_per_second=64 * 720 * 20, rotation_frequency=20, upper_fov=2, lower_fov=-80, horizontal_fov=360, dropoff_general_rate=0.03,
                             noise_stddev=gurultu, dropoff_intensity_limit=0, dropoff_zero_intensity=0).items():
                L.set_attribute(k, str(q))
            a = dunya.spawn_actor(L, carla.Transform(carla.Location(x=i, z=h)), attach_to=arac); aktor.append(a)
            kuyruk.append(queue.Queue()); a.listen(kuyruk[-1].put)
        c = dunya.spawn_actor(b.find("sensor.other.collision"), carla.Transform(), attach_to=arac); aktor.append(c)
        c.listen(lambda e: carpma.append((e.frame, e.other_actor.type_id)))
        if video:
            K = b.find("sensor.camera.rgb"); K.set_attribute("image_size_x", "960"); K.set_attribute("image_size_y", "540"); K.set_attribute("sensor_tick", "0.1")
            k = dunya.spawn_actor(K, carla.Transform(carla.Location(x=-13, z=9), carla.Rotation(pitch=-25)), attach_to=arac); aktor.append(k)
            k.listen(lambda im: kare.append((im.frame, np.frombuffer(im.raw_data, np.uint8).reshape(540, 960, 4)[:, :, :3].copy())))
        arac.apply_control(carla.VehicleControl(brake=1.0))
        for _ in range(30):
            dunya.tick()
        for k in kuyruk:
            while not k.empty():
                k.get()
        carpma.clear()
        s = Surucu(G.copy(), S["bas"], S["hedef"], Alan(alan), poz_oku(arac), olcu=olcu, yol=S["yol"], lidar_ileri=LIDARLAR[0][0] + ARKA_DINGIL, lidar_yukseklik=LIDARLAR[0][1], gnss=gnss, **surucu_ayar)
        P = Pedal(olcu, np.radians(70)); bekleyen = deque([carla.VehicleControl(brake=0.8)] * int(round(olcu.gecikme / DT)))
        kesitler, izlenen = [LineString(q) for q in S.get("kesit", ())], shapely.STRtree([e.sekil for e in E]) if E else None
        r = {"carpisma": None, "yol_disi": 0.0, "en_az_bosluk": 9.0, "izleme": [], "mesafe": 0.0, "konum_hatasi": 0.0, "dar_denendi": False, "engel_yani_hiz": 0.0}
        onceki, iz, n = poz_oku(arac), [], 0
        for n in range(int(sure / DT)):
            x, y, yon = poz_oku(arac)
            H = arac.get_velocity(); v = H.x * np.cos(yon) - H.y * np.sin(yon)
            donme = -np.radians(arac.get_angular_velocity().z)
            tarama = [k.get(timeout=20) for k in kuyruk] if n else None
            nokta = g = None
            if n % 2 == 0 and tarama:
                p, kay = [], []
                for (i, h), t in zip(LIDARLAR, tarama):
                    q = np.frombuffer(t.raw_data, np.float32).reshape(-1, 4)[:, :3].astype(float) * [1, -1, 1] + [i + ARKA_DINGIL, 0, h]
                    p.append(q); kay.append(np.tile([i + ARKA_DINGIL, 0.0], (len(q), 1)))
                nokta = np.vstack(p), np.vstack(kay)
                g = (x + rng.normal(0, gnss), y + rng.normal(0, gnss))
            a, d = s.adim(DT, v * (1 + rng.normal(0, 0.01)) if abs(v) > 0.02 else 0.0, donme + rng.normal(0, np.radians(0.15)) if abs(v) > 0.02 else 0.0, g, nokta)
            bekleyen.append(P.komut(a, d, v)); arac.apply_control(bekleyen.popleft())
            r["mesafe"] += float(np.hypot(x - onceki[0], y - onceki[1])); onceki = (x, y, yon)
            r["konum_hatasi"] = max(r["konum_hatasi"], float(np.hypot(x - s.konum.z[0], y - s.konum.z[1])))
            if n % 4 == 0:
                r["yol_disi"] = max(r["yol_disi"], D.yoldan_cikma(x, y, yon, olcu)); r["en_az_bosluk"] = min(r["en_az_bosluk"], D.acik_bosluk(x, y, yon, olcu))
                if izlenen is not None:
                    govde = Polygon(kose(x, y, yon, olcu))
                    r["dar_denendi"] |= any(govde.intersects(q) for q in kesitler)
                    if len(izlenen.query(govde, predicate="dwithin", distance=1.0)):
                        r["engel_yani_hiz"] = max(r["engel_yani_hiz"], abs(v))
                if s.durum == "SUR" and s.plan is not None:
                    r["izleme"].append(abs(s.ref.izdusum(x, y, s.s)[1]))
                iz.append((round(n * DT, 2), x, y, yon, v, float(np.degrees(d)), a, s.durum + (" p{} i{} ps={:.1f}/{:.1f} serbest={:.1f} yanal={:.2f}".format(len(s.parcalar), s.parcalar[0].isaret, s.ps, s.parcalar[0].boy, s.parca_serbest, s.parcalar[0].izdusum(x, y, s.ps)[1]) if s.durum == "PARCA" and s.parcalar else "")))
            onemli = [q for q in list(carpma) if q[1] not in ONEMSIZ]
            if onemli:
                r["carpisma"] = {"tur": onemli[0][1], "t": round(n * DT, 1), "v": round(v, 2)}
                break
            if s.durum in ("VARDI", "CARESIZ") and abs(v) < 0.05:
                break
            dunya.tick()
            if hiz_sayaci is not None:
                hiz_sayaci.append(time.time())
        h = G.nodes[S["hedef"]]; z = np.array(r.pop("izleme") or [0.0])
        r.update(durum=s.durum, sure=round(n * DT, 1), hedefe=round(float(np.hypot(x - h["x"], y - h["y"])), 1), bildirimler=s.bildirimler, olaylar=s.olaylar, izleme_ort=float(z.mean()), izleme_maks=float(z.max()),
                 degme=sorted({q[1] for q in carpma}), moloz=len(E))
        r["vardi"] = s.durum == "VARDI" and r["hedefe"] < 9.5 and not r["carpisma"]
        yanlis = {frozenset((q["u"], q["v"])) for q in r["bildirimler"]} - S["kapali"]
        r["neden"] = [m for m, k in (("çarpışma", r["carpisma"]), ("yol dışı {:.2f} m".format(r["yol_disi"]), r["yol_disi"] > 0.30), ("yanlış kapalı bildirimi", yanlis), ("varamadı", not r["vardi"]),
                                     ("kapalı yol bildirilmedi", S["kapali"] and not r["bildirimler"])) if k]
        r["gecti"], r["iz"] = not r["neden"], iz
    finally:
        for q in aktor[::-1]:
            if hasattr(q, "stop"):
                q.stop()
            q.destroy()
        dunya.tick()
    if video and kare:
        import cv2
        os.makedirs(os.path.dirname(video), exist_ok=True)
        W = cv2.VideoWriter(video, cv2.VideoWriter_fourcc(*"mp4v"), 20, (960, 540))
        for _, k in sorted(kare, key=lambda q: q[0]):
            W.write(k)
        W.release()
    return r


SINAV = [("Town02_Opt", t, s) for t in ("surus", "enkaz", "kapali") for s in range(1000, 1010)]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--tur", default="surus"); p.add_argument("--tohum", type=int, nargs="+", default=[0]); p.add_argument("--harita", default="Town02_Opt")
    p.add_argument("--sinav", action="store_true"); p.add_argument("--ilk", type=int, default=1000, help="sınavın ilk tohumu"); p.add_argument("--video", action="store_true"); p.add_argument("--port", type=int, default=2000); p.add_argument("--ayrinti", action="store_true")
    a = p.parse_args()
    isler = [(h, t, s - 1000 + a.ilk) for h, t, s in SINAV] if a.sinav else [(a.harita, t, s) for t in a.tur.split(",") for s in a.tohum]
    if not a.sinav and max(a.tohum) >= 1000 and not a.video:
        raise SystemExit("1000 ve üstü tohumlar sınava ayrılmıştır.")
    c = carla.Client("localhost", a.port); c.set_timeout(60)
    ad, out = None, []
    try:
        for harita, tur, tohum in isler:
            if harita != ad:
                d = c.load_world(harita); ad = harita       # her oturum temiz sahneyle baslar
                q = d.get_settings(); q.synchronous_mode, q.fixed_delta_seconds, q.substepping, q.max_substep_delta_time, q.max_substeps = True, DT, True, 0.01, 10; d.apply_settings(q)
                G, alan = harita_oku(d.get_map())
            t = time.time(); S = senaryo(G, alan, tur, tohum)
            r = kos(d, G, alan, S, tohum, video=f"outputs/sim/carla_{tur}_{tohum}.mp4" if a.video else None)
            r.update(harita=harita, tur=tur, tohum=tohum); out.append(r)
            print("{}{} {} t={:.0f} L={:.0f} moloz={} boşluk={:.2f} dışı={:.2f} iz={:.2f}/{:.2f} konum={:.2f} bild={} sn={:.0f} {} {} {}".format(tur, tohum, "GEÇTİ" if r["gecti"] else "KALDI", r["sure"], r["mesafe"], r["moloz"], r["en_az_bosluk"],
                  r["yol_disi"], r["izleme_ort"], r["izleme_maks"], r["konum_hatasi"], len(r["bildirimler"]), time.time() - t, "; ".join(r["neden"]), r["carpisma"] or "", r["degme"]), flush=True)
            if a.ayrinti or not r["gecti"]:
                print("   ", [tuple(o.values()) for o in r["olaylar"][:12]], flush=True)
            if a.ayrinti:
                for z in r["iz"][::10]:
                    print("    t={:6.2f} x={:7.2f} y={:7.2f} yön={:5.2f} v={:5.2f} d={:6.1f} a={:5.2f} {}".format(*z))
    finally:
        if ad:
            q = d.get_settings(); q.synchronous_mode, q.fixed_delta_seconds = False, None; d.apply_settings(q)
    print("| Tür | Geçen | Vardı | Çarpışma | En az boşluk (m) | Yol dışı en çok (m) | Ort. sapma (m) |\n|---|---|---|---|---|---|---|")
    for t in dict.fromkeys(r["tur"] for r in out):
        Q = [r for r in out if r["tur"] == t]
        print("| {} | {} / {} | {} | {} | {:.2f} | {:.2f} | {:.2f} |".format(t, sum(r["gecti"] for r in Q), len(Q), sum(r["vardi"] for r in Q), sum(bool(r["carpisma"]) for r in Q), min(r["en_az_bosluk"] for r in Q), max(r["yol_disi"] for r in Q), max(r["izleme_ort"] for r in Q)))
    if a.sinav:
        json.dump(out, open(f"logs/sim_carla_{a.ilk}.json", "w"), default=str, ensure_ascii=False)


if __name__ == "__main__":
    main()
