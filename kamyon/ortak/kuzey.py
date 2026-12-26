"""Kuzey'in surucusu (veri/kuzey/sim/surucu.py, DEGISTIRILMEDEN) ortak cekirdege baglanir. ortam/kuzey ile calisir."""
import networkx as nx
from shapely import wkt


def graf(sn):
    G = nx.MultiDiGraph(crs="EPSG:32637")
    for n, (x, y) in sn["G"]["nodes"].items():
        G.add_node(int(n), x=x, y=y)
    for u, v, w, g in sn["G"]["edges"]:
        g = wkt.loads(g)
        G.add_edge(u, v, geometry=g, length=g.length, highway="residential", width=str(w))
    return G


class Kuzey:
    def __init__(self, sn, poz):
        from sim.arac import Olcu
        from sim.referans import Alan
        from sim.surucu import Surucu
        o = Olcu()                               # onun olculeri zaten ortak kamyon: 8,0 x 2,5, dingil 4,5, arka 2,1, 40 derece
        assert (o.boy, o.en, o.dingil, o.arka) == (8.0, 2.5, 4.5, 2.1)
        self.s = Surucu(graf(sn), sn["bas"], sn["hedef"], Alan(sn["yol_alani"]), poz, olcu=o, yol=sn.get("yol"), gnss=0.3)
        self.ilk = self.s.durum

    def adim(self, t, dt, gnss, hiz, donme, yon, lidar):
        a, d = self.s.adim(dt, hiz, donme, gnss, lidar)
        return float(a), float(d)

    @property
    def durum(self):
        return {"VARDI": "VARDI", "CARESIZ": "YOL_YOK"}.get(self.s.durum)

    @property
    def bildirim(self):
        return [(b["x"], b["y"]) for b in self.s.bildirimler]

    @property
    def manevra(self):
        return getattr(self.s, "manevra_sayisi", 0)

    def ozet(self):
        return self.s.durum

    def olay_metni(self):
        return " ".join("%s@%.0f" % (o["olay"], o["t"]) for o in self.s.olaylar)[-400:]
