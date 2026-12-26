"""CARLA'da enkaz: lidarda gorundugu sinanmis parcalardan yigin (bkz. sonuclar/enkaz_lidar.csv).

Alcak molozlar (dirtdebris, brokentile, ironplank: 2-19 cm) 0,3 m esiginin altinda kalir, lidarda GORUNMEZ; bu yuzden hic kullanilmaz.
"""
import math
import carla
import numpy as np

PARCA = {"varil ve kutu": ["barrel", "box01", "box02", "box03", "trashcan01", "trashcan03"],
         "bariyer": ["streetbarrier"],
         "konteyner": ["clothcontainer", "glasscontainer"],
         "moloz yigini": ["haybale", "doghouse", "box02", "vendingmachine", "barrel"]}
ARAC = ["vehicle.audi.a2", "vehicle.nissan.patrol", "vehicle.toyota.prius", "vehicle.seat.leon"]
TURLER = list(PARCA) + ["arac"]


DOLGU = ["barrel", "box01", "box02", "trashcan01"]
_KUTU = {}


def _olculer(w):
    """Her parcanin sinir kutusu (merkez, yari boy); bir kez olculur. Konan parca SILINMEDEN once bir kare gecmeli, yoksa dunyada kalir."""
    if _KUTU:
        return _KUTU
    ad = sorted({"static.prop." + q for k in list(PARCA.values()) + [DOLGU] for q in k} | set(ARAC))
    bl, A = w.get_blueprint_library(), []
    for i, q in enumerate(ad):
        a = w.try_spawn_actor(bl.find(q), carla.Transform(carla.Location(-300 - 10 * i, -300, 50)))
        if a:
            A.append((q, a))
    w.tick()
    for q, a in A:
        b = a.bounding_box
        _KUTU[q] = (b.location.x, b.location.y, b.extent.x, b.extent.y)
        a.destroy()
    w.tick()
    return _KUTU


def _kutu(ad, x, y, aci):
    """Parcanin gercek dikdortgeni (harita ekseni)."""
    mx, my, ex, ey = _KUTU[ad]
    c, s = math.cos(aci), math.sin(aci)
    P = np.array([(mx + i * ex, -my + j * ey) for i, j in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
    return np.array([x, y]) + P @ np.array([[c, s], [-s, c]])


def koy(w, rng, yer, d0, d1, z=0.0, tur=None):
    """Yolun enine [d0,d1] araligini doldurur. -> aktorler, poligonlar, tur, gercek aralik"""
    O = _olculer(w)
    tur = tur or str(rng.choice(TURLER))
    x0, y0, a0 = yer
    u, n = np.array([math.cos(a0), math.sin(a0)]), np.array([-math.sin(a0), math.cos(a0)])
    bl = w.get_blueprint_library()
    A, K = [], []
    en = lambda ad, aci: _kutu(ad, 0, 0, aci) @ n

    def ekle(ad, enine, boyuna, aci):
        """Parcayi, enine en kucuk noktasi 'enine' olacak bicimde koyar. -> enine bitis ya da None"""
        P = en(ad, aci)
        q = np.array([x0, y0]) + (enine - P.min()) * n + boyuna * u
        for dz in (0.05, 0.2, 0.4, 0.7):
            a = w.try_spawn_actor(bl.find(ad), carla.Transform(carla.Location(q[0], -q[1], z + dz), carla.Rotation(yaw=-math.degrees(aci))))
            if a:
                a.set_simulate_physics(False)
                A.append(a)
                K.append(_kutu(ad, *q, aci))
                return enine + np.ptp(P)
        return None

    def doldur(adlar, d, aci_yap, boyuna):
        """d'den d1'e yan yana dizer; sona sigmayan parca d1'e yaslanir (gerekirse one kayar)."""
        for _ in range(60):
            if d >= d1 - 0.12:
                break
            ad, aci = "static.prop." + str(rng.choice(adlar)), aci_yap()
            g = np.ptp(en(ad, aci))
            if d + g <= d1:
                r = ekle(ad, d, boyuna + float(rng.uniform(-0.15, 0.15)), aci)
                d = r + 0.03 if r else d + 0.05
            elif d1 - g >= d0 - 0.05:
                if ekle(ad, d1 - g, boyuna + 1.4, aci):
                    d = d1
            else:
                adlar = DOLGU
        return d
    if tur == "arac":
        ad = str(rng.choice([q for q in ARAC if q in O]))
        t = np.linspace(0, math.pi / 2, 91)
        g = np.array([np.ptp(en(ad, a0 + q)) for q in t])
        ix = np.nonzero(g <= d1 - d0)[0]
        d = d0
        if len(ix):
            r = ekle(ad, d0, 0.0, a0 + float(t[ix[np.argmax(g[ix])]]))
            d = r + 0.05 if r else d0
        else:
            tur = "varil ve kutu"
        doldur(DOLGU, d, lambda: a0, 0.0)
    elif tur in ("bariyer", "konteyner"):
        doldur(PARCA[tur], d0, lambda: a0 + math.pi / 2, 0.0)
    else:
        for sira in range(2):
            doldur(PARCA[tur], d0, lambda: a0 + float(rng.uniform(-0.5, 0.5)), 3.0 * sira)
    w.tick()
    e = np.concatenate([(k - (x0, y0)) @ n for k in K])
    return A, K, tur, (float(e.min()), float(e.max()))
