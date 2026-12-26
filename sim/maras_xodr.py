"""Kahramanmaraş yol ağını CARLA'nın açabileceği OpenDRIVE dosyasına çevirir ve yol hizasını ölçer. `carla` ortamında; sunucu gerekmez:

  LC_ALL=C python -m sim.maras_xodr        # -> outputs/sim/maras.xodr ve hiza (medyan, p95)

Hiza: OSM yol orta çizgisindeki her 5 m'de bir noktanın, CARLA haritasındaki en yakın şerit ortasına uzaklığı.
Şerit 3,35 m olduğu için kusursuz hizada bile yaklaşık 1,7 m çıkar."""
import glob
import json
import os
from xml.sax.saxutils import quoteattr

import numpy as np

MERKEZ, YARI, PAY = (37.5800, 36.9300), 500.0, 150.0
PROJ = "+proj=tmerc +lat_0={} +lon_0={} +k=1 +x_0=0 +y_0=0 +datum=WGS84 +units=m +no_defs".format(*MERKEZ)
YOLLAR = ("motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street", "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link")
CIKTI = "outputs/sim/maras"


def oku():
    """5 Şubat 2023 tarihli saklı OSM yanıtından sahayı içeren en küçük dosya. -> ({düğüm: (lat, lon)}, [yol])"""
    for f in sorted(glob.glob("cache/tarihli/*.json"), key=os.path.getsize):
        d = json.load(open(f, encoding="utf-8")).get("elements", [])
        N = {e["id"]: (e["lat"], e["lon"]) for e in d if e["type"] == "node"}
        W = [e for e in d if e["type"] == "way" and e.get("tags", {}).get("highway") in YOLLAR]
        if W and N:
            a = np.array(list(N.values()))
            if all(a.min(0) < np.array(MERKEZ) - 0.004) and all(a.max(0) > np.array(MERKEZ) + 0.004):
                return N, W, os.path.basename(f)
    raise SystemExit("önbellekte sahayı içeren OSM dosyası yok")


def kirp(N, W, ileri):
    """Yolları kutunun içindeki ardışık düğüm parçalarına böler."""
    ic = {n: max(map(abs, ileri.transform(o, a))) <= YARI + PAY for n, (a, o) in N.items()}
    out = []
    for w in W:
        p = []
        for n in w["nodes"] + [None]:
            if n is not None and ic.get(n):
                p.append(n); continue
            if len(p) > 1:
                out.append((p, w["tags"]))
            p = []
    return out


def osm_xml(N, P):
    s = ['<?xml version="1.0" encoding="UTF-8"?>\n<osm version="0.6">']
    for n in sorted({n for p, _ in P for n in p}):
        s.append('<node id="{}" version="1" visible="true" lat="{:.8f}" lon="{:.8f}"/>'.format(n, *N[n]))
    for i, (p, t) in enumerate(P):
        e = {k: t[k] for k in ("highway", "oneway", "lanes", "junction") if k in t}
        s.append('<way id="{}" version="1" visible="true">'.format(i + 1) + "".join('<nd ref="{}"/>'.format(n) for n in p) + "".join("<tag k={} v={}/>".format(quoteattr(k), quoteattr(v)) for k, v in e.items()) + "</way>")
    return "\n".join(s + ["</osm>"])


def main():
    import pyproj
    os.environ["PROJ_LIB"] = os.environ["PROJ_DATA"] = pyproj.datadir.get_data_dir()
    import carla
    from scipy.spatial import cKDTree
    ileri = pyproj.Transformer.from_crs(4326, PROJ, always_xy=True)
    N, W, ad = oku()
    P = kirp(N, W, ileri)
    print("OSM dosyası", ad, "yol parçası", len(P), flush=True)
    xml = osm_xml(N, P)
    a = carla.Osm2OdrSettings(); a.proj_string, a.center_map, a.use_offsets, a.default_lane_width = PROJ, False, False, 3.35
    a.set_osm_way_types(list(YOLLAR))
    x = carla.Osm2Odr.convert(xml, a)
    os.makedirs("outputs/sim", exist_ok=True)
    open(CIKTI + ".osm", "w", encoding="utf-8").write(xml); open(CIKTI + ".xodr", "w", encoding="utf-8").write(x)
    m = carla.Map("maras", x)
    w = np.array([(q.transform.location.x, -q.transform.location.y) for q in m.generate_waypoints(1.0)])
    nokta = []
    for p, _ in P:
        c = np.array([ileri.transform(N[n][1], N[n][0]) for n in p])
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
        t = np.arange(0, s[-1], 5.0)
        nokta.append(np.column_stack([np.interp(t, s, c[:, 0]), np.interp(t, s, c[:, 1])]))
    q = np.vstack(nokta); q = q[np.abs(q).max(1) <= YARI]
    u = cKDTree(w).query(q)[0]
    o = {"yol_parcasi": len(P), "xodr_mb": round(len(x) / 1e6, 2), "serit_noktasi": len(w), "olculen_nokta": len(q), "medyan_m": round(float(np.median(u)), 2), "p95_m": round(float(np.percentile(u, 95)), 2), "en_cok_m": round(float(u.max()), 2)}
    print(json.dumps(o, ensure_ascii=False)); return o


if __name__ == "__main__":
    main()
