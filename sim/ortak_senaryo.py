"""Ortak düzenin senaryoları: üretir, sim/senaryolar/<aşama>_<tohum>.json yazar. Biçim: sim/senaryolar/OKU.md

  LC_ALL=C python -m sim.ortak_senaryo 4000        # sınav takımı: surus 10, gecme 10, kapali 5
Geliştirme tohumları 0-99. Çift tohum ızgara, tek tohum Türkoğlu."""
import json
import os
import sys

import numpy as np

from sim import ortak, rota, sehir
from sim.senaryo import _kenar, _kesit, _uzun_kenarlar

KLASOR = "sim/senaryolar"
TAKIM = {"surus": 10, "gecme": 10, "kapali": 5}
GECME = ("tek", "dar", "cift", "park", "dar", "kose", "uzun", "cok", "dar", "tek")
KAPALI = ("tek", "dar", "iki", "ilk", "tek")
GECILIR, GECILMEZ = (3.4, 4.5), (1.5, 2.9)      # m; sınır 2,5 + 2 × 0,3 = 3,1 m


def gecit_var(alan, sekiller, c, s, genislik, uzak=14.0, yan=14.0):
    """Geometrik gerçek: yolun s noktasındaki engelin bir yanından öbür yanına `genislik` metrelik geçit var mı (yandaki bitişik yol alanı dahil)."""
    from shapely.geometry import Point
    from shapely.ops import substring, unary_union
    a, b = max(s - uzak, 0.5), min(s + uzak, c.length - 0.5)
    bolge = alan.intersection(substring(c, max(s - uzak - 4, 0), min(s + uzak + 4, c.length)).buffer(yan))
    bos = bolge.buffer(-(genislik / 2 - 0.02)).difference(unary_union(sekiller).buffer(genislik / 2 - 0.02))
    p, q = (Point(c.interpolate(x)).buffer(1.5) for x in (a, b))
    return any(g.intersects(p) and g.intersects(q) for g in getattr(bos, "geoms", [bos]))


def _dogru_mu(G, alan, E, gecilir, gecilmez):
    """Yazılan beklenti gerçekten doğru mu: `gecilir` yollarda 3,3 m'lik geçit var, `gecilmez` yollarda 3,0 m'lik geçit yok."""
    S = [e.sekil for e in E]
    for L, w, istenen in ((gecilir, 3.3, True), (gecilmez, 3.0, False)):
        for u, v in L:
            c, _ = _kenar(G, u, v)
            yer = sorted(c.project(q.centroid) for q in S if q.distance(c) < 6 and 0 < c.project(q.centroid) < c.length)
            orta = [(yer[0] + yer[-1]) / 2] if yer else []
            if not orta or gecit_var(alan, S, c, orta[0], w, uzak=min((yer[-1] - yer[0]) / 2 + 9, c.length / 2 - 1)) != istenen:
                return False
    return True


def _cift(rng, G):
    n = sorted(G)
    while True:
        a, b = (n[int(i)] for i in rng.choice(len(n), 2, replace=False))
        yol, m = rota.kamyon_rotasi(G, a, b)
        if yol and 250 < m < 700 and len(yol) > 4 and rota.secilen(G, yol[0], yol[1])[1]["length"] >= 30:
            return a, b, yol


