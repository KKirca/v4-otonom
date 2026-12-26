"""Basit ortamda bir kosu: gercek dunya + algilayicilar + surucu + hakem."""
import copy

import numpy as np
import shapely
from shapely.geometry import Polygon

from sim.arac import KAMYON, Arac, kose
from sim.lidar import LIDAR, Lidar
from sim.referans import Alan
from sim.surucu import Surucu

DT = 0.05


def kos(G, dunya, bas, hedef, poz, tohum=0, sure=600.0, olcu=KAMYON, lidar=LIDAR, gnss=0.3, kayit=False, alan=None, kesitler=(), izlenen=None, **surucu_ayar):
    """-> sonuc sozlugu. kayit=True ise her taramada durum saklanir (cizim ve video icin); kayit="az": lidar noktalari haric (uzun kosu; noktalar dakikada ~450 MB tutar)."""
    # kesitler: girilmemesi gereken dar gecitler (LineString); izlenen: yaninda hiz olculen engeller. Ikisi de yalniz hakem icindir.
    rng = np.random.default_rng(tohum + 77)
    izlenen = izlenen and shapely.STRtree(izlenen)
    arac, L = Arac(*poz, olcu=olcu), Lidar(lidar, tohum)
    alan = alan or Alan(dunya.yol)
    s = Surucu(copy.deepcopy(G), bas, hedef, alan, poz, olcu=olcu, lidar_ileri=lidar.ileri, lidar_yukseklik=lidar.yukseklik, gnss=gnss, **surucu_ayar)
    kayma = rng.normal(0, np.radians(0.05))
    r = {"carpisma": None, "yol_disi": 0.0, "en_az_bosluk": 9.0, "izleme": [], "yanal_ivme": 0.0, "mesafe": 0.0, "konum_hatasi": 0.0, "dar_denendi": False, "engel_yani_hiz": 0.0}
    izler, t, n = [], 0.0, 0
    while t < sure:
        for h in dunya.hareketli:
            h.izle(arac.x, arac.y, arac.yon, t, DT, olcu)
        nokta = L.tara(dunya, arac.x, arac.y, arac.yon, t) if n % 2 == 0 else None
        g = (arac.x + rng.normal(0, gnss), arac.y + rng.normal(0, gnss)) if n % 2 == 0 else None
        v_olcu = arac.v * (1 + rng.normal(0, 0.01)) if abs(arac.v) > 1e-3 else 0.0
        a, d = s.adim(DT, v_olcu, arac.donme + kayma + rng.normal(0, np.radians(0.15)) if abs(arac.v) > 1e-3 else 0.0, g, nokta)
        r["konum_hatasi"] = max(r["konum_hatasi"], float(np.hypot(arac.x - s.konum.z[0], arac.y - s.konum.z[1])))
        arac.adim(DT, a, d)
        t += DT; n += 1
        r["mesafe"] += abs(arac.v) * DT
        r["yanal_ivme"] = max(r["yanal_ivme"], abs(arac.v * arac.donme))
        if n % 2 == 0:
            c = dunya.carpisma(arac.x, arac.y, arac.yon, t, olcu)
            if c:
                r["carpisma"] = {"tur": c, "t": round(t, 1), "x": round(arac.x, 1), "y": round(arac.y, 1), "v": round(arac.v, 2)}
                break
        if n % 4 == 0:
            r["yol_disi"] = max(r["yol_disi"], dunya.yoldan_cikma(arac.x, arac.y, arac.yon, olcu))
            r["en_az_bosluk"] = min(r["en_az_bosluk"], dunya.acik_bosluk(arac.x, arac.y, arac.yon, olcu))
            if len(kesitler) or izlenen:
                govde = Polygon(kose(arac.x, arac.y, arac.yon, olcu))
                r["dar_denendi"] |= any(govde.intersects(q) for q in kesitler)
                if izlenen and len(izlenen.query(govde, predicate="dwithin", distance=1.0)):
                    r["engel_yani_hiz"] = max(r["engel_yani_hiz"], abs(arac.v))
            if s.durum == "SUR" and s.plan is not None:
                r["izleme"].append(abs(s.ref.izdusum(arac.x, arac.y, s.s)[1]))
        if kayit and n % 2 == 1:
            izler.append({"t": t, "x": arac.x, "y": arac.y, "yon": arac.yon, "v": arac.v, "d": arac.direksiyon, "durum": s.durum,
                          "plan": None if s.plan is None or s.durum != "SUR" else np.column_stack([s.plan.x, s.plan.y]), "rota": len(s.rotalar), "bildirim": len(s.bildirimler),
                          "nokta": nokta if kayit is True else None})
        if s.durum in ("VARDI", "CARESIZ") and abs(arac.v) < 0.02:
            break
    h = G.nodes[hedef]
    z = np.array(r.pop("izleme") or [0.0])
    r.update(durum=s.durum, sure=round(t, 1), hedefe=round(float(np.hypot(arac.x - h["x"], arac.y - h["y"])), 1), bildirimler=s.bildirimler, olaylar=s.olaylar,
             izleme_ort=float(z.mean()), izleme_maks=float(z.max()), manevra=getattr(s, "manevra_sayisi", 0))
    r["vardi"] = s.durum == "VARDI" and r["hedefe"] < 9.0 and not r["carpisma"]
    if kayit:
        r["kayit"], r["rotalar"], r["surucu"] = izler, s.rotalar, s
    return r


def bas_poz(G, yol, ileri=3.0):
    """Ilk kenarin basinda, yol yonunde."""
    from sim.rota import rota_cizgisi
    from shapely.geometry import LineString
    c = LineString(rota_cizgisi(G, yol)[0])
    a, b = c.interpolate(ileri).coords[0], c.interpolate(ileri + 2).coords[0]
    return a[0], a[1], float(np.arctan2(b[1] - a[1], b[0] - a[0]))
