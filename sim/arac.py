"""Kamyon: olculer, dis cizgi ve hareket modeli. Konum her yerde ARKA DINGILIN ortasidir (x, y, yon)."""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Olcu:
    boy: float = 8.0
    en: float = 2.5
    dingil: float = 4.5            # on-arka dingil arasi
    arka: float = 2.1              # arka dingilden arka tampona
    iz: float = 2.1                # sol-sag teker arasi
    yukseklik: float = 3.4
    maks_direksiyon: float = np.radians(40)
    direksiyon_hizi: float = np.radians(30)   # rad/s
    tau_direksiyon: float = 0.25   # s, birinci derece gecikme
    tau_ivme: float = 0.35
    maks_ivme: float = 1.2
    maks_fren: float = 5.0         # yuklu kamyon, kuru asfalt
    egim_kayma: float = 0.015      # az doner: L_etkin = L + egim_kayma * v^2
    gecikme: float = 0.0           # s; komut bu kadar sonra araca ulasir (saf gecikme)
    pay: float = 0.10              # govde ile engel arasinda planlayicinin istedigi en az bosluk (daire ve izgara payina ek)
    gecit: float = 0.0             # m; > 0 ise bundan dar gecide girilmez (algi.EngelHaritasi)

    @property
    def gereken(self):
        """Bildirimde yazilan, gecmek icin gereken genislik."""
        return self.gecit or self.en + 2 * self.pay + 0.45

    @property
    def on(self):
        """Arka dingilden on tampona."""
        return self.boy - self.arka

    @property
    def maks_egrilik(self):
        return np.tan(self.maks_direksiyon) / self.dingil

    def daireler(self, n=7):
        """Kamyonu orten n daire: (arka dingilden ileri uzakliklar, yaricap)."""
        a = self.boy / n
        return -self.arka + a * (np.arange(n) + 0.5), float(np.hypot(self.en / 2, a / 2))


KAMYON = Olcu()
# Iki bilgisayarin ortak kosulu (sim/PLAN_FARK.md): 35 derece, 0,2 s saf gecikme (birinci derece gecikme yerine), iki yanda 0,3 m
ORTAK = Olcu(maks_direksiyon=np.radians(35), gecikme=0.2, tau_direksiyon=0.02, pay=0.15, gecit=3.1)


def kose(x, y, yon, o=KAMYON, pay=0.0):
    """Kamyonun dort kosesi (4, 2)."""
    a, b, w = -o.arka - pay, o.on + pay, o.en / 2 + pay
    yerel = np.array([[b, w], [a, w], [a, -w], [b, -w]])
    c, s = np.cos(yon), np.sin(yon)
    return yerel @ np.array([[c, s], [-s, c]]) + [x, y]


def tekerler(x, y, yon, o=KAMYON):
    yerel = np.array([[0, o.iz / 2], [0, -o.iz / 2], [o.dingil, o.iz / 2], [o.dingil, -o.iz / 2]])
    c, s = np.cos(yon), np.sin(yon)
    return yerel @ np.array([[c, s], [-s, c]]) + [x, y]


def aci(a):
    return (np.asarray(a) + np.pi) % (2 * np.pi) - np.pi


class Arac:
    """Kinematik bisiklet modeli + direksiyon ve gaz/fren gecikmesi + hizla azalan donus."""

    def __init__(self, x, y, yon, v=0.0, olcu=KAMYON):
        self.x, self.y, self.yon, self.v, self.o = float(x), float(y), float(yon), float(v), olcu
        self.direksiyon = self.ivme = self.donme = 0.0
        self._kuyruk = []             # saf gecikme: henuz ulasmamis komutlar

    def adim(self, dt, ivme, direksiyon):
        """ivme > 0 ileri, < 0 geri yonde ivme istegi (hizin isaretine gore fren ya da gaz)."""
        o = self.o
        if o.gecikme:
            self._kuyruk.append((ivme, direksiyon, np.sign(self.v) if self.v * ivme < 0 else 0))
            if len(self._kuyruk) <= int(round(o.gecikme / dt)):
                ivme, direksiyon = 0.0, self.direksiyon
            else:
                ivme, direksiyon, fren_yonu = self._kuyruk.pop(0)
                if fren_yonu and self.v * fren_yonu <= 0:      # fren pedali duran araci geri kacirmaz
                    ivme = 0.0
        istek = np.clip(direksiyon, -o.maks_direksiyon, o.maks_direksiyon)
        d = np.clip((istek - self.direksiyon) * (1 - np.exp(-dt / o.tau_direksiyon)), -o.direksiyon_hizi * dt, o.direksiyon_hizi * dt)
        self.direksiyon += d
        fren = self.v * ivme < 0
        sinir = o.maks_fren if fren else o.maks_ivme
        self.ivme += (np.clip(ivme, -sinir, sinir) - self.ivme) * (1 - np.exp(-dt / (o.tau_ivme * (0.5 if fren else 1.0))))
        v0, self.v = self.v, self.v + self.ivme * dt
        if v0 * self.v < 0:            # fren aracin yonunu degistirmez
            self.v, self.ivme = 0.0, 0.0
        v = 0.5 * (v0 + self.v)
        self.donme = v * np.tan(self.direksiyon) / (o.dingil + o.egim_kayma * v * v)
        orta = self.yon + 0.5 * self.donme * dt
        self.x += v * np.cos(orta) * dt
        self.y += v * np.sin(orta) * dt
        self.yon = float(aci(self.yon + self.donme * dt))
