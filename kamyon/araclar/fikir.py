"""Asama 18: uc fikrin denemesi (graf benzetimi, Asama 12'nin dunyalari, Maras oranlari, c1 yontemi).

  ./py -m araclar.fikir yan 0 60          yan sokagi gormek
  ./py -m araclar.fikir aralik 0 60       varis suresi araligi
  ./py -m araclar.fikir ekip 0 10         hangi yolu once acalim
  ... 29000 200 --sinav 1                 -> sonuclar/fikir_<ad>.csv
"""
import argparse
import csv
import functools
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from araclar import dunya as W, uydu_yarisi as U
from araclar.istatistik import ortalama_ga
from beyin.haritalar import KOK

GORUS = 25.0


@functools.lru_cache(maxsize=1)
def gorus():
    """(parca, sira//4) -> o noktadan gorulen riskli yerler: 25 m icinde ve arada bina yok."""
    from scipy.spatial import cKDTree
    from shapely import STRtree, linestrings
    h, B, Y = U.graf()[0], W.binalar(), W.yerler()
    t = cKDTree([(y.x, y.y) for y in Y])
    D, a, b = [], [], []
    for p in h.parcalar:
        for i in range(0, len(p.xy), 4):
            for k in t.query_ball_point(p.xy[i], GORUS):
                D.append((p.no, i // 4, k))
                a.append(p.xy[i])
                b.append((Y[k].x, Y[k].y))
    L = linestrings(np.stack([np.array(a), np.array(b)], 1))
    i, _ = STRtree(B).query(L, predicate="intersects")
    kes = np.zeros(len(L), bool)
    kes[i] = True
    G = {}
    for (p, i, k), z in zip(D, kes):
        if not z:
            G.setdefault((p, i), []).append(k)
    return G


def surus_yan(s, d_kapali, A, hedefler):
    """U.surus gibi; ama kamyon gectigi yerlerden gorunen yan sokaklari da ogrenir, rotasinin ilerisi kapaliysa oraya varmadan yeni rota alir."""
    P, G, V = s.h.parcalar, s.G, gorus()
    t, m, cikmaz, iz, (p, i), ogren = U.BASLA_SN, 0.0, 0, [], A, 0
    gercek = {}
    for y in s.I.yer:
        if d_kapali[y.no]:
            for q, k in y.nokta:
                gercek.setdefault(q, []).append((k, y.no))

    def bak(q, i0, i1):
        yeni = False
        for z in range(i0 // 4, i1 // 4 + 1):
            for y in V.get((q, z), ()):
                if s.I.gor[y] == -1:
                    s.I.gordu(y, bool(d_kapali[y]))
                    if d_kapali[y]:
                        yeni = True
                        for a_, b_ in s.I.yer[y].nokta:
                            s.kapali.setdefault(a_, []).append(b_)
        s.sayac += yeni
        return yeni
    bak(p, i, i)
    while t < U.CEZA_SN:
        r = s.rota((p, i), hedefler)
        if r is None and not iz:
            return {"vardi": 0, "sure": U.CEZA_SN, "yol": m, "cikmaz": cikmaz, "yandan": ogren}
        carpti, erken = None, False
        for k, q in enumerate(r["parcalar"] if r else []):
            i0, i1 = (r["bas"] if k == 0 else 0), (r["son"] if k == len(r["parcalar"]) - 1 else len(P[q].s) - 1)
            e = sorted(z for z in gercek.get(q, ()) if i0 <= z[0] <= i1)
            if e:
                j, y = e[0]
                ds = max(0.0, P[q].s[j] - P[q].s[i0] - U.GOR_M)
                jj = i0 + int(np.searchsorted(P[q].s[i0:j + 1] - P[q].s[i0], ds))
                t += ds / (3.2 if P[q].kavsak else U.V_DUZ) + U.BAK_SN
                m += ds
                iz += [(q, z) for z in range(i0, min(jj, len(P[q].s) - 1) + 1, 3)]
                s.gecti(q, jj)
                bak(q, i0, jj)
                carpti = (q, j, y)
                break
            t += G.sure(q, i0, i1)
            m += P[q].s[i1] - P[q].s[i0]
            iz += [(q, z) for z in range(i0, i1 + 1, 3)]
            s.gecti(q, i1)
            if bak(q, i0, i1) and k < len(r["parcalar"]) - 1:
                kalan = set(r["parcalar"][k + 1:])
                if any(z in s.kapali for z in kalan) and s.rota((q, i1), hedefler):      # ilerisi kapaliymis: simdiden yeni rota
                    p, i, erken = q, i1, True
                    ogren += 1
                    break
        if erken:
            continue
        if r and carpti is None:
            return {"vardi": 1, "sure": min(t, U.CEZA_SN), "yol": m, "cikmaz": cikmaz, "yandan": ogren}
        cikmaz += 1
        if carpti:
            s.I.gordu(carpti[2], True)
            for a_, b_ in s.I.yer[carpti[2]].nokta:
                s.kapali.setdefault(a_, []).append(b_)
            s.sayac += 1
        T = s.tablo(hedefler)
        en, geri = None, 0.0
        for n in range(len(iz) - 1, -1, -1):
            if n < len(iz) - 1:
                geri += math.dist(P[iz[n][0]].xy[iz[n][1]], P[iz[n + 1][0]].xy[iz[n + 1][1]])
            if geri > 400 or (en and geri / U.V_GERI > en[0]):
                break
            r2 = s._izle(iz[n], hedefler, *T)
            if r2 and (en is None or geri / U.V_GERI + r2["uz"] / U.V_DUZ < en[0]):
                en = (geri / U.V_GERI + r2["uz"] / U.V_DUZ, n, geri)
        if en is None:                                            # basladigi yerin gerisi (U.surus'taki gibi, en cok 60 m); ilk sinavda bu adim unutulmustu
            on, top = iz[0][0], P[iz[0][0]].s[iz[0][1]]
            while top < 60 and G.once[on]:
                on = min(G.once[on], key=lambda z: abs(math.remainder(P[z].aci[0] - P[on].aci[-1], 2 * math.pi)))
                top += P[on].uz
                if s._izle((on, 0), hedefler, *T):
                    en = (0, -1, geri + top)
                    break
            if en is None:
                return {"vardi": 0, "sure": U.CEZA_SN, "yol": m, "cikmaz": cikmaz, "yandan": ogren}
            p, i, iz = on, 0, [(on, 0)]
            t += en[2] / U.V_GERI + 3.0
            m += en[2]
            continue
        p, i = iz[en[1]]
        iz = iz[:en[1] + 1]
        t += en[2] / U.V_GERI + 3.0
        m += en[2]
    return {"vardi": 0, "sure": U.CEZA_SN, "yol": m, "cikmaz": cikmaz, "yandan": ogren}


def yan(t):
    d = W.uret(t, *W.ORAN["maras"])
    A, H, _ = U.cift(d, t)
    a, b = U.surus(U.servis_yap("c1_beklenen", d), d.kapali, A, H), surus_yan(U.servis_yap("c1_beklenen", d), d.kapali, A, H)
    return [dict(tohum=t, eski_sn=round(a["sure"], 1), yeni_sn=round(b["sure"], 1), eski_cikmaz=a["cikmaz"], yeni_cikmaz=b["cikmaz"], eski_vardi=a["vardi"], yeni_vardi=b["vardi"], erken_donus=b["yandan"])]


def ornek_dunya(I, rng):
    yik = rng.random(len(I.P)) < I.P
    k = yik[I.b] & (rng.random(len(I.yer)) < I.pi)
    k[I.gor == 1], k[I.gor == 0] = True, False
    return k


def aralik(t, n=60):
    d = W.uret(t, *W.ORAN["maras"])
    A, H, _ = U.cift(d, t)
    s, rng = U.servis_yap("c1_beklenen", d), np.random.default_rng(t + 1)
    Q = [U.surus(U.kopya(s, s.lam), ornek_dunya(s.I, rng), A, H) for _ in range(n)]
    S = np.array([q["sure"] for q in Q if q["vardi"]] or [U.CEZA_SN])          # varilamayan dunyalar sureye degil "varamama olasiligi"na girer
    g = U.surus(s, d.kapali, A, H)
    lo, hi = np.percentile(S, [10, 90])
    return [dict(tohum=t, varamama_olasiligi=round(1 - len(S) / n, 2), alt_sn=round(lo, 1), orta_sn=round(float(np.median(S)), 1), ust_sn=round(hi, 1), en_iyi_sn=round(float(S.min()), 1), gercek_sn=round(g["sure"], 1), icinde=int(lo - 1 <= g["sure"] <= hi + 1), engelsiz_payi=round(float(np.mean(S <= S.min() + 1)), 2))]


def ekip(t, once=5, sonra=20, ac=3):
    from beyin.olasilik import kalan
    d = W.uret(t, *W.ORAN["maras"])
    G = U.graf()[2]
    ortak = U.servis_yap("c1_beklenen", d)
    for k in range(once):                                        # sabah: 5 sefer yapildi, gorulenler paylasildi
        A, H, _ = U.cift(d, t * 100 + k)
        ortak.sayac += 1
        U.surus(ortak, d.kapali, A, H)
    I, rng = ortak.I, np.random.default_rng(t + 7)
    p = I.p()
    aday = np.nonzero(p > 0.15)[0]
    HD = [U.cift(d, t * 100 + 40 + k)[:2] for k in range(12)]     # ekibin bildigi tur: benzer ama BASKA yolculuklar
    kul, kaz = np.zeros(len(I.yer)), np.zeros(len(I.yer))
    engelle = lambda K: {q: [i for i in v] for q, v in K.items()}

    def yer_map(kap):
        E = {}
        for y in np.nonzero(kap)[0]:
            for q, i in I.yer[y].nokta:
                E.setdefault(q, []).append(i)
        return E
    from beyin.olasilik import SONSUZ
    for _ in range(5):
        kap = ornek_dunya(I, rng)
        E = yer_map(kap)
        for (a, i), H in HD:
            V0, S0 = kalan(G, H, E, {})
            Vb, Sb = kalan(G, H, {}, {})                          # hic engel olmasa hangi yoldan giderdi
            q, yol = min(G.sonra[a], key=lambda z: Vb[z], default=None), []
            while q is not None and q >= 0 and len(yol) < 3000:
                yol.append(int(q))
                q = Sb[q]
            yol = set(yol)
            bas = lambda V: min((V[z] for z in G.sonra[a]), default=SONSUZ)
            v0 = min(bas(V0), 1800.0)
            for y in aday:
                if any(z in yol for z, _ in I.yer[y].nokta):
                    kul[y] += 1
                    if kap[y]:
                        k2 = kap.copy()
                        k2[y] = False
                        kaz[y] += v0 - min(bas(kalan(G, H, yer_map(k2), {})[0]), 1800.0)
    sec = {"benzetimle": sorted(aday, key=lambda y: (-kaz[y], -p[y]))[:ac], "en islek": sorted(aday, key=lambda y: (-kul[y], -p[y]))[:ac], "rastgele": list(rng.permutation(aday)[:ac]), "hicbiri": []}
    R = []
    for ad, L in sec.items():
        kap, s = d.kapali.copy(), U.kopya(ortak, ortak.lam)
        for y in L:                                              # ekip gitti: yer artik kesin acik
            kap[y] = False
            s.I.gor[y] = 0
            for q, i in I.yer[y].nokta:
                if q in s.kapali:
                    s.kapali[q] = [z for z in s.kapali[q] if z != i] or s.kapali.pop(q) and []
                    if not s.kapali.get(q):
                        s.kapali.pop(q, None)
        s.I.surum += 1
        top, cik = 0.0, 0
        for k in range(sonra):
            A, H, _ = U.cift(d, t * 100 + 60 + k)
            r = U.surus(U.kopya(s, s.lam), kap, A, H)
            top += r["sure"]
            cik += r["cikmaz"]
        R.append(dict(gun=t, secim=ad, toplam_sn=round(top), cikmaz=cik, gercekten_kapaliydi=int(sum(d.kapali[y] for y in L)), aday=len(aday)))
    return R


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ne", choices=["yan", "aralik", "ekip"])
    ap.add_argument("ilk", type=int)
    ap.add_argument("adet", type=int)
    ap.add_argument("--sinav", type=int, default=0)
    a = ap.parse_args()
    if (a.ilk >= 1000) != bool(a.sinav):
        sys.exit("Tohum 1000+ yalniz --sinav ile")
    W.yerler(), U.graf()
    if a.ne == "yan":
        gorus()
    t = time.time()
    with ProcessPoolExecutor(int(os.environ.get("SUREC", 10))) as e:
        R = [r for q in e.map(globals()[a.ne], range(a.ilk, a.ilk + a.adet)) for r in q]
    yol = os.path.join(KOK, "sonuclar" if a.sinav else "logs", "fikir_%s.csv" % a.ne)
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, R[0])
        w.writeheader()
        w.writerows(R)
    f = lambda k: np.array([float(r[k]) for r in R])
    if a.ne == "yan":
        print("sure: eski %.0f yeni %.0f sn | fark %+.1f (%+.1f … %+.1f) | cikmaz %.2f → %.2f, fark %+.2f (%+.2f … %+.2f) | vardi %d → %d | erken donus %.2f / yolculuk" % (
            f("eski_sn").mean(), f("yeni_sn").mean(), *ortalama_ga(f("yeni_sn") - f("eski_sn")), f("eski_cikmaz").mean(), f("yeni_cikmaz").mean(), *ortalama_ga(f("yeni_cikmaz") - f("eski_cikmaz")), f("eski_vardi").sum(), f("yeni_vardi").sum(), f("erken_donus").mean()))
    elif a.ne == "aralik":
        from araclar.istatistik import oran
        g = f("ust_sn") - f("alt_sn")
        print("kapsama %s | araligin genisligi ortanca %.0f sn, ortalama %.0f | gercek < alt %d, > ust %d" % (oran(int(f("icinde").sum()), len(R)), np.median(g), g.mean(), (f("gercek_sn") < f("alt_sn") - 1).sum(), (f("gercek_sn") > f("ust_sn") + 1).sum()))
    else:
        T = {s: {r["gun"]: r for r in R if r["secim"] == s} for s in dict.fromkeys(r["secim"] for r in R)}
        for s in T:
            d = lambda b: ortalama_ga([T[b][g]["toplam_sn"] - T[s][g]["toplam_sn"] for g in T[s]])
            print("%-11s 20 yolculuk toplam %.0f sn, cikmaz %.1f, 3 yerin gercekten kapali olani %.2f | hicbirine gore kazanc %+.0f (%+.0f … %+.0f) | rastgeleye gore %+.0f (%+.0f … %+.0f)" % (s, np.mean([r["toplam_sn"] for r in T[s].values()]), np.mean([r["cikmaz"] for r in T[s].values()]), np.mean([r["gercekten_kapaliydi"] for r in T[s].values()]), *d("hicbiri"), *d("rastgele")))
    print("%.0f sn | %s" % (time.time() - t, yol))


if __name__ == "__main__":
    main()
