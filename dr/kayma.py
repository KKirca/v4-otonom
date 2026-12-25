"""Bina haritasi ile goruntu arasindaki kayma (model kullanmaz).

Yontem: harita poligonlarinin kenar cizgisi, goruntunun parlaklik kenarlariyla karsilastirilir. Hem yer hem YON uyar:
iki kenar ayni yone bakiyorsa puan artar (cift aci: cos 2*fark). Harita +-ARA_M icinde her yere kaydirilir, puani en
yuksek olan yer kaymadir. Goruntu parcalara bolunur; genel kayma butun parcalarin toplam puanindan, kalan kayma
parcalarin tek tek olcumunden bulunur.
Isaret: (dy, dx) metre; harita (kuzey-guney icin dy > 0 GUNEYE, dx > 0 DOGUYA) kaydirilinca goruntuye oturur.
"""
import cv2
import numpy as np
from scipy.signal import fftconvolve

ARA_M, EN_AZ_KENAR, EN_AZ_Z = 20.0, 1500, 4.0


def _cift_aci(gri):
    """Parlaklik turevi -> cift aci gosterimi (iki bilesen). Cok guclu kenarlar kirpilir."""
    g = cv2.GaussianBlur(gri.astype(np.float32), (0, 0), 1.5)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
    b = np.hypot(gx, gy)
    k = np.minimum(b, np.percentile(b, 95) + 1e-6) / (b * b + 1e-9)
    return (gx * gx - gy * gy) * k, 2 * gx * gy * k


def puan_yuzeyi(rgb, bina, piksel, ara_m=ARA_M):
    """rgb (H,W,3), bina (H,W bool; harita). -> (yuzey [2a+1, 2a+1], harita kenar pikseli)."""
    a = int(round(ara_m / piksel))
    gri = rgb if rgb.ndim == 2 else cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    I, M = _cift_aci(gri), _cift_aci(bina.astype(np.float32) * 255)
    dolu = cv2.erode((gri > 0).astype(np.uint8), np.ones((9, 9), np.uint8)) if (gri == 0).mean() > 0.02 else 1
    top = 0
    for i, m in zip(I, M):
        i = i * dolu; i = i - i.mean()
        top = top + fftconvolve(i, m[::-1, ::-1], mode="same")
    H, W = gri.shape
    # mode="same" merkezi: sifir kayma (H-1)//2 degil, tam konvolusyondaki (H-1, W-1) noktasidir
    c0, c1 = H - 1 - (H - 1) // 2, W - 1 - (W - 1) // 2
    p = top[c0 - a:c0 + a + 1, c1 - a:c1 + a + 1]
    return p, int((np.hypot(*M) > 1).sum())


def tepe(p, piksel):
    """-> (dy m, dx m, z)."""
    a = p.shape[0] // 2
    i, j = np.unravel_index(int(np.argmax(p)), p.shape)
    return (i - a) * piksel, (j - a) * piksel, float((p.max() - p.mean()) / (p.std() + 1e-9))


def olc(rgb, bina, piksel, parca_m=250.0):
    """-> genel (dy, dx, z), parcalar listesi [(dy, dx, z, guvenilir)]."""
    H, W = bina.shape
    n0, n1 = (max(1, int(round(s * piksel / parca_m))) for s in (H, W))
    top, out = 0, []
    for r in range(n0):
        for c in range(n1):
            k = np.s_[r * H // n0:(r + 1) * H // n0, c * W // n1:(c + 1) * W // n1]
            p, kenar = puan_yuzeyi(rgb[k], bina[k], piksel)
            t = tepe(p, piksel)
            if kenar >= EN_AZ_KENAR:
                top = top + p
            out.append((*t, kenar >= EN_AZ_KENAR and t[2] >= EN_AZ_Z))
    return (tepe(top, piksel) if np.ndim(top) else None), out


def medyan_uzaklik(parcalar, dy=0.0, dx=0.0):
    """Guvenilir parcalarin (dy, dx)'ten uzakliginin medyani (m) ve parca sayisi."""
    d = [np.hypot(p[0] - dy, p[1] - dx) for p in parcalar if p[3]]
    return (float(np.median(d)) if d else None), len(d)
