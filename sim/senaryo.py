"""Senaryolar: tohumdan sehir, rota, enkaz ve beklenen sonuc uretir. Gelistirme tohumlari 0-999, SINAV tohumlari 1000+ (sim/OLCUTLER.md)."""
from dataclasses import dataclass, field

import numpy as np

from sim import rota, sehir
from sim.dunya import Dunya, Engel, Hareketli
from sim.kosu import bas_poz


@dataclass
class Senaryo:
    ad: str
    tur: str
    G: object
    dunya: Dunya
    bas: int
    hedef: int
    poz: tuple
    yol: list
    kapali: set = field(default_factory=set)       # gercekten gecilemeyen yollar {frozenset(u, v)}
    varis_beklenir: bool = True
    bilgi: dict = field(default_factory=dict)


def _sehir(rng, **k):
    while True:
        G = sehir.izgara_sehir(rng, **k)
        n = sorted(G)
        b, h = (n[0], n[-1]) if rng.random() < 0.5 else (n[3], n[-4])
        if rng.random() < 0.5:
            b, h = h, b
        yol, _ = rota.kamyon_rotasi(G, b, h)
        if yol and len(yol) > 4:
            return G, b, h, yol


def _uzun_kenarlar(G, yol, en_az=48.0, ilk=1):
    return [i for i in range(ilk, len(yol) - 1) if rota.secilen(G, yol[i], yol[i + 1])[1]["length"] >= en_az]


def _kenar(G, u, v):
    d = rota.secilen(G, u, v)[1]
    return rota.cizgi(G, u, v, d), rota.yol_genisligi(d)


def _kesit(c, s):
    a, b = np.array(c.interpolate(max(s - 1, 0)).coords[0]), np.array(c.interpolate(min(s + 1, c.length)).coords[0])
    t = (b - a) / np.hypot(*(b - a))
    return np.array(c.interpolate(s).coords[0]), t, np.array([-t[1], t[0]])


ENKAZ_TURLERI = ("tek", "cift", "kose", "park", "cok", "insan", "gecici")
KAPALI_TURLERI = ("tek", "dar", "iki", "ilk", "cikmaz")


def surus(tohum):
    rng = np.random.default_rng([2, tohum])
    G, b, h, yol = _sehir(rng)
    alan = sehir.yol_alani(G)
    return Senaryo(f"S{tohum}", "surus", G, Dunya(alan, sehir.binalar(rng, G, alan)), b, h, bas_poz(G, yol), yol)


def enkaz(tohum, tur=None):
    """Gecilebilir enkaz: karsi yanda 3,5-4,5 m bosluk (S7'nin gecis olcusu 3,5 m)."""
    tur = tur or ENKAZ_TURLERI[tohum % len(ENKAZ_TURLERI)]
    rng = np.random.default_rng([3, tohum])
    while True:
        G, b, h, yol = _sehir(rng)
        K = _uzun_kenarlar(G, yol, 58.0)
        if K:
            break
    alan = sehir.yol_alani(G)
    E, H, i = [], [], int(rng.choice(K))
    c, w = _kenar(G, yol[i], yol[i + 1])
    bosluk, yan = float(rng.uniform(3.5, 4.5)), int(rng.choice([-1, 1]))
    bilgi = {"kenar": (yol[i], yol[i + 1]), "bosluk": [round(bosluk, 2)]}
    if tur == "tek":
        E = sehir.yandan_enkaz(rng, c, c.length * rng.uniform(0.4, 0.6), w, bosluk, yan, rng.uniform(4, 9))
    elif tur == "cift":
        ara, b2 = float(rng.uniform(18, 26)), float(rng.uniform(3.5, 4.5))
        s = (c.length - ara) / 2
        E = sehir.yandan_enkaz(rng, c, s, w, bosluk, yan, 5) + sehir.yandan_enkaz(rng, c, s + ara, w, b2, -yan, 5)
        bilgi["bosluk"].append(round(b2, 2))
    elif tur == "kose":
        E = sehir.yandan_enkaz(rng, c, float(rng.uniform(17, 22)), w, max(bosluk, 3.8), yan, 5)
        bilgi["bosluk"] = [round(max(bosluk, 3.8), 2)]
    elif tur == "park":
        s = 16.0
        while s < c.length - 16:
            E.append(sehir.park_araci(c, s, w, yan, min(1.9, w - 3.7))); s += rng.uniform(5.0, 11.0)
            if rng.random() < 0.4:
                yan, s = -yan, s + 14
    elif tur == "cok":
        bilgi["bosluk"] = []
        for j in _uzun_kenarlar(G, yol, 50.0):
            c, w = _kenar(G, yol[j], yol[j + 1])
            q = float(rng.uniform(3.5, 4.5)); bilgi["bosluk"].append(round(q, 2))
            E += sehir.yandan_enkaz(rng, c, c.length * rng.uniform(0.42, 0.58), w, q, int(rng.choice([-1, 1])), rng.uniform(4, 8))
    elif tur == "insan":
        p, t, n = _kesit(c, c.length * 0.6)
        a, z = p + n * yan * (w / 2 + 0.6), p - n * yan * (w / 2 + 1.0)
        H = [Hareketli([(0, *a), (np.hypot(*(z - a)) / rng.uniform(1.0, 1.6), *z)], tetik=float(rng.uniform(16, 22)))]
    elif tur == "gecici":                       # yolu 4-7 s kapatan, sonra yan taraftan cekilen el arabasi/arac
        p, t, n = _kesit(c, c.length * 0.6)
        q = float(rng.uniform(4, 7)) + 3.0
        z = p + n * yan * (w / 2 + 1.6)
        H = [Hareketli([(0, *p), (q, *p), (q + 4, *z)], r=1.1, yukseklik=1.5, tur="arac", tetik=20.0)]
    bin_ = sehir.binalar(rng, G, alan)
    return Senaryo(f"E{tohum}-{tur}", tur, G, Dunya(alan, bin_ + E, H), b, h, bas_poz(G, yol), yol, bilgi=bilgi)


