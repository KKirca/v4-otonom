"""Surus: saf takip (pure pursuit) + hiz kontrolu. Ileri ve geri ayni formul (arka dingil baz).

Yontem AESK pure_pursuit_ros2'deki gibi (ileri bak = 4 + 0,4 x hiz); kod bagimsiz yazildi. Kulubun dingili 1,3 m, burada kamyonunki kullanilir.
"""
import math
import numpy as np
from beyin.arayuz import Komut


class Surucu:
    def __init__(self, arac, ileri_bak=4.0, ileri_kat=0.4, gecikme=0.2, kp=0.9, ki=0.25, fren_kat=0.35, once_dir=False, uzamsal=False, acil_fren=False, gecikme_tek=False):
        self.arac, self.lb, self.lk, self.gecikme = arac, ileri_bak, ileri_kat, gecikme
        self.kp, self.ki, self.fren_kat = kp, ki, fren_kat
        self.topla, self.son_dir, self.i, self.yol = 0.0, 0.0, 0, None
        self.uzamsal, self.teker, self.acil_fren = uzamsal, 0.0, acil_fren      # acil_fren: insan/arac icin 'dur' denince tam fren (tur 4)
        self.v_ust = None                # tur 5: tedbir hizi (dogrulanmamis nokta, yatan insan, kapali gorus)
        self.on_oku = 0.0 if gecikme_tek else 0.15      # tur 5, 6: ongoru zaten 0,2 sn ileriye bakiyor; egriligi ayrica ileriden okumak gecikmeyi iki kez sayar
        self.v_ek = None                 # hareketli nesne icin hiz siniri (Asama 16)
        self.once_dir, self.dir_t, self.dir_k = once_dir, None, 0.0      # once_dir: dururken direksiyon donene kadar kalkma

    def yol_ver(self, yol, hiz, geri=False):
        self.yol, self.hiz, self.geri, self.i, self.topla = yol, hiz, geri, 0, 0.0

    def ilerle(self, x, y):
        """Yoldaki en yakin nokta (yalniz ileri dogru)."""
        j = min(len(self.yol.xy), self.i + 40)
        d = np.hypot(*(self.yol.xy[self.i:j] - (x, y)).T)
        self.i += int(d.argmin())
        return self.i, float(d.min())

    def _kavis(self, x, y, a, j, ld):
        """Saf takip: (x,y,a) pozundan, yolun j noktasindan ld ilerideki hedefe giden yayin egriligi."""
        Y = self.yol
        s = Y.s[j] + ld
        if s <= Y.s[-1]:
            k = int(np.searchsorted(Y.s, s))
            u = (s - Y.s[k - 1]) / max(Y.s[k] - Y.s[k - 1], 1e-9) if k else 0.0
            h = Y.xy[k - 1] + u * (Y.xy[k] - Y.xy[k - 1]) if k else Y.xy[0]
        else:                                                # yolun sonunda: son yonde uzat
            f = Y.aci[-1] + (math.pi if self.geri else 0.0)
            h = Y.xy[-1] + (s - Y.s[-1]) * np.array([math.cos(f), math.sin(f)])
        dx, dy = h[0] - x, h[1] - y
        return 2 * (-dx * math.sin(a) + dy * math.cos(a)) / max(dx * dx + dy * dy, 1.0)

    def _uzamsal(self, g, yon, l=3.2, zeta=1.0):
        """Tur 3 C2. KAYNAK: Kuzey'in sim/kontrol.py `uzamsal` (041598a). Hata zamana gore degil gidilen yola gore soner: e'' + (2 zeta/l) e' + e/l^2 = 0.
        Komut gecikmesi kadar sonraki poz, tekerin TAHMINI acisiyla ongorulur (son komutla degil)."""
        L, t = self.arac.dingil, 0.25
        self.teker += float(np.clip((self.son_dir - self.teker) * (1 - math.exp(-0.05 / 0.25)), -0.026, 0.026))
        w = g.hiz * math.tan(self.teker) / L
        o = g.aci + w * t / 2
        x, y, a = g.x + g.hiz * t * math.cos(o), g.y + g.hiz * t * math.sin(o), g.aci + w * t
        Y, i = self.yol, self.i
        j = min(len(Y.xy) - 1, max(0, i - 3) + int(np.argmin(np.hypot(*(Y.xy[max(0, i - 3):i + 30] - (x, y)).T))))
        c, s = math.cos(Y.aci[j]), math.sin(Y.aci[j])
        e = float(np.clip(-s * (x - Y.xy[j, 0]) + c * (y - Y.xy[j, 1]), -1.5, 1.5))
        th = float(np.clip(math.remainder(a - Y.aci[j], 2 * math.pi), -0.6, 0.6))
        k = float(Y.kappa[j])
        return k * math.cos(th) / max(1 - k * e, 0.4) - yon * (2 * zeta / l) * math.sin(th) - e / l ** 2

    def komut(self, g, v_sinir=None):
        yon = -1.0 if self.geri else 1.0
        # komut 0,2 sn sonra etkili olur: o andaki yeri tahmin et
        t = self.gecikme
        w = g.hiz * math.tan(self.son_dir) / self.arac.dingil
        x, y, a = g.x + g.hiz * t * math.cos(g.aci + w * t / 2), g.y + g.hiz * t * math.sin(g.aci + w * t / 2), g.aci + w * t
        self.ilerle(g.x, g.y)
        i = self.i
        Y = self.yol
        j = min(len(Y.xy) - 1, i + int(np.argmin(np.hypot(*(Y.xy[i:i + 30] - (x, y)).T))))
        ld = self.lb + self.lk * abs(g.hiz)
        kap = self._kavis(x, y, a, j, ld)
        # saf takip virajda iceri keser: yolun tam ustunde olsaydik ayni formul ne verirdi, farki yolun kendi egriligine ekle
        ref = self._kavis(Y.xy[j, 0], Y.xy[j, 1], Y.aci[j], j, ld)
        q = min(len(Y.xy) - 1, int(np.searchsorted(Y.s, Y.s[j] + abs(g.hiz) * self.on_oku)))
        kap = float(Y.kappa[q]) + (kap - ref)
        if self.uzamsal:
            kap = self._uzamsal(g, yon)
        dir_ = float(np.clip(math.atan(self.arac.dingil * kap), -self.arac.direksiyon, self.arac.direksiyon))
        if self.once_dir:
            self.dir_k += float(np.clip(dir_ - self.dir_k, -0.03, 0.03))       # tekerin tahmini acisi (~35 derece/sn)
        self.son_dir = dir_
        v_h = float(self.hiz[min(j, len(self.hiz) - 1)])
        if self.once_dir and abs(g.hiz) < 0.15 and abs(dir_ - self.dir_k) > 0.07:
            self.topla = 0.0
            return Komut(dir_, 0.0, 0.8, self.geri)
        if v_sinir is not None:
            v_h = min(v_h, v_sinir)
        if self.v_ek is not None:
            v_h = min(v_h, self.v_ek)
        if self.v_ust is not None and not self.geri:
            v_h = min(v_h, self.v_ust)
        v = yon * g.hiz
        e = v_h - v
        if v_h <= 0.05:
            self.topla = 0.0
            if self.acil_fren and self.v_ek is not None and self.v_ek <= 0.05 and v > 0.3:
                return Komut(dir_, 0.0, 1.0, self.geri)
            return Komut(dir_, 0.0, 0.4 if v > 0.3 else 0.8, self.geri)
        self.topla = float(np.clip(self.topla + e * 0.05, -1.0, 2.0))
        u = self.kp * e + self.ki * self.topla
        if u >= 0:
            return Komut(dir_, min(u, 1.0), 0.0, self.geri)
        return Komut(dir_, 0.0, min(-u * self.fren_kat, 1.0) if e < -0.15 else 0.0, self.geri)
