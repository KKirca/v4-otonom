"""Yokusta zemini engelden ayirma: isinsal yuruyus (tur 3, C3).

KAYNAK: Kuzey'in sim/algi.py `zemin_ayir` fonksiyonu (github.com/Meyusun/disaster-routing, dal otonom-kamyon, 041598a). Yalniz engel maskesi dondurecek kadar sadelestirildi.
"""
import numpy as np

ACI_N, HALKA_M, MENZIL = 360, 0.5, 50.0


def zemin_ayir(p, alt=0.3, ust=3.0, egim=0.12, basamak=0.12):
    """p: (N,3) arac ekseninde. Her derecede icten disa gidilir; zemin yuksekligi 0,5 m'de en cok `egim` kadar degisebilir. -> engel noktasi maskesi"""
    r = np.hypot(p[:, 0], p[:, 1])
    a = ((np.arctan2(p[:, 1], p[:, 0]) + np.pi) / (2 * np.pi) * ACI_N).astype(int) % ACI_N
    n = int(MENZIL / HALKA_M)
    h = np.minimum((r / HALKA_M).astype(int), n - 1)
    dip = np.full((ACI_N, n), np.inf)
    np.minimum.at(dip, (a, h), p[:, 2])
    zemin, son, bosluk = np.zeros((ACI_N, n)), np.zeros(ACI_N), np.zeros(ACI_N)
    for k in range(n):
        bosluk += HALKA_M
        d = dip[:, k]
        u = np.isfinite(d) & (np.abs(d - son) <= basamak + egim * bosluk)
        son = np.where(u, d, son)
        bosluk = np.where(u, 0.0, bosluk)
        zemin[:, k] = son
    y = p[:, 2] - zemin[a, h]
    return (r < MENZIL) & (y > alt) & (y < ust)