def kapali(tohum, tur=None):
    """Gecilemeyen yol. tek: tam kapali; dar: 1,2-2,6 m delik; iki: yeni rotada ikinci kapali; ilk: ilk sokak; cikmaz: hedefe yol yok."""
    tur = tur or KAPALI_TURLERI[tohum % len(KAPALI_TURLERI)]
    rng = np.random.default_rng([4, tohum])
    while True:
        G, b, h, yol = _sehir(rng, eksik=0.0)
        K = _uzun_kenarlar(G, yol, 48.0) if tur != "ilk" else ([0] if rota.secilen(G, yol[0], yol[1])[1]["length"] >= 48 else [])
        if tur in ("tek", "dar", "iki"):
            K = [i for i in K if i < len(yol) - 2]
        if not K:
            continue
        i = int(rng.choice(K))
        kap = [(yol[i], yol[i + 1])]
        if tur == "cikmaz":
            kap = [(u, h) for u in G.predecessors(h)]
        elif tur == "iki":                      # kamyonun donecegi kavsaktan sonraki yeni rotada bir yol daha
            H = G.copy(); rota.yolu_kapat(H, *kap[0], rota.secilen(H, *kap[0])[0])
            y2, _ = rota.kamyon_rotasi(H, yol[i], h, yol[i - 1])
            K2 = _uzun_kenarlar(H, y2, 48.0) if y2 else []
            if not K2:
                continue
            j = int(rng.choice(K2)); kap.append((y2[j], y2[j + 1]))
        H = G.copy()
        for u, v in kap:
            rota.yolu_kapat(H, u, v, rota.secilen(H, u, v)[0])
        var = rota.kamyon_rotasi(H, b, h)[0] is not None
        if var == (tur != "cikmaz"):
            break
    alan = sehir.yol_alani(G)
    E, bilgi = [], {"kapali": kap}
    for u, v in kap:
        c, w = _kenar(G, u, v)
        delik = None
        if tur == "dar":
            q = float(rng.uniform(1.2, 2.6)); delik = (float(rng.uniform(-1, 1)) * (w / 2 - q / 2), q); bilgi["delik"] = round(q, 2)
        E += sehir.tam_kapat(rng, c, c.length * rng.uniform(0.45, 0.6), w, rng.uniform(4, 9), delik)
    return Senaryo(f"K{tohum}-{tur}", tur, G, Dunya(alan, sehir.binalar(rng, G, alan) + E), b, h, bas_poz(G, yol), yol, {frozenset(k) for k in kap}, tur != "cikmaz", bilgi)


def gecit(kod):
    """Dar gecit egrisi (yalniz rapor): kod = tohum * 100 + bosluk (desimetre). Boslugun gecilir sayilip sayilmayacagi onceden soylenmez."""
    tohum, bosluk = kod // 100, (kod % 100) / 10
    rng = np.random.default_rng([5, tohum])
    while True:
        G, b, h, yol = _sehir(rng, eksik=0.0)
        K = _uzun_kenarlar(G, yol, 55.0)
        if K:
            break
    i = int(rng.choice(K)); c, w = _kenar(G, yol[i], yol[i + 1]); alan = sehir.yol_alani(G)
    E = sehir.yandan_enkaz(rng, c, c.length / 2, w, bosluk, int(rng.choice([-1, 1])), 6)
    return Senaryo(f"G{tohum}-{bosluk}", str(bosluk), G, Dunya(alan, sehir.binalar(rng, G, alan) + E), b, h, bas_poz(G, yol), yol, {frozenset(yol[i:i + 2])}, True, {})


AILE = {"surus": surus, "enkaz": enkaz, "kapali": kapali, "gecit": gecit}


def degerlendir(sen, r):
    """Hakem karari: sonuc sozlugu -> {"gecti": bool, "neden": [...]} (kurallar sim/OLCUTLER.md)."""
    n = []
    if r["carpisma"]:
        n.append("çarpışma: " + r["carpisma"]["tur"])
    if r["yol_disi"] > 0.30:
        n.append("teker yol dışında {:.2f} m".format(r["yol_disi"]))
    bild = {frozenset((b["u"], b["v"])) for b in r["bildirimler"]}
    if bild - sen.kapali:
        n.append("yanlış kapalı bildirimi")
    if sen.varis_beklenir and not r["vardi"]:
        n.append("varamadı ({})".format(r["durum"]))
    if not sen.varis_beklenir and r["durum"] != "CARESIZ":
        n.append("çaresizliği bildirmedi ({})".format(r["durum"]))
    if sen.tur in ("tek", "dar", "iki", "ilk", "cikmaz") and sen.kapali and not bild:
        n.append("kapalı yol bildirilmedi")
    return {"gecti": not n, "neden": n}
