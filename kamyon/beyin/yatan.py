"""Tur 5, 3: "yatan insan olabilir". Yoldaki alcak (en cok 0,65 m) ve insan boyunda (en cok 2,2 x 1,3 m) cisimler enkazdan ayri tutulur.

Cismin noktalari birkac taramada 15 cm'lik hucrelerde biriktirilir; boylece seyrek halkalarla bile butun ust yuzu ortaya cikar.
Cevresine HALKA kadar genisletilmis dolu bir bolge konur. Planlayici bu bolgeye 0,3 m'den cok yaklasmaz: bilinen noktalara en az 1,1 m, gercekte (seyreklik payi 0,3 m) en az 0,8 m kalir.
Yalniz lidar noktalarini kullanir; cismin insan olup olmadigini bilmez, insan olabilir diye davranir.
"""
import math
import numpy as np
from scipy.spatial import cKDTree

GOZ, EN_YUKSEK, YUKSEK = 0.15, 0.65, 0.75
BOY, EN, EN_KUCUK = 2.2, 1.3, 0.35
HALKA, GECIS_HIZI, YANI = 0.8, 1.45, 2.6
EN_ALCAK = 0.18      # yatan insan en az 20 cm; kaldirim 12-15 cm (kosede haritadan icerde kalabiliyor: CARLA'da bulundu)
ICERI = 0.35          # alcak engel algisiyla ayni: yolun bu kadar icindeki noktalar sayilir


def dikdortgen(P):
    """Noktalari saran en kucuk alanli dikdortgenin (uzun, kisa) kenari."""
    from shapely.geometry import MultiPoint
    r = MultiPoint(P).minimum_rotated_rectangle
    if r.geom_type != "Polygon":
        return float(r.length), 0.0
    c = np.array(r.exterior.coords)
    a, b = math.dist(c[0], c[1]), math.dist(c[1], c[2])
    return max(a, b), min(a, b)


class Yatan:
    def __init__(self, harita):
        self.h, self.V, self.T = harita, {}, {}                   # V: alcak noktalar, T: yuksek noktalar; hucre -> [sayi, x, y, en yuksek]
        self.halka, self.sekil, self.nokta, self.imza = np.zeros((0, 2)), [], [], None
        self.goruldu = []                                         # simdiye dek "insan olabilir" denen yerler (olay kaydi icin)

    def ekle(self, D, yuk):
        """D: yoldaki noktalar (dunya ekseni); yuk: yerden yukseklikleri (bilinmiyorsa None: bir sey yapilmaz)."""
        if yuk is None or not len(D):
            return
        ic = self.h.disari(D) < -ICERI                             # kaldirimin kendisi ve kenarindaki esya insan sanilmasin
        for (x, y), z, i in zip(D, yuk, ic):
            K = self.V if z <= EN_YUKSEK else self.T if z >= YUKSEK else None
            if K is None or K is self.V and not i:
                continue
            k = (int(math.floor(x / GOZ)), int(math.floor(y / GOZ)))
            q = K.get(k)
            if q is None:
                K[k] = [1, x, y, z]
            else:
                q[0] += 1
                q[3] = max(q[3], z)

    def kaydir(self, d):
        for K in (self.V, self.T):
            L = list(K.values())
            K.clear()
            for q in L:
                q[1] += d[0]
                q[2] += d[1]
                K[(int(math.floor(q[1] / GOZ)), int(math.floor(q[2] / GOZ)))] = q
        if len(self.halka):
            from shapely import affinity
            self.halka = self.halka + d
            self.nokta = [p + d for p in self.nokta]
            self.sekil = [affinity.translate(s, *d) for s in self.sekil]

    def kur(self, engel, alcak):
        """Dogrulanmis engel / alcak engel hucrelerinin cevresindeki alcak kumelerden insan boyunda olanlari secer."""
        A = [(z[1], z[2]) for z in alcak.values() if len(z) == 6]
        C = np.vstack([engel, A]) if len(engel) and A else np.array(A) if A else engel
        imza = (len(C), len(self.V), len(self.T), sum(q[0] >= 2 for q in self.V.values()))
        if imza == self.imza:
            return
        self.imza = imza
        self.nokta, self.sekil = [], []
        N = np.array([(q[1], q[2], q[3]) for q in self.V.values() if q[0] >= 2]).reshape(-1, 3)
        N, Z = N[:, :2], N[:, 2]
        if len(C) and len(N) >= 2:
            from scipy.sparse import coo_matrix
            from scipy.sparse.csgraph import connected_components
            from shapely.geometry import MultiPoint
            t = cKDTree(N)
            q = t.query_pairs(0.5, output_type="ndarray")
            n, L = connected_components(coo_matrix((np.ones(len(q)), (q[:, 0], q[:, 1])), shape=(len(N), len(N))), directed=False)
            T = np.array([(z[1], z[2]) for z in self.T.values() if z[0] >= 2])
            tc, tt = cKDTree(C), cKDTree(T) if len(T) else None
            for i in range(n):
                P = N[L == i]
                if tc.query(P)[0].min() > 0.45 or tt is not None and tt.query(P)[0].min() < 0.6:      # dogrulanmamis ya da yuksek bir seyin (enkaz, ayaktaki insan, arac) parcasi
                    continue
                if np.sort(Z[L == i])[-2:].min() < EN_ALCAK:
                    continue
                a, b = dikdortgen(P)
                if not EN_KUCUK <= a <= BOY or b > EN:
                    continue
                self.nokta.append(P)
                self.sekil.append(MultiPoint(P).convex_hull.buffer(0.02))
        self.halka = self._doldur()

    def _doldur(self):
        """Halkanin icini ve kenarini noktalar: iki halka kenari arasinda bosluk kalmis gibi gorunmesin."""
        import shapely
        L = []
        for s in self.sekil:
            g = s.buffer(HALKA)
            x0, y0, x1, y1 = g.bounds
            X, Y = np.meshgrid(np.arange(x0, x1 + 0.3, 0.3), np.arange(y0, y1 + 0.3, 0.3))
            K = np.c_[X.ravel(), Y.ravel()]
            L.append(K[shapely.contains_xy(g, K[:, 0], K[:, 1])])
            u = np.arange(0, g.exterior.length, 0.2)
            L.append(np.array([g.exterior.interpolate(q).coords[0] for q in u]))
        return np.vstack(L) if L else np.zeros((0, 2))

    def uzaklik(self, xy):
        """Noktalardan 'insan olabilir' cisimlere en az uzaklik (bilinen noktalara)."""
        return cKDTree(np.vstack(self.nokta)).query(xy)[0] if self.nokta else np.full(len(xy), 99.0)
