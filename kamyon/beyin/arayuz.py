"""Simulator ile beyin arasindaki TEK arayuz. Beyin baska hicbir sey goremez (engelin gercek yeri burada YOK)."""
from dataclasses import dataclass
from typing import Optional
import numpy as np


@dataclass
class Gozlem:
    t: float                      # saniye
    x: float                      # arka dingil (harita ekseni)
    y: float
    aci: float
    hiz: float                    # m/s; geri giderken eksi
    lidar: Optional[np.ndarray]   # (N,2) arac ekseninde noktalar; yeni tarama yoksa None
    kenar: Optional[np.ndarray] = None   # (N,2) arac ekseninde lidarda gorulen kaldirim basamaklari; sensor vermiyorsa None
    yukseklik: Optional[np.ndarray] = None   # (N,) lidar noktalarinin yerden yuksekligi (o yondeki seyin tepesi, m); 2 boyutlu sensorde None
    alcak: Optional[np.ndarray] = None       # (N,3) arac ekseninde yol duzleminden 4-30 cm yuksek noktalar (x, y, yukseklik)


@dataclass
class Komut:
    direksiyon: float = 0.0       # radyan, sola arti
    gaz: float = 0.0              # 0..1
    fren: float = 1.0             # 0..1
    geri: bool = False
