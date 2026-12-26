"""Kamyonun olculeri. Konum = ARKA DINGILIN ortasi (x dogu, y kuzey, metre; aci radyan, saat yonunun tersi arti)."""
from dataclasses import dataclass
import math
import numpy as np


@dataclass(frozen=True)
class AracOlcu:
    uzunluk: float = 8.0
    genislik: float = 2.5
    dingil: float = 4.5
    arka: float = 2.0            # arka dingilden arka tampona
    direksiyon: float = math.radians(35)

    @property
    def on(self):
        return self.uzunluk - self.arka

    @property
    def egrilik(self):
        """En sert donusun egriligi (1/m)."""
        return math.tan(self.direksiyon) / self.dingil

    def kose(self, x, y, aci):
        c, s = math.cos(aci), math.sin(aci)
        k = np.array([(self.on, self.genislik / 2), (-self.arka, self.genislik / 2),
                      (-self.arka, -self.genislik / 2), (self.on, -self.genislik / 2)])
        return np.array([x, y]) + k @ np.array([[c, s], [-s, c]])

    def cevre(self, adim=1.0):
        """Govde cevresinden ornek noktalar (arac ekseninde): (K, 2)."""
        n = max(2, int(math.ceil(self.uzunluk / adim)) + 1)
        a = np.linspace(-self.arka, self.on, n)
        w = self.genislik / 2
        return np.vstack([np.c_[a, np.full(n, w)], np.c_[a, np.full(n, -w)], [(self.on, 0), (-self.arka, 0)]])
