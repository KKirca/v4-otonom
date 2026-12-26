"""Basit ortamin lidari: cok halkali, donen, yalniz uzaklik olcen algilayici. Nokta etiketsizdir (engel turu, kimligi yok).

Isin, tepesi duz prizma sayilan engellere ve duz zemine carpar; menzil gurultusu, kayip nokta ve toz (sahte nokta) eklenir."""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class LidarAyar:
    kanal: int = 48
    alt: float = -55.0               # genis dikey acili (kubbe tipi): on tamponun 0,6 m onune kadar yeri gorur
    ust: float = 2.0
    yatay: int = 720               # turdaki isin sayisi (0,5 derece)
    menzil: float = 60.0
    ileri: float = 4.4             # arka dingilden ileri (kabin ustu)
    yukseklik: float = 3.0
    gurultu: float = 0.02
    kayip: float = 0.03
    toz: float = 0.0003


LIDAR = LidarAyar()


class Lidar:
    def __init__(self, ayar=LIDAR, tohum=0):
        self.a = ayar
        self.rng = np.random.default_rng(tohum)
        self.tan = np.tan(np.radians(np.linspace(ayar.alt, ayar.ust, ayar.kanal)))

    def _ciftler(self, k, ox, oy, yon):
        """Her kenar icin yalniz onun gordugu acidaki isinlar: (isin sirasi, kenar sirasi)."""
        n, adim = self.a.yatay, 2 * np.pi / self.a.yatay
        a = np.arctan2(k[:, 1] - oy, k[:, 0] - ox) - yon
        f = (np.arctan2(k[:, 3] - oy, k[:, 2] - ox) - yon - a + np.pi) % (2 * np.pi) - np.pi
        bas = np.ceil((np.minimum(a, a + f)) / adim - 1e-6).astype(int)
        say = np.maximum(np.floor((np.maximum(a, a + f)) / adim + 1e-6).astype(int) - bas + 1, 0)
        j = np.repeat(np.arange(len(k)), say)
        ic = np.arange(len(j)) - np.repeat(np.cumsum(say) - say, say)
        return (bas[j] + ic) % n, j

    def tara(self, dunya, x, y, yon, t=0.0):
        """-> (N, 3) nokta; arac ekseninde (x ileri, y sol, z yukari; baslangic arka dingilin yerdeki izdusumu)."""
        a, rng = self.a, self.rng
        ox, oy = x + a.ileri * np.cos(yon), y + a.ileri * np.sin(yon)
        yerel = np.arange(a.yatay) * 2 * np.pi / a.yatay
        ex, ey = np.cos(yon + yerel), np.sin(yon + yerel)
        with np.errstate(divide="ignore", invalid="ignore"):
            r = np.where(self.tan < 0, -a.yukseklik / self.tan, np.inf)
        r = np.broadcast_to(np.where(r <= a.menzil, r, np.inf), (a.yatay, a.kanal)).copy()
        k = dunya.yakin_kenarlar(ox, oy, a.menzil, t)
        if len(k):
            i, j = self._ciftler(k, ox, oy, yon)
            px, py, dx, dy = k[j, 0] - ox, k[j, 1] - oy, k[j, 2] - k[j, 0], k[j, 3] - k[j, 1]
            payda = ex[i] * dy - ey[i] * dx                        # > 0: isin disari cikiyor (ccw), < 0: giriyor
            with np.errstate(divide="ignore", invalid="ignore"):
                m, uu = (px * dy - py * dx) / payda, (px * ey[i] - py * ex[i]) / payda
            s = (m > 0.05) & (m < a.menzil) & (uu >= 0) & (uu <= 1)
            i, j, m, cikis = i[s], j[s], m[s], payda[s] > 0
            # Hicbir isinin ustunden gecemeyecegi kadar yuksek engelin arkasi gorunmez: hesaba katilmaz.
            perde = np.full(a.yatay, np.inf)
            yuksek = k[j, 4] >= a.yukseklik + a.menzil * max(self.tan[-1], 0)
            np.minimum.at(perde, i[yuksek], m[yuksek])
            s = m <= perde[i] + 1e-9
            i, j, m, cikis = i[s], j[s], m[s], cikis[s]
            H = k[j, 4]
            z = a.yukseklik + m[:, None] * self.tan                # (carpma, kanal)
            # Cikis kenari: isin engelin ustunden girip (giriste z > H) icerde tepenin altina indiyse ust yuze carpar.
            no = i * 1_000_000 + k[j, 5].astype(int)
            sira = np.argsort(no[~cikis], kind="stable")
            gn, gm = no[~cikis][sira], m[~cikis][sira]
            q = np.minimum(np.searchsorted(gn, no), max(len(gn) - 1, 0))
            giris = np.where(gn[q] == no, gm[q], np.inf) if len(gn) else np.full(len(m), np.inf)
            with np.errstate(divide="ignore", invalid="ignore"):
                tepe = np.where(self.tan < 0, (H[:, None] - a.yukseklik) / self.tan, np.inf)
            ust = cikis[:, None] & (tepe >= giris[:, None]) & (tepe <= m[:, None])
            on = ~cikis[:, None] & (z <= H[:, None]) & (z >= 0)
            uzak = np.where(on, m[:, None], np.where(ust, tepe, np.inf))
            np.minimum.at(r, i, uzak)
        r = r + rng.normal(0, a.gurultu, r.shape)
        r[rng.random(r.shape) < a.kayip] = np.inf
        toz = rng.random(r.shape) < a.toz
        r = np.where(toz, np.minimum(r, rng.uniform(1.0, 25.0, r.shape)), r)
        i, j = np.nonzero(np.isfinite(r) & (r < a.menzil) & (r > 0.5))
        d = r[i, j]
        return np.column_stack([a.ileri + d * np.cos(yerel[i]), d * np.sin(yerel[i]), a.yukseklik + d * self.tan[j]])
