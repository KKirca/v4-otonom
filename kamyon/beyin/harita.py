"""Serit haritasi (OpenDRIVE): serit parcalari grafi, karsi serit, yol yuzeyine uzaklik. Simulator gerekmez.

Eksen: x dogu, y kuzey. CARLA'da y ters oldugundan burada y = -carla_y, aci = -carla_aci.
"""
import hashlib
import math
import os
import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree

IZGARA = 0.25        # yol yuzeyi izgarasi (m)
KOSE_DOLGU = 3.0     # kavsak koselerindeki yuvarlatma (m); bkz. KARARLAR.md
KOSE_UST = 8.0       # gercek kaldirim kosesi en cok bu kadar yuvarlak olabilir (CARLA'da 5-7 m olculdu); yalniz konum duzeltmede kullanilir


def _npz_yaz(yol, **k):
    """Once gecici dosyaya, sonra yerine: ayni anda baslayan surecler yarim dosya okumasin."""
    g = "%s.%d.npz" % (yol, os.getpid())
    np.savez_compressed(g, **k)
    os.replace(g, yol)


class Parca:
    """Bir serit parcasi: yolun bir bolumundeki tek serit, gidis yonunde."""
    __slots__ = ("no", "anahtar", "xy", "aci", "gen", "kavsak", "uz", "s", "sonra", "once")

    def __init__(self, no, anahtar, xy, gen, kavsak):
        self.no, self.anahtar, self.gen, self.kavsak = no, anahtar, gen, kavsak
        self.koy(xy)
        self.sonra, self.once = [], []

    def koy(self, xy):
        d = np.hypot(*np.diff(xy, axis=0).T)
        xy = xy[np.r_[True, d > 1e-3]]
        self.xy = xy
        t = np.gradient(xy, axis=0) if len(xy) > 1 else np.array([[1.0, 0.0]])
        self.aci = np.arctan2(t[:, 1], t[:, 0])
        self.s = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
        self.uz = float(self.s[-1])