def uret(asama, tohum):
    rng = np.random.default_rng([{"surus": 21, "gecme": 22, "kapali": 23}[asama], tohum])
    ad = ("izgara", "turkoglu")[tohum % 2]
    G, alan, _ = ortak.harita(ad)
    tur = {"surus": "bos", "gecme": GECME[tohum % 10], "kapali": KAPALI[tohum % 5]}[asama]
    while True:
        a, b, yol = _cift(rng, G)
        E, kapali, en_dar, dar, acik = [], [], [], [], []
        if asama == "gecme":
            K = _uzun_kenarlar(G, yol, 58.0)
            if not K:
                continue
            i = int(rng.choice(K))
            c, w = _kenar(G, yol[i], yol[i + 1])
            acik = [(yol[i], yol[i + 1])]
            yan, q = int(rng.choice([-1, 1])), float(rng.uniform(*GECILIR))
            if tur in ("tek", "uzun"):
                E, en_dar = sehir.yandan_enkaz(rng, c, c.length * rng.uniform(0.4, 0.6), w, q, yan, rng.uniform(4, 9)), [q]
                if tur == "uzun":
                    s = c.length * 0.5
                    E = [e for u in (-5.0, 0.0, 5.0) for e in sehir.yandan_enkaz(rng, c, s + u, w, q, yan, 6)]
            elif tur == "cift":
                ara, q2 = float(rng.uniform(20, 26)), float(rng.uniform(*GECILIR))
                s = (c.length - ara) / 2
                E, en_dar = sehir.yandan_enkaz(rng, c, s, w, q, yan, 5) + sehir.yandan_enkaz(rng, c, s + ara, w, q2, -yan, 5), [q, q2]
            elif tur == "kose":
                q = max(q, 3.8); en_dar = [q]
                E = sehir.yandan_enkaz(rng, c, float(rng.uniform(18, 22)), w, q, yan, 5)
            elif tur == "park":
                s = 16.0
                while s < c.length - 16:
                    E.append(sehir.park_araci(c, s, w, yan, min(1.9, w - q))); s += rng.uniform(5.0, 11.0)
                en_dar = [max(q, w - 1.9)]
            elif tur == "cok":
                acik = [(yol[j], yol[j + 1]) for j in _uzun_kenarlar(G, yol, 50.0)]
                for j in _uzun_kenarlar(G, yol, 50.0):
                    c, w = _kenar(G, yol[j], yol[j + 1]); q = float(rng.uniform(*GECILIR)); en_dar.append(q)
                    E += sehir.yandan_enkaz(rng, c, c.length * rng.uniform(0.42, 0.58), w, q, int(rng.choice([-1, 1])), rng.uniform(4, 8))
            else:                               # dar: geçilemez; başka yol kalmalı
                q = float(rng.uniform(*GECILMEZ)); kapali, acik = acik, []; en_dar = [q]
                s = c.length * rng.uniform(0.45, 0.6)
                E, dar = sehir.yandan_enkaz(rng, c, s, w, q, yan, 5), [_enine(c, s, w)]
        elif asama == "kapali":
            K = [i for i in _uzun_kenarlar(G, yol, 48.0) if i < len(yol) - 2] if tur != "ilk" else [0] * (rota.secilen(G, yol[0], yol[1])[1]["length"] >= 48)
            if not K:
                continue
            i = int(rng.choice(K)); kapali = [(yol[i], yol[i + 1])]
            if tur == "iki":
                H = _kapat(G, kapali)
                y2, _ = rota.kamyon_rotasi(H, yol[i], b, yol[i - 1])
                K2 = _uzun_kenarlar(H, y2, 48.0) if y2 else []
                if not K2:
                    continue
                j = int(rng.choice(K2)); kapali.append((y2[j], y2[j + 1]))
            for u, v in kapali:
                c, w = _kenar(G, u, v)
                s, delik = c.length * rng.uniform(0.45, 0.6), None
                if tur == "dar":
                    q = float(rng.uniform(*GECILMEZ)); en_dar = [q]
                    delik = (float(rng.uniform(-1, 1)) * (w / 2 - q / 2), q); dar = [_enine(c, s, w)]
                E += sehir.tam_kapat(rng, c, s, w, rng.uniform(4, 9), delik)
        if not _dogru_mu(G, alan, E, acik, kapali):
            continue
        if kapali:                              # sağ yönde ve 118 dereceden az dönüşle başka yol kalmalı
            H, (u, _) = _kapat(G, kapali), kapali[0]
            k = yol.index(u)
            if rota.kamyon_rotasi(H, u, b, yol[k - 1] if k else None)[0] is None:
                continue
        break
    n = lambda q: [round(float(G.nodes[q][e]), 2) for e in "xy"]
    c0 = rota.rota_cizgisi(G, yol)[0]
    return {"surum": 1, "asama": asama, "tohum": tohum, "tur": tur, "harita": {"ad": ad, "koordinat": KOORDINAT[ad]}, "A": n(a), "B": n(b),
            "A_yon_derece": round(float(np.degrees(np.arctan2(*(c0[1] - c0[0])[::-1]))), 1),
            "engeller": [{"poligon": [[round(x, 3), round(y, 3)] for x, y in e.sekil.exterior.coords[:-1]], "yukseklik": round(e.yukseklik, 2)} for e in E],
            "sure_siniri_s": ortak.SURE,
            "beklenen": {"varis": True, "bosluk_m": [round(q, 2) for q in en_dar], "kapali_yollar": [[n(u), n(v)] for u, v in kapali],
                         "girilmemesi_gereken_kesit": [[[round(p, 2) for p in q] for q in d] for d in dar]}}


KOORDINAT = {"izgara": "yerel metre, x doğu, y kuzey, hayalî şehir (sim/ortak.py izgara)",
             "turkoglu": ortak.yerel_crs(*ortak.TURKOGLU) + " ; x doğu, y kuzey; OSM " + ortak.TARIH}


def _enine(c, s, w):
    """Enkazın en dar yerinde yolu enine kesen çizgi (kamyon buna değerse geçmeyi denemiştir)."""
    p, _, n = _kesit(c, s)
    return [tuple(p - n * (w / 2 + 1)), tuple(p + n * (w / 2 + 1))]


def _kapat(G, L):
    H = G.copy()
    for u, v in L:
        rota.yolu_kapat(H, u, v, rota.secilen(H, u, v)[0])
    return H


def yaz(s, klasor=KLASOR):
    os.makedirs(klasor, exist_ok=True)
    yer = "{}/{}_{}.json".format(klasor, s["asama"], s["tohum"])
    with open(yer, "w", encoding="utf-8") as f:
        f.write(json.dumps(s, ensure_ascii=False) + "\n")
    return yer


def main():
    ilk = int(sys.argv[1])
    if ilk < 4000:
        raise SystemExit("sınav tohumları 4000'den başlar; geliştirme: python -m sim.ortak_kos --gelistirme")
    for a, n in TAKIM.items():
        for t in range(ilk, ilk + n):
            yer = "{}/{}_{}.json".format(KLASOR, a, t)
            if os.path.exists(yer):
                raise SystemExit(yer + " zaten var")
            yaz(uret(a, t))
    print("yazıldı:", sum(TAKIM.values()))


if __name__ == "__main__":
    main()
