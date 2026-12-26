"""Cizgi izleme: uc yontem (karsilastirma sim/TASARIM.md) ve hiz denetimi. yon_isareti: +1 ileri, -1 geri."""
import numpy as np

from sim.arac import KAMYON, aci


def _ongor(durum, direksiyon, sure, olcu):
    """Direksiyon gecikmesi kadar sonraki konum: komut o anda etkili olacaktir."""
    x, y, yon, v = durum
    w = v * np.tan(direksiyon) / olcu.dingil
    orta = yon + 0.5 * w * sure
    return x + v * np.cos(orta) * sure, y + v * np.sin(orta) * sure, yon + w * sure, v


def _hata(durum, yol, s0):
    s, d = yol.izdusum(durum[0], durum[1], s0)
    _, _, yon, k = yol.oku(s)
    return s, d, k, yon


def uzamsal(durum, yol, s0, direksiyon, isaret=1, olcu=KAMYON, l=3.2, zeta=1.0, gecikme=0.25):
    """SECILEN. Hata, zamana gore degil gidilen yola gore soner: e'' + (2 zeta/l) e' + e/l^2 = 0. Hizdan bagimsiz, geri viteste de ayni."""
    if gecikme:
        durum = _ongor(durum, direksiyon, gecikme, olcu)
    s, e, k, yon = _hata(durum, yol, s0)
    v = abs(durum[3])
    th = float(np.clip(aci(durum[2] - yon), -0.6, 0.6))
    e = float(np.clip(e, -1.5, 1.5))
    u = k * np.cos(th) / max(1 - k * e, 0.4) - isaret * (2 * zeta / l) * np.sin(th) - e / l ** 2
    return float(np.arctan(u * (olcu.dingil + olcu.egim_kayma * v * v))), s


def saf_takip(durum, yol, s0, direksiyon, isaret=1, olcu=KAMYON, taban=3.0, kazanc=0.6, gecikme=0.0):
    """Pure pursuit: ilerideki noktaya giden yay."""
    s, *_ = _hata(durum, yol, s0)
    ld = taban + kazanc * abs(durum[3])
    x, y, _, _ = yol.oku(min(s + ld, yol.boy))
    dx, dy = x - durum[0], y - durum[1]
    yanal = -np.sin(durum[2]) * dx + np.cos(durum[2]) * dy
    return float(np.arctan(2 * yanal / max(dx * dx + dy * dy, 1.0) * olcu.dingil)), s


def stanley(durum, yol, s0, direksiyon, isaret=1, olcu=KAMYON, k=1.5, gecikme=0.0):
    """Stanley: on dingilin yanal hatasi (yalniz ileri)."""
    x, y = durum[0] + olcu.dingil * np.cos(durum[2]), durum[1] + olcu.dingil * np.sin(durum[2])
    s, *_ = _hata(durum, yol, s0)
    sf, e = yol.izdusum(x, y, s + olcu.dingil)
    yon = yol.oku(sf)[2]
    return float(aci(yon - durum[2]) - np.arctan(k * e / (abs(durum[3]) + 0.8))), s


def hiz_komutu(v, uzaklik, sinir, rahat=1.2, tepki=0.25, maks_fren=5.0):
    """v: hiz buyuklugu; sinir[i]: `uzaklik[i]` ilerideki hiz siniri. Gereken fren hesaplanir, azsa rahat hizlanilir. -> ivme"""
    yol = np.maximum(uzaklik - v * tepki, 0.15)
    gerek = float(np.max((v * v - sinir ** 2) / (2 * yol)))
    if gerek > 0.8 * rahat:
        return -min(gerek * 1.05, maks_fren)
    izin = float(np.min(np.sqrt(sinir ** 2 + 2 * 0.8 * rahat * uzaklik)))
    return float(np.clip(1.2 * (izin - v), -rahat, rahat))
