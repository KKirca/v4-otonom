"""Tasarim secenekleri yan yana (sim/TASARIM.md tablolari). Yalniz gelistirme tohumlari (0-999).

python -m sim.karsilastir [cizgi|izleme|planlayici|zemin|harita|karar]"""
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from unittest import mock

import numpy as np

from sim import algi, kontrol, kosu, planla, rota, senaryo
from sim.arac import KAMYON, Arac
from sim.lidar import Lidar
from sim.referans import Alan, Referans, ornekle, yumusat


def _yuvarla(cizgi, r):
    """Karsilastirma secenegi: cizginin Gauss ile yumusatilmasi (r ile buyur); yol kenarini bilmez."""
    p = ornekle(cizgi, 0.5)
    c = np.exp(-0.5 * (np.arange(-36, 37) / (r / 0.5 * 0.55)) ** 2); c /= c.sum()
    q = np.vstack([np.repeat(p[:1], 36, 0), p, np.repeat(p[-1:], 36, 0)])
    return Referans(np.column_stack([np.convolve(q[:, 0], c, "valid"), np.convolve(q[:, 1], c, "valid")]))


def cizgi(t):
    s = senaryo.surus(t); alan = Alan(s.dunya.yol); xy, _ = rota.rota_cizgisi(s.G, s.yol)
    out = {}
    for ad, f in (("Gauss yumuşatma, dar (3,6 m)", lambda: _yuvarla(xy, 6.5)), ("Gauss yumuşatma, geniş (6,6 m)", lambda: _yuvarla(xy, 12.0)), ("elastik şerit", lambda: yumusat(xy, alan)[0])):
        a = time.time(); R = f(); sn = time.time() - a
        k = np.minimum(alan.oku(R.x, R.y), alan.oku(R.x + 4.5 * np.cos(R.yon), R.y + 4.5 * np.sin(R.yon)))[:-20] - KAMYON.iz / 2
        out[ad] = (np.abs(R.k).max() <= KAMYON.maks_egrilik, k.min() >= 0, k.min(), sn)
    return out


def izleme(t):
    s = senaryo.surus(t); alan = Alan(s.dunya.yol); R = yumusat(rota.rota_cizgisi(s.G, s.yol)[0], alan)[0]
    out = {}
    for hiz in (1.4, 2.2):
        for ad, f in (("saf takip", kontrol.saf_takip), ("Stanley", kontrol.stanley), ("uzamsal, öngörüsüz", lambda *a: kontrol.uzamsal(*a, gecikme=0)), ("uzamsal + gecikme öngörüsü", kontrol.uzamsal)):
            rng = np.random.default_rng(t); a = Arac(R.x[8], R.y[8], R.yon[8]); s0, e, sin = 0.0, [], np.minimum(8.33, np.sqrt(hiz / np.maximum(np.abs(R.k), 1e-3)))
            for n in range(4000):
                d, s0 = f((a.x + rng.normal(0, .04), a.y + rng.normal(0, .04), a.yon + rng.normal(0, .004), a.v), R, s0, a.direksiyon)
                i = (R.s >= s0) & (R.s < s0 + 40)
                a.adim(0.05, kontrol.hiz_komutu(a.v, R.s[i] - s0, sin[i]), d)
                e.append(abs(R.izdusum(a.x, a.y, s0)[1]))
                if s0 > R.boy - 8 or e[-1] > 5:
                    break
            out[(hiz, ad)] = (float(np.sqrt(np.mean(np.square(e)))), max(e))
    return out


def _enkaz_onu(s, uzak=16.0):
    """Kamyonu enkazin `uzak` m onune, referansin uzerine koyar; 8 tarama biriktirir. -> ref, s, harita, alan, poz"""
    alan = Alan(s.dunya.yol)
    R, b = yumusat(rota.rota_cizgisi(s.G, s.yol)[0], alan); R.kenar = b["kenar_dizi"]
    E = [e.sekil.centroid for e in s.dunya.engeller if e.tur in ("enkaz", "arac")]
    q = min(R.s[int(np.argmin((R.x - p.x) ** 2 + (R.y - p.y) ** 2))] for p in E)
    q = max(q - uzak - KAMYON.on, 0.5)
    x, y, yon, _ = R.oku(q); L, h = Lidar(tohum=1), algi.EngelHaritasi()
    for _ in range(8):
        h.guncelle(L.tara(s.dunya, x, y, yon), x, y, yon)
    return R, q, h, alan, (float(x), float(y), float(yon))


def planlayici(is_):
    aile, t, tur = is_
    s = senaryo.AILE[aile](t, tur); R, q, h, alan, poz = _enkaz_onu(s)
    h.uzaklik(); a = time.time()
    p, serbest, tam = planla.kafes(R, q, 0.0, 0.0, 0.0, h, alan)
    tk = time.time() - a
    w = np.arange(q + 27, min(q + 32, R.boy), 1.0); x, y, yon, _ = R.oku(w); H = np.column_stack([x, y, yon])
    a = time.time(); z = planla.hibrit(poz, H, h, alan, bolge=36.0, sinir=15000); th = time.time() - a
    boy = sum(v.boy for v in z) if z else 0
    geri = sum(v.isaret < 0 for v in z) if z else 0
    return {"tur": tur, "kafes": serbest >= min(tam, 30) - 0.5, "kafes_sn": tk, "hibrit": bool(z), "hibrit_sn": th, "geri": geri, "boy": boy,
            "genislik": planla.en_genis_bosluk(R, q + 16 + KAMYON.on, h, alan, yari=8)}


