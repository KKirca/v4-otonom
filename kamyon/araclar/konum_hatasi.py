"""Beyne verilecek konumu bozar (GPS hatasi). Hakem gercek konumu gorur (araclar/kosu.py)."""
import math
from dataclasses import replace
import numpy as np


class Sabit:
    """Butun yolculuk boyunca ayni kayma; yonu tohumdan."""

    def __init__(self, metre, tohum):
        f = np.random.default_rng(tohum + 99).uniform(0, 2 * math.pi)
        self.dx, self.dy = metre * math.cos(f), metre * math.sin(f)

    def __call__(self, g):
        return replace(g, x=g.x + self.dx, y=g.y + self.dy)


class Gezen:
    """Yavas degisen kayma (her eksende std metre, 30 sn'lik hafiza) + sabit aci hatasi + sabit hiz olcum hatasi (%1)."""

    def __init__(self, metre, tohum, sure=30.0, aci=math.radians(0.5), dt=0.05):
        self.r = np.random.default_rng(tohum + 99)
        self.s, self.a = metre, math.exp(-dt / sure)
        self.d, self.aci = self.r.normal(0, metre, 2), aci * self.r.choice([-1, 1])
        self.hiz = 1 + 0.01 * self.r.choice([-1, 1])

    def __call__(self, g):
        self.d = self.a * self.d + math.sqrt(1 - self.a ** 2) * self.r.normal(0, self.s, 2)
        return replace(g, x=g.x + float(self.d[0]), y=g.y + float(self.d[1]), aci=g.aci + float(self.aci), hiz=g.hiz * float(self.hiz))


def yap(tur, metre, tohum):
    return Gezen(metre, tohum) if tur == "gezen" else Sabit(metre, tohum) if metre else None
