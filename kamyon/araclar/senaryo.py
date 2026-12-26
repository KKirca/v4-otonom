"""Senaryo uretici. S1: yolculuk; S2: yanindan gecilebilir engel; S3: kapali yol (baska yol var). Tohum 0-99 gelistirme, 1000+ sinav."""
import math
import numpy as np
from beyin.arac import AracOlcu
from beyin.haritalar import yukle
from beyin.karar import Beyin, YAN_PAY


def yol_araligi(h, x, y, aci):
    """Noktada yolun enine araligi (sag, sol) metre."""
    n = np.array([-math.sin(aci), math.cos(aci)])
    e = np.arange(0, 12, 0.05)
    sol = np.nonzero(h.disari(np.array([x, y]) + e[:, None] * n) >= 0)[0]
    sag = np.nonzero(h.disari(np.array([x, y]) - e[:, None] * n) >= 0)[0]
    return -(e[sag[0]] if len(sag) else 12.0), (e[sol[0]] if len(sol) else 12.0)


def _yer(h, rng, bas=False):
    while True:
        p = h.parcalar[int(rng.integers(len(h.parcalar)))]
        if p.kavsak or p.uz < (45 if bas else 25):
            continue
        i = int(rng.integers(12, len(p.xy) - 12)) if not bas else int(rng.integers(12, max(13, len(p.xy) - 28)))
        return float(p.xy[i][0]), float(p.xy[i][1]), float(p.aci[i])


def yolculuk(h, arac, rng, en_az=180.0, en_cok=500.0, donus=2):
    """A (x,y,aci), B (x,y,aci), yol. Kamyonun surebilecegi rota yoksa baska cift secilir."""
    for _ in range(400):
        A, B = _yer(h, rng, True), _yer(h, rng)
        if not en_az * 0.5 < math.dist(A[:2], B[:2]) < en_cok:
            continue
        b = Beyin(h, arac, B)
        yer = h.bul(*A)
        r = yer and b.servis.rota(yer, b.hedefler)               # once kaba uzunluk (ucuz eleme)
        if not r or not en_az <= r["uz"] <= en_cok:
            continue
        y = b._ana_yol(A, tur=3)
        if y is None or not en_az <= y[0].uz <= en_cok:
            continue
        a = y[0].aci[::20]
        if np.abs(np.diff(a)).sum() < math.radians(70) * donus:
            continue
        return A, B, y[0]
    raise RuntimeError("yolculuk bulunamadi")


TURLER = {"moloz": (2.0, 5.0), "beton bariyer": (0.6, 1.0), "konteyner": (5.0, 6.0), "devrilmis agac": (0.8, 1.6), "arac": (4.0, 4.8), "tugla yigini": (1.2, 2.5)}


def engel_yap(rng, x, y, aci, d0, d1, tur):
    """(d0,d1): enine kapladigi aralik (sola arti). -> [(N,2) poligon]"""
    uz = float(rng.uniform(*TURLER[tur]))
    if tur in ("moloz", "tugla yigini"):
        n = 14
        t = np.sort(rng.uniform(0, 2 * math.pi, n))
        r = rng.uniform(0.75, 1.0, n)
        P = np.c_[np.cos(t) * r, np.sin(t) * r]
        P = P / np.abs(P).max(0)
        P[:, 1] = (P[:, 1] - P[:, 1].min()) / np.ptp(P[:, 1]) * (d1 - d0) + d0
        P[:, 0] = P[:, 0] * uz / 2
    else:
        e = float(rng.uniform(-0.15, 0.15)) * uz
        P = np.array([(-uz / 2, d0), (uz / 2, d0), (uz / 2 + e, d1), (-uz / 2 + e, d1)])
    c, s = math.cos(aci), math.sin(aci)
    return np.array([x, y]) + P @ np.array([[c, s], [-s, c]])


def _engel_yeri(h, yol, rng, arac, en_dar=6.4):
    """Yolun uzerinde, iki yonlu, kavsaktan en az 12 m uzak bir nokta."""
    ix = np.nonzero((yol.s > 30) & (yol.s < yol.s[-1] - 30))[0]
    for _ in range(300):
        i = int(rng.choice(ix))
        x, y, a = *yol.xy[i], yol.aci[i]
        q = h.bul(x, y, a, kavsak=False, yari=2.5)
        if q is None:
            continue
        p = h.parcalar[q[0]]
        if p.s[q[1]] < 12 or p.uz - p.s[q[1]] < 12:
            continue
        cx, cy, ca = *p.xy[q[1]], float(p.aci[q[1]])
        r, l = yol_araligi(h, cx, cy, ca)
        if l - r < en_dar or l - r > 16 or h.karsi_serit(cx, cy, ca) is None:
            continue
        return float(cx), float(cy), ca, r, l
    return None


def senaryo(asama, tohum, haritalar=("izgara", "turkoglu"), arac=None):
    """-> {'harita','A','B','engeller','tur','bosluk'}"""
    arac = arac or AracOlcu()
    rng = np.random.default_rng(tohum * 1000 + {"S1": 1, "S2": 2, "S3": 3}[asama])
    ad = haritalar[tohum % len(haritalar)]
    h = yukle(ad)
    gerek = arac.genislik + 2 * YAN_PAY
    for _ in range(200):
        A, B, yol = yolculuk(h, arac, rng, donus=2 if asama == "S1" else 1)
        sn = {"asama": asama, "tohum": tohum, "harita": ad, "A": A, "B": B, "engeller": [], "tur": "", "bosluk": ""}
        if asama == "S1":
            return sn
        yer = _engel_yeri(h, yol, rng, arac, en_dar=gerek + 1.5)
        if yer is None:
            continue
        x, y, a, r, l = yer
        tur = str(rng.choice(list(TURLER)))
        if asama == "S2":
            bosluk = float(rng.uniform(gerek + 0.15, min(gerek + 1.6, l - r - 1.2)))
            if r + (l - r - bosluk) < -arac.genislik / 2 + 0.3:  # kamyonun onunu gercekten kesmeli
                continue
            if rng.random() < 0.25 and l - r - bosluk > 1.0:     # bazen sag kenarda bosluk birakir
                kay = float(rng.uniform(0.0, 0.5))
            else:
                kay = 0.0
            d0, d1 = r - 0.2 + kay, l - bosluk
        else:
            bosluk = float(rng.uniform(0.0, gerek - 0.5))
            if rng.random() < 0.5:
                d0, d1 = r - 0.2, l - bosluk
            else:
                d0, d1 = r + bosluk, l + 0.2
            b = Beyin(h, arac, B)
            b.servis.noktayi_kapat(x, y, a)
            if b._ana_yol(A) is None:                            # baska yol yoksa bu asamanin sorusu degil
                continue
        sn.update(engeller=[engel_yap(rng, x, y, a, d0, d1, tur)], tur=tur, bosluk=round(bosluk, 2), engel_yeri=(x, y, a), aralik=(d0, d1), kenar=(r, l))
        return sn
    raise RuntimeError("senaryo uretilemedi")
