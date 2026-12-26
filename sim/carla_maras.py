"""Kahramanmaraş yol ağını CARLA sunucusunda açar ve kamyonu orada sürer. Ölçütlü sınav değil, "açılıyor ve sürülüyor mu" denemesi.

  LC_ALL=C python -m sim.maras_xodr                    # önce harita dosyası
  LC_ALL=C python -m sim.carla_maras 3 [--video]       # 3 yolculuk, engelsiz

Harita yalnız yol yüzeyidir: bina, enkaz, kaldırım yok. Yol ağı aynı OSM dosyasından, gidilebilir alan CARLA'nın şeritlerinden okunur."""
import json
import os
import sys

import carla
import networkx as nx
import numpy as np
import pyproj
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

from sim import carla_kosu as C
from sim import kosu, maras_xodr, ortak, ortak_carla, ortak_kos, rota


def yol_agi():
    """OSM yolları -> yerel metre cinsinden yol ağı (kavşak ve uçlar düğüm)."""
    t = pyproj.Transformer.from_crs(4326, maras_xodr.PROJ, always_xy=True)
    N, W, _ = maras_xodr.oku(); P = maras_xodr.kirp(N, W, t)
    xy = {n: t.transform(N[n][1], N[n][0]) for p, _ in P for n in p}
    say = {}
    for p, _ in P:
        for i, n in enumerate(p):
            say[n] = say.get(n, 0) + (2 if i in (0, len(p) - 1) else 1)
    G = nx.MultiDiGraph()
    for p, e in P:
        kes = [i for i, n in enumerate(p) if say[n] > 1]
        for i, j in zip(kes[:-1], kes[1:]):
            u, v = p[i], p[j]
            g = LineString([xy[n] for n in p[i:j + 1]])
            for n in (u, v):
                G.add_node(n, x=xy[n][0], y=xy[n][1])
            tek = e.get("oneway") in ("yes", "true", "1") or e.get("junction") == "roundabout"
            G.add_edge(u, v, geometry=g, length=g.length, highway=e["highway"], width="6.7")
            if not tek:
                G.add_edge(v, u, geometry=g.reverse(), length=g.length, highway=e["highway"], width="6.7")
    return G.subgraph(max(nx.strongly_connected_components(G), key=len)).copy()


def alan_oku(m, yari=maras_xodr.YARI):
    kare = []
    for q in m.generate_waypoints(2.0):
        T = q.transform; o = np.array([T.location.x, -T.location.y])
        if q.lane_type != carla.LaneType.Driving or np.abs(o).max() > yari + 60:
            continue
        a = -np.radians(T.rotation.yaw); f, s = np.array([np.cos(a), np.sin(a)]) * 1.3, np.array([-np.sin(a), np.cos(a)]) * (q.lane_width / 2 + 0.35)
        kare.append(Polygon([o + f + s, o - f + s, o - f - s, o + f - s]))
    return unary_union(kare).buffer(0.6, 4).buffer(-0.6, 4)


def main():
    n, video = int(sys.argv[1]), "--video" in sys.argv
    c = carla.Client("localhost", 2000); c.set_timeout(300)
    d = c.generate_opendrive_world(open(maras_xodr.CIKTI + ".xodr", encoding="utf-8").read(),
                                   carla.OpendriveGenerationParameters(vertex_distance=2.0, max_road_length=500.0, wall_height=0.0, additional_width=0.6, smooth_junctions=True, enable_mesh_visibility=True))
    q = d.get_settings(); q.synchronous_mode, q.fixed_delta_seconds, q.substepping, q.max_substep_delta_time, q.max_substeps = True, C.DT, True, 0.01, 10; d.apply_settings(q); d.tick()
    try:
        G, alan = yol_agi(), alan_oku(d.get_map())
        print("açıldı: {} kavşak, {} kenar, yol alanı {:.0f} m2".format(len(G), G.number_of_edges(), alan.area), flush=True)
        r, ic, out = np.random.default_rng(80), sorted(k for k, e in G.nodes(data=True) if max(abs(e["x"]), abs(e["y"])) < maras_xodr.YARI - 50), []
        while len(out) < n:
            a, b = (int(x) for x in r.choice(ic, 2, replace=False))
            yol, m = rota.kamyon_rotasi(G, a, b)
            if yol is None or not 250 < m < 600 or len(yol) < 3 or rota.secilen(G, yol[0], yol[1])[1]["length"] < 45:
                continue
            S, w = dict(bas=a, hedef=b, yol=yol, poz=kosu.bas_poz(G, yol, 14.0), moloz=[], kapali=set()), []
            yer = "outputs/sim/ortak_carla_maras_{}.mp4".format(len(out)) if video and not out else None
            k = C.kos(d, G, alan, S, len(out), sure=ortak.SURE, video=yer, olcu=ortak_carla.ITFAIYE, menzil=40, gurultu=0.03, hiz_sayaci=w, **ortak.SURUCU)
            h = ortak_kos.degerlendir(k, set())
            out.append({"bas": a, "hedef": b, "vardi": k["vardi"], "carpma": bool(k["carpisma"]), "yol_disi_m": round(k["yol_disi"], 2), "sure_s": round(k["sure"], 1), "yol_m": round(k["mesafe"]), "kare_sn": round(ortak_carla.kare_ozeti(w)[0], 1), "gecti": not h, "neden": h})
            print(json.dumps(out[-1], ensure_ascii=False), [tuple(v for q, v in o.items() if q not in "xy") for o in k["olaylar"][-4:]], flush=True)
        os.makedirs("sim/sonuclar", exist_ok=True)
        json.dump(out, open("sim/sonuclar/maras_opendrive_carla.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    finally:
        ortak_carla.birak(d)


if __name__ == "__main__":
    main()
