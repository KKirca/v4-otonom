"""Algi: ham lidar noktasindan zemin / engel ayrimi ve engel haritasi. Etiket kullanmaz."""
import cv2
import numpy as np

from sim.arac import KAMYON

ACI_N, HALKA_M, MENZIL = 360, 0.5, 50.0
TAHMIN_S, IZ_YARI = 3.0, 0.55               # hareketlinin onumuzdeki 3 s'de gececegi serit de dolu sayilir
HAREKET_TARAMA = 10
DAR_DUZELTME = -0.05            # m; gecit esigini kaydirir (gelistirme tohumlarindaki gecit egrisiyle ayarlanir)

IKI_HUCRE = (np.add.outer(np.arange(-2, 3) ** 2, np.arange(-2, 3) ** 2) <= 4).astype(np.uint8)


def uzaklik_donusumu(dolu, h):
    """Her hucrenin en yakin dolu hucreye uzakligi (m); dolu yoksa 30."""
    if not dolu.any():
        return np.full(dolu.shape, 30.0, np.float32)
    return np.minimum(cv2.distanceTransform((~dolu).astype(np.uint8), cv2.DIST_L2, cv2.DIST_MASK_PRECISE) * h, 30.0)


def ara_deger(harita, satir, sutun):
    """Iki dogrusal ara deger; satir ve sutun hucre birimiyle (kenar disinda en yakin hucre)."""
    s = np.shape(satir)
    a, b = np.asarray(satir, np.float32), np.asarray(sutun, np.float32)
    if a.ndim < 2:
        a, b = a.reshape(1, -1), b.reshape(1, -1)
    elif a.ndim > 2:
        a, b = a.reshape(a.shape[0], -1), b.reshape(a.shape[0], -1)
    return cv2.remap(harita, b, a, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(s)


def zemin_ayir(p, alt=0.25, ust=3.8, egim=0.12, basamak=0.12):
    """Isinsal yuruyus: her derecede icten disa gidilir, zemin yuksekligi en cok `egim` kadar degisebilir.

    -> (engel noktasi maskesi, zemin noktasi maskesi)."""
    r = np.hypot(p[:, 0], p[:, 1])
    a = ((np.arctan2(p[:, 1], p[:, 0]) + np.pi) / (2 * np.pi) * ACI_N).astype(int) % ACI_N
    n = int(MENZIL / HALKA_M)
    h = np.minimum((r / HALKA_M).astype(int), n - 1)
    dip = np.full((ACI_N, n), np.inf)
    np.minimum.at(dip, (a, h), p[:, 2])
    zemin = np.zeros((ACI_N, n))
    son, bosluk = np.zeros(ACI_N), np.zeros(ACI_N)
    for k in range(n):
        bosluk += HALKA_M
        d = dip[:, k]
        uygun = np.isfinite(d) & (np.abs(d - son) <= basamak + egim * bosluk)
        son = np.where(uygun, d, son)
        bosluk = np.where(uygun, 0.0, bosluk)
        zemin[:, k] = son
    y = p[:, 2] - zemin[a, h]
    icerde = r < MENZIL
    return icerde & (y > alt) & (y < ust), icerde & (np.abs(y) <= 0.12)


class EngelHaritasi:
    """Kamyonla kayan, dunyaya sabit izgara. Hucre degeri: engel kaniti (log-olasilik gibi toplanir)."""

    def __init__(self, boy_m=90.0, h=0.2, lidar_ileri=4.4, lidar_yukseklik=3.0, olcu=KAMYON):
        self.h, self.n, self.o = h, int(boy_m / h), olcu
        self.L = np.zeros((self.n, self.n), np.float32)
        self.i0 = self.j0 = None       # sol alt hucrenin dunya izgarasindaki sirasi
        self.li, self.ly = lidar_ileri, lidar_yukseklik
        self.hareket = np.zeros((self.n, self.n), np.int8)   # kac tarama daha hareketli sayilacak
        self.izler = []                # hareketliler: {"p": konum, "v": hiz, "n": kac kez goruldu, "yas": son gorulmeden beri tarama}
        self._uzak = self._yolici = None
        self.alan, self.poz = None, None   # olcu.gecit > 0 ise surucu yol alanini verir (haritadan bilinir)

    def _kaydir(self, x, y):
        i, j = int(np.floor(x / self.h)) - self.n // 2, int(np.floor(y / self.h)) - self.n // 2
        if self.i0 is None:
            self.i0, self.j0 = i, j
            return
        di, dj = i - self.i0, j - self.j0
        if max(abs(di), abs(dj)) < 25:   # 5 m'de bir kaydirilir
            return
        yeni, yeni_h = np.zeros_like(self.L), np.zeros_like(self.hareket)
        if max(abs(di), abs(dj)) < self.n:
            a, b = slice(max(di, 0), self.n + min(di, 0)), slice(max(dj, 0), self.n + min(dj, 0))
            c, d = slice(max(-di, 0), self.n + min(-di, 0)), slice(max(-dj, 0), self.n + min(-dj, 0))
            yeni[c, d], yeni_h[c, d] = self.L[a, b], self.hareket[a, b]
        self.L, self.hareket, self.i0, self.j0 = yeni, yeni_h, i, j

    def hucre(self, x, y):
        return np.floor(np.asarray(x) / self.h).astype(int) - self.i0, np.floor(np.asarray(y) / self.h).astype(int) - self.j0

    def _isaret(self, xy):
        i, j = self.hucre(xy[:, 0], xy[:, 1])
        m = (i >= 0) & (j >= 0) & (i < self.n) & (j < self.n)
        d = np.zeros((self.n, self.n), bool)
        d[i[m], j[m]] = True
        return d

    def guncelle(self, p, x, y, yon):
        """p: arac eksenindeki lidar noktalari; (x, y, yon): kestirilen konum. Birden cok lidarda p = (noktalar, her noktanin lidarinin (x, y) yeri)."""
        p, kaynak = p if isinstance(p, tuple) else (p, np.broadcast_to([self.li, 0.0], (len(p), 2)))
        self._kaydir(x, y)
        self.poz = (x, y, yon)
        o = self.o
        m = ~((p[:, 0] > -o.arka - 0.3) & (p[:, 0] < o.on + 0.3) & (np.abs(p[:, 1]) < o.en / 2 + 0.3))   # kendi govdesi
        p, kaynak = p[m], kaynak[m]
        engel, zemin = zemin_ayir(p)
        c, s = np.cos(yon), np.sin(yon)
        R = np.array([[c, s], [-s, c]])
        dolu = self._isaret(p[engel, :2] @ R + [x, y])
        # Zemine degen isin, yere inmeden hemen onceki 0-25 cm yukseklikte bostan gecmistir: oradaki hucreler temizlenir.
        g = p[zemin]
        kaynak = kaynak[zemin]
        oran = np.clip((1 - np.array([0.0, 0.08, 0.16, 0.25]) / self.ly), 0, 1)
        bos = np.vstack([kaynak + (g[:, :2] - kaynak) * q for q in oran]) if len(g) else np.zeros((0, 2))
        bos = self._isaret(bos @ R + [x, y])
        # Bos oldugu bilinen yerde beliren engel hareketlidir: izlenir, onune tahmin seridi konur.
        yeni = dolu & (self.L <= -0.7)
        if yeni.any():
            duran = (self.L > 1.0) & (self.hareket == 0)      # hareketlinin kendi izi duran engel sayilmaz
            if duran.any():
                yeni &= cv2.dilate(duran.astype(np.uint8), IKI_HUCRE) == 0      # iki hucreden yakin duran engel yok
        self.hareket = np.where(yeni, HAREKET_TARAMA, np.maximum(self.hareket - 1, 0)).astype(np.int8)
        self._izle(dolu)
        self.L[dolu] += 0.8
        self.L[bos & ~dolu] -= 0.35
        np.clip(self.L, -1.5, 4.0, out=self.L)
        self._uzak = self._yolici = None

    def _izle(self, dolu, dt=0.1):
        """Bos yerde beliren hucre kumelerini taramadan taramaya esler, hizlarini kestirir (sabit hiz)."""
        for z in self.izler:
            z["yas"] += 1
        self.izler = [z for z in self.izler if z["yas"] <= 4]
        m = (self.hareket >= HAREKET_TARAMA - 2) & dolu
        if not m.any():
            return
        n, no = cv2.connectedComponents(cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)))
        I, J = np.nonzero(m)
        etiket = no[I, J]
        for q in range(1, n):
            i, j = I[etiket == q], J[etiket == q]
            p = np.array([(i.mean() + self.i0 + 0.5) * self.h, (j.mean() + self.j0 + 0.5) * self.h])
            en = min((z for z in self.izler if z["yas"] > 0), key=lambda z: np.hypot(*(z["p"] + z["v"] * dt * z["yas"] - p)), default=None)
            if en is not None and np.hypot(*(en["p"] + en["v"] * dt * en["yas"] - p)) < 0.8:
                sure = dt * en["yas"]
                en["v"] = 0.7 * en["v"] + 0.3 * (p - en["p"]) / sure
                en["p"], en["n"], en["yas"] = p, en["n"] + 1, 0
            else:
                self.izler.append({"p": p, "v": np.zeros(2), "n": 1, "yas": 0})

    def _tahmin_maskesi(self):
        m = np.zeros((self.n, self.n), np.uint8)
        for z in self.izler:
            w = float(np.hypot(*z["v"]))
            if z["n"] >= 3 and 0.35 < w < 5.0:
                a, b = z["p"], z["p"] + z["v"] * TAHMIN_S
                u = [(int(q[1] / self.h - self.j0), int(q[0] / self.h - self.i0)) for q in (a, b)]
                cv2.line(m, u[0], u[1], 1, max(1, int(2 * IZ_YARI / self.h)))
        return m > 0

    @property
    def dolu(self):
        """Iki taramada gorulen hucre engeldir. Tek basina kalan hucre (toz) sayilmaz."""
        d = self.L > 1.0
        k = np.zeros_like(self.L, np.int8)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                if a or b:
                    k[1:-1, 1:-1] += d[1 + a:self.n - 1 + a, 1 + b:self.n - 1 + b]
        return d & ((k > 0) | (self.L > 3.0))

    def uzaklik(self):
        """Her hucrenin en yakin engele uzakligi (m, hucre kenarina gore)."""
        if self._uzak is None:
            d = self.dolu
            if self.o.gecit and self.alan is not None:
                d = d | self._dar_yerler(d)
            u = uzaklik_donusumu(d, self.h) - self.h / 2
            m = self._tahmin_maskesi()
            if m.any():
                u = np.minimum(u, uzaklik_donusumu(m, self.h) - self.h / 2)
            self._uzak = u.astype(np.float32)
        return self._uzak

    def _yolda(self):
        """Hucre merkezlerinin yol kenarina uzakligi (iceride +)."""
        k = np.arange(self.n) + 0.5
        return self.alan.oku(*np.meshgrid((k + self.i0) * self.h, (k + self.j0) * self.h, indexing="ij"))

    def _dar_yerler(self, dolu):
        """`gecit` capinda bir dairenin sigmadigi yol parcasi (engel-engel ya da engel-yol kenari arasi) dolu sayilir.

        Bos alanin morfolojik acilimi: daire sigan yerlerin birlesimi. Yalniz yoldaki engelin yakini; kamyonun simdi durdugu yer haric."""
        yol = self._yolda()
        engel = dolu & (yol > 0.1)
        bos = np.zeros_like(dolu)
        if not engel.any():
            return bos
        r = self.o.gecit / 2 - DAR_DUZELTME
        merkez = uzaklik_donusumu(dolu | (yol < 0), self.h) - self.h / 2 >= r
        sigan = uzaklik_donusumu(merkez, self.h) <= r + 0.5 * self.h if merkez.any() else bos
        dar = ~dolu & (yol > 0) & ~sigan & (uzaklik_donusumu(engel, self.h) < self.o.gecit)
        x, y, yon = self.poz
        i, j = np.nonzero(dar)
        dx, dy = (i + self.i0 + 0.5) * self.h - x, (j + self.j0 + 0.5) * self.h - y
        a, b = np.cos(yon) * dx + np.sin(yon) * dy, -np.sin(yon) * dx + np.cos(yon) * dy
        kendi = (a > -self.o.arka - 1.0) & (a < self.o.on + 1.0) & (np.abs(b) < self.o.en / 2 + 0.6)
        dar[i[kendi], j[kendi]] = False
        return dar

    def yoldaki_engel(self, x, y):
        """Yol alaninin icindeki en yakin engele uzaklik (yavaslama karari; yol disindaki bina sayilmaz)."""
        if self._yolici is None:
            self._yolici = (uzaklik_donusumu(self.dolu & (self._yolda() > 0.1), self.h) - self.h / 2).astype(np.float32)
        return ara_deger(self._yolici, np.asarray(x) / self.h - self.i0 - 0.5, np.asarray(y) / self.h - self.j0 - 0.5)

    def uzaklik_oku(self, x, y):
        return ara_deger(self.uzaklik(), np.asarray(x) / self.h - self.i0 - 0.5, np.asarray(y) / self.h - self.j0 - 0.5)
