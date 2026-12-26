"""Basit ortamin gercegi: gidilebilir yol alani, duran ve hareketli engeller. Surucu bu siniftan YALNIZ lidar noktasi alir;
carpisma ve yoldan cikma denetimini hakem (sim/kosu.py) yapar."""
from dataclasses import dataclass, field

import numpy as np
import shapely
from shapely.geometry import MultiPolygon, Polygon
from shapely.geometry.polygon import orient

from sim.arac import KAMYON, kose, tekerler


@dataclass
class Engel:
    sekil: Polygon
    yukseklik: float
    tur: str = "enkaz"             # enkaz | bina | arac | insan (yalniz kayit ve cizim icin; surucuye verilmez)


@dataclass
class Hareketli:
    """Yari capi r olan silindir; izler: [(t, x, y), ...] arasi dogrusal, disinda en yakin uc.

    tetik: verilirse saat, kamyon ilk noktaya bu kadar metre yaklasinca islemeye baslar (karsilasma kesin olsun diye)."""
    izler: list
    r: float = 0.35
    yukseklik: float = 1.7
    tur: str = "insan"
    tetik: float = None
    t0: float = 0.0

    def __post_init__(self):
        if self.tetik is not None:
            self.t0 = np.inf

    def izle(self, x, y, yon, t, dt, o=KAMYON):
        """Her adimda cagrilir. Tetigi ve "kamyonun govdesine yurumez, durup bekler" davranisini isletir."""
        on = (x + o.on * np.cos(yon), y + o.on * np.sin(yon))
        if self.t0 == np.inf:
            if np.hypot(on[0] - self.izler[0][1], on[1] - self.izler[0][2]) < self.tetik:
                self.t0 = t
            return
        p, q = np.array(self.yer(t)), np.array(self.yer(t + 0.8))
        if np.hypot(*(q - p)) > 0.05 and Polygon(kose(x, y, yon, o)).distance(shapely.LineString([p, q])) < self.r + 0.3:
            self.t0 += dt

    def yer(self, t):
        a = np.asarray(self.izler, float)
        t = max(t - self.t0, a[0, 0]) if np.isfinite(self.t0) else a[0, 0]
        return np.interp(t, a[:, 0], a[:, 1]), np.interp(t, a[:, 0], a[:, 2])

    def sekil(self, t):
        return shapely.Point(self.yer(t)).buffer(self.r, 3)


def _parcalar(p):
    return list(p.geoms) if isinstance(p, MultiPolygon) else [p]


def kenarlar(sekil, yukseklik, no=0):
    """Saat yonunun tersine kenarlar: (n, 6) x1, y1, x2, y2, yukseklik, engel sirasi (yalniz isin hesabi icin)."""
    out = []
    for p in _parcalar(sekil):
        p = orient(p)
        for h in [p.exterior, *p.interiors]:
            c = np.asarray(h.coords)[:, :2]
            out.append(np.column_stack([c[:-1], c[1:], np.full(len(c) - 1, yukseklik), np.full(len(c) - 1, no)]))
    return np.vstack(out) if out else np.zeros((0, 6))


@dataclass
class Dunya:
    yol: object                    # gidilebilir alan (Multi)Polygon
    engeller: list = field(default_factory=list)
    hareketli: list = field(default_factory=list)

    def __post_init__(self):
        self._agac = shapely.STRtree([e.sekil for e in self.engeller])
        k = [kenarlar(e.sekil, e.yukseklik, i) for i, e in enumerate(self.engeller)]
        self._k = np.vstack(k) if k else np.zeros((0, 6))
        self._orta = (self._k[:, :2] + self._k[:, 2:4]) / 2
        self._yari = np.hypot(*(self._k[:, 2:4] - self._k[:, :2]).T) / 2
        self._sira = np.argsort(self._orta[:, 0], kind="stable")
        self._sx, self._enuzun = self._orta[self._sira, 0], float(self._yari.max(initial=0.0))
        shapely.prepare(self.yol)

    def yakin_kenarlar(self, x, y, menzil, t):
        r = menzil + self._enuzun                          # once x seridi, sonra tam uzaklik
        q = np.sort(self._sira[slice(*np.searchsorted(self._sx, [x - r, x + r]))])
        m = q[np.hypot(self._orta[q, 0] - x, self._orta[q, 1] - y) < menzil + self._yari[q]]
        k = [self._k[m]] + [kenarlar(h.sekil(t), h.yukseklik, len(self.engeller) + i) for i, h in enumerate(self.hareketli)]
        return np.vstack(k)

    def carpisma(self, x, y, yon, t, o=KAMYON):
        """Kamyonun degdigi ilk engelin turu; yoksa None. 0,2 m'den alcak molozun ustunden gecilir."""
        p = Polygon(kose(x, y, yon, o))
        for i in self._agac.query(p, predicate="intersects"):
            if self.engeller[i].yukseklik >= 0.2:
                return self.engeller[i].tur
        for h in self.hareketli:
            if p.intersects(h.sekil(t)):
                return h.tur
        return None

    def acik_bosluk(self, x, y, yon, o=KAMYON):
        """Kamyon ile en yakin engel arasi (m)."""
        p = Polygon(kose(x, y, yon, o))
        yakin = self._agac.query(p.buffer(6.0))
        return min((self.engeller[i].sekil.distance(p) for i in yakin if self.engeller[i].yukseklik >= 0.2), default=6.0)

    def yoldan_cikma(self, x, y, yon, o=KAMYON):
        """Yol alaninin disina en cok cikan tekerin mesafesi (m); hepsi icerideyse 0."""
        n = shapely.points(tekerler(x, y, yon, o))
        return float(np.max(shapely.distance(self.yol, n)))