def zemin(t):
    s = senaryo.enkaz(t, "tek"); R, q, h, alan, poz = _enkaz_onu(s)
    p = Lidar(tohum=t).tara(s.dunya, *poz); out = {}
    import shapely
    c, z = np.cos(poz[2]), np.sin(poz[2]); d = p[:, :2] @ np.array([[c, z], [-z, c]]) + poz[:2]
    gercek = shapely.distance(shapely.union_all([e.sekil for e in s.dunya.engeller]), shapely.points(d)) < 0.12
    for egim in (0.0, 0.03, 0.06):
        e = p.copy(); e[:, 2] += egim * np.maximum(np.hypot(p[:, 0], p[:, 1]) - 6, 0)      # 6 m sonra baslayan yokus
        yakin = (np.abs(p[:, 0]) < 40) & (np.abs(p[:, 1]) < 40) & (np.hypot(p[:, 0], p[:, 1]) < 45)
        for ad, m in (("sabit yükseklik (0,25 m)", e[:, 2] > 0.25), ("ışınsal yürüyüş", algi.zemin_ayir(e)[0])):
            g = gercek & (p[:, 2] > 0.35) & (p[:, 2] < 3.0) & yakin
            out[(egim, ad)] = ((m & ~gercek & yakin).sum() / (~gercek & yakin).sum(), (m & g).sum() / max(g.sum(), 1))
    return out


def harita(is_):
    t, biriken = is_
    s = senaryo.enkaz(t); eski = algi.EngelHaritasi.guncelle

    def tek(self, *a, **k):                    # her tarama bastan: bellek yok
        self.L[:] = 0.7; eski(self, *a, **k)
    with mock.patch.object(algi.EngelHaritasi, "guncelle", eski if biriken else tek):
        r = kosu.kos(s.G, s.dunya, s.bas, s.hedef, s.poz, tohum=t, yol=s.yol, sure=400)
    return biriken, senaryo.degerlendir(s, r)["gecti"], bool(r["carpisma"]), r["sure"]


def _yaz(baslik, satir):
    print("| " + " | ".join(baslik) + " |\n|" + "---|" * len(baslik)); [print("| " + " | ".join(str(v) for v in s) + " |") for s in satir]; print(flush=True)


def main():
    sec = sys.argv[1:] or ["cizgi", "izleme", "planlayici", "zemin", "harita"]
    with ProcessPoolExecutor(16) as ex:
        for ad in sec:
            print("##", ad)
            if ad == "cizgi":
                R = list(ex.map(cizgi, range(100, 140)))
                _yaz(["Yöntem", "Eğriliği kamyona uygun", "Tekerler hep yolda", "En kötü kenar (m)", "Süre (s)"],
                     [(k, "{} / 40".format(sum(bool(r[k][0]) for r in R)), "{} / 40".format(sum(bool(r[k][1]) for r in R)), round(min(r[k][2] for r in R), 2), round(np.mean([r[k][3] for r in R]), 2)) for k in R[0]])
            if ad == "izleme":
                R = list(ex.map(izleme, range(100, 116)))
                _yaz(["Yanal ivme (m/s²)", "Yöntem", "RMS sapma (m)", "En çok sapma (m)"], [(*k, round(np.mean([r[k][0] for r in R]), 3), round(max(r[k][1] for r in R), 2)) for k in R[0]])
            if ad == "planlayici":
                I = [("enkaz", t, "tek") for t in range(100, 120)] + [("enkaz", t, "cift") for t in range(100, 120)] + [("kapali", t, "dar") for t in range(100, 120)] + [("kapali", t, "tek") for t in range(100, 120)]
                R = list(ex.map(planlayici, I)); s = []
                for i, (b, yol) in enumerate((("tek enkaz (geçilir)", 1), ("çift enkaz (geçilir)", 1), ("dar delik (geçilmez)", 0), ("tam kapalı (geçilmez)", 0))):
                    Q = R[20 * i:20 * i + 20]
                    s.append((b, "{} / 20".format(sum(q["kafes"] == yol for q in Q)), "{} / 20".format(sum(q["hibrit"] == yol for q in Q)), "{} / 20".format(sum((q["genislik"] >= 3.15) == yol for q in Q)),
                              round(1000 * np.median([q["kafes_sn"] for q in Q])), round(1000 * np.median([q["hibrit_sn"] for q in Q]))))
                _yaz(["Durum", "Kafes doğru", "Hibrit A* doğru", "Yalnız genişlik ölçümü doğru", "Kafes (ms)", "Hibrit A* (ms)"], s)
            if ad == "zemin":
                R = list(ex.map(zemin, range(100, 116)))
                _yaz(["Yokuş", "Yöntem", "Zemini engel sanma", "Engeli bulma"], [("%{:.0f}".format(100 * k[0]), k[1], "%{:.2f}".format(100 * np.mean([r[k][0] for r in R])), "%{:.1f}".format(100 * np.mean([r[k][1] for r in R]))) for k in R[0]])
            if ad == "harita":
                R = list(ex.map(harita, [(t, b) for b in (True, False) for t in range(100, 121)]))
                _yaz(["Harita", "Geçen / 21", "Çarpışma", "Ort. süre (s)"], [("biriken" if b else "yalnız son tarama", sum(r[1] for r in R if r[0] == b), sum(r[2] for r in R if r[0] == b), round(np.mean([r[3] for r in R if r[0] == b]))) for b in (True, False)])


if __name__ == "__main__":
    main()