class Harita:
    def __init__(self, xodr, ad="harita", izdusum=None, adim=1.0, onbellek="veri/harita"):
        import carla
        self.ad, self.xodr, self.izdusum = ad, xodr, izdusum
        m = carla.Map(ad, xodr)
        self.parcalar, bul = [], {}
        anahtar = lambda w: (w.road_id, w.section_id, w.lane_id)
        topo = m.get_topology()
        for bas, _ in topo:
            k = anahtar(bas)
            if k in bul:
                continue
            w = [bas] + list(bas.next_until_lane_end(adim))
            w = [q for q in w if anahtar(q) == k]
            xy = np.array([(q.transform.location.x, -q.transform.location.y) for q in w])
            bul[k] = len(self.parcalar)
            self.parcalar.append(Parca(len(self.parcalar), k, xy, float(np.median([q.lane_width for q in w])), bas.is_junction))
        for bas, son in topo:
            a, b = bul[anahtar(bas)], bul.get(anahtar(son))
            if b is not None and b != a and b not in self.parcalar[a].sonra:
                self.parcalar[a].sonra.append(b)
                self.parcalar[b].once.append(a)
        for p in self.parcalar:                      # parcanin sonunu sonrakinin basina bagla (aralik kalmasin)
            if p.sonra:
                q = self.parcalar[p.sonra[0]].xy[0]
                if 1e-3 < math.dist(p.xy[-1], q) < 2.5 * adim:
                    p.koy(np.vstack([p.xy, q]))
        self._agac()
        self._klasor, self._ust, self._alt = onbellek, None, None
        self._yuzey(onbellek)

    # ---- nokta arama ----
    def _agac(self):
        self.N = np.vstack([p.xy for p in self.parcalar])
        self.Naci = np.concatenate([p.aci for p in self.parcalar])
        self.Np = np.concatenate([np.full(len(p.xy), p.no) for p in self.parcalar])
        self.Ni = np.concatenate([np.arange(len(p.xy)) for p in self.parcalar])
        self.Nk = np.concatenate([np.full(len(p.xy), p.kavsak) for p in self.parcalar])
        self.agac = cKDTree(self.N)

    def bul(self, x, y, aci=None, yari=6.0, kavsak=True, yon=0.7):
        """En yakin serit noktasi: (parca no, sira) ya da None. aci verilirse yalniz ayni yondeki seritler."""
        ix = np.array(self.agac.query_ball_point((x, y), yari), dtype=int)
        if len(ix) and aci is not None:
            ix = ix[np.cos(self.Naci[ix] - aci) > yon]
        if len(ix) and not kavsak:
            ix = ix[~self.Nk[ix]]
        if not len(ix):
            return None
        i = ix[np.argmin(np.hypot(*(self.N[ix] - (x, y)).T))]
        return int(self.Np[i]), int(self.Ni[i])

    def karsi_serit(self, x, y, aci, yari=5.0):
        """Karsi yon seridi (parca, sira) ya da None. Geometrik: OSM haritasinda karsi serit ayri yoldur, get_left_lane vermez."""
        ix = np.array(self.agac.query_ball_point((x, y), yari), dtype=int)
        if len(ix):
            ix = ix[np.cos(self.Naci[ix] - aci) < -0.95]
        if not len(ix):
            return None
        i = ix[np.argmin(np.hypot(*(self.N[ix] - (x, y)).T))]
        return int(self.Np[i]), int(self.Ni[i])

    # ---- yol yuzeyi ----
    def yol_poligonu(self, dolgu=KOSE_DOLGU):
        from shapely.geometry import LineString
        from shapely.ops import unary_union
        P = [LineString(p.xy).buffer(p.gen / 2, cap_style=2) for p in self.parcalar if len(p.xy) > 1]
        P += [LineString(p.xy).buffer(p.gen / 2 - 0.05, cap_style=1) for p in self.parcalar if len(p.xy) > 1 and p.kavsak]
        return unary_union(P).buffer(dolgu).buffer(-dolgu)

    def _yuzey(self, klasor):
        h = hashlib.sha1((self.xodr + "%s %s v2" % (IZGARA, KOSE_DOLGU)).encode()).hexdigest()[:16]
        yol = os.path.join(klasor, "yuzey_%s.npz" % h) if klasor else None
        if yol and os.path.exists(yol):
            z = np.load(yol)
            self.sdf, self.kok = z["sdf"], z["kok"]
        else:
            from rasterio.features import rasterize
            from rasterio.transform import from_origin
            g = self.yol_poligonu()
            pay = 15.0
            x0, y0, x1, y1 = g.bounds
            x0, y0, x1, y1 = x0 - pay, y0 - pay, x1 + pay, y1 + pay
            w, h_ = int((x1 - x0) / IZGARA) + 1, int((y1 - y0) / IZGARA) + 1
            r = rasterize([(g, 1)], out_shape=(h_, w), transform=from_origin(x0, y1, IZGARA, IZGARA), dtype="uint8")[::-1]
            kok_y = y1 - h_ * IZGARA
            d = distance_transform_edt(r == 0) - distance_transform_edt(r == 1)
            self.sdf = ((d - 0.5 * np.sign(d)) * IZGARA).astype("float32")
            self.kok = np.array([x0 + IZGARA / 2, kok_y + IZGARA / 2])
            if yol:
                os.makedirs(klasor, exist_ok=True)
                _npz_yaz(yol, sdf=self.sdf, kok=self.kok)
        self.gy, self.gx = np.gradient(self.sdf, IZGARA)

    def _kose_yap(self, dolgu):
        """Kavsak koseleri 'dolgu' m ile yuvarlatilmis yolun uzaklik alani (ayni izgara). 0: koseler sivri."""
        h = hashlib.sha1((self.xodr + "%s %s kose v2" % (IZGARA, dolgu)).encode()).hexdigest()[:16]
        yol = os.path.join(self._klasor, "yuzey_%s.npz" % h) if self._klasor else None
        if yol and os.path.exists(yol):
            u = np.load(yol)["sdf"]
        else:
            from rasterio.features import rasterize
            from rasterio.transform import from_origin
            g = self.yol_poligonu(dolgu)
            h_, w = self.sdf.shape
            x0, y1 = self.kok[0] - IZGARA / 2, self.kok[1] - IZGARA / 2 + h_ * IZGARA
            r = rasterize([(g, 1)], out_shape=(h_, w), transform=from_origin(x0, y1, IZGARA, IZGARA), dtype="uint8")[::-1]
            d = distance_transform_edt(r == 0) - distance_transform_edt(r == 1)
            u = ((d - 0.5 * np.sign(d)) * IZGARA).astype("float32")
            u = np.minimum(u, self.sdf) if dolgu > KOSE_DOLGU else np.maximum(u, self.sdf)
            if yol:
                _npz_yaz(yol, sdf=u)
        gy, gx = np.gradient(u, IZGARA)
        return u, gx, gy

    def disari_ust(self, xy, turev=False):
        """disari() gibi, ama kavsak koseleri en genis yuvarlatmayla. Duz yolda ucu de ayni."""
        if self._ust is None:
            self._ust = self._kose_yap(KOSE_UST)
        return self.disari(xy, turev, self._ust)

    def disari_alt(self, xy, turev=False):
        """disari() gibi, ama kavsak koseleri sivri."""
        if self._alt is None:
            self._alt = self._kose_yap(0.0)
        return self.disari(xy, turev, self._alt)

    def disari(self, xy, turev=False, alan=None):
        """Yol kenarina isaretli uzaklik (m): icerde eksi, disarda arti. turev: (deger, d/dx, d/dy)."""
        q = (np.asarray(xy, float) - self.kok) / IZGARA
        h, w = self.sdf.shape
        ux = np.clip(q[..., 0], 0, w - 1.001)
        uy = np.clip(q[..., 1], 0, h - 1.001)
        i, j = uy.astype(int), ux.astype(int)
        fy, fx = uy - i, ux - j
        al = lambda A: (A[i, j] * (1 - fy) * (1 - fx) + A[i, j + 1] * (1 - fy) * fx + A[i + 1, j] * fy * (1 - fx) + A[i + 1, j + 1] * fy * fx)
        A = alan or (self.sdf, self.gx, self.gy)
        return (al(A[0]), al(A[1]), al(A[2])) if turev else al(A[0])

    def enlem_boylam(self, x, y):
        if self.izdusum is None:
            return None
        from pyproj import Transformer
        if not hasattr(self, "_tr"):
            self._tr = Transformer.from_crs(self.izdusum, 4326, always_xy=True)
        lo, la = self._tr.transform(x, y)
        return float(la), float(lo)
