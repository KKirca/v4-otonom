"""BRIGHT Turkiye karolari: sehir/rol kurali ve etiket eslemesi (Adim 6, K-10).

Kural karonun bati boylami (west) ve guney enlemi (south) ile verilir (gorev karti, 6a madde 8).
Etiket (BRIGHT): 0 arka plan, 1 saglam, 2 hasarli, 3 yikilmis.
  3 = enkaz (pozitif), 2 = kayipta yok sayilir (gecerli=0), 0 ve 1 = enkaz degil.
"""
import numpy as np

ROLLER = {
    "Kahramanmaras": "test",
    "Islahiye": "dogrulama",
    "Antakya": "egitim",
    "Osmaniye": "egitim",
    "Gaziantep": "egitim",
    "Adiyaman_Malatya": "yok",
    "diger": "yok",
}

ENKAZ, HASARLI = 3, 2


def sehir(west, south):
    """Karonun sehri. Siralama onemli: Kahramanmaras once denenir."""
    if 36.85 <= west <= 37.00 and 37.50 <= south <= 37.65:
        return "Kahramanmaras"
    if 36.5 <= west <= 36.8 and 36.9 <= south <= 37.1:
        return "Islahiye"
    if south < 36.5:
        return "Antakya"
    if 36.2 <= west <= 36.35 and 37.0 <= south <= 37.2:
        return "Osmaniye"
    if 37.2 <= west <= 37.5 and 37.0 <= south <= 37.2:
        return "Gaziantep"
    if west > 38:
        return "Adiyaman_Malatya"
    return "diger"


def rol(west, south):
    return ROLLER[sehir(west, south)]


def etiket_ve_gecerli(maske):
    """BRIGHT maskesi -> (y, gecerli). y: enkaz=1; gecerli: hasarli (2) pikseller 0."""
    m = np.asarray(maske)
    y = (m == ENKAZ).astype(np.uint8)
    gecerli = (m != HASARLI).astype(np.uint8)
    return y, gecerli
