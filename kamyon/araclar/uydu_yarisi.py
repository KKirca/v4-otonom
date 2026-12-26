"""Asama 12: dort rota yontemi ayni dunyalarda (graf benzetimi).

  ./py -m araclar.uydu_yarisi gelistirme 0 60
  ./py -m araclar.uydu_yarisi sinav 23000 200 --sinav 1      -> sonuclar/uydu_yarisi.csv
  ./py -m araclar.uydu_yarisi egri 23200 200 --sinav 1       -> sonuclar/uydu_dogruluk_egrisi.csv
  ./py -m araclar.uydu_yarisi yanlis_oran 23000 200 --sinav 1 -> sonuclar/uydu_yanlis_oran.csv
Kurallar: kamyon yalniz inancini kullanir. Kapali yere gelince GOR_M once durur, BAK_SN bekler, bildirir; gectigi izden geri cikip yeni rota alir.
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
from araclar import dunya as W
from araclar.istatistik import oran, ortalama_ga
from beyin.haritalar import KOK, yukle
from beyin.olasilik import BAK_SN, GOR_M, SONSUZ, V_DUZ, V_GERI, Graf, OlasilikServisi

YONTEM = ("a_uydu_yok", "b_s7", "b2_s7_yedekli", "c1_beklenen", "c2_benzetim", "d_gercegi_bilen")
CEZA_SN = 1800.0
BASLA_SN = 4.0                  # kalkis + durus
LAMLAR = (0.0, 0.25, 0.5, 1.0, 2.0)
LAM_ANA = 0.7                    # ana yontem c1'in katsayisi; gelistirme tohumlarinda (0-59) secildi
TABAN = 0.7                      # c2'de benzetilen yolculugun, yolda karar verirken kullandigi katsayi


@functools.lru_cache(maxsize=1)
def graf():
    from araclar.zincir import CARLA_ARAC
    from beyin.karar import donus_yasaklari
    h = yukle("maras")
    y = donus_yasaklari(h, CARLA_ARAC)
    return h, y, Graf(h, y)


def servis_yap(yontem, d, kesinlik=None, bulma=None, bildirim_yolu=None, yol_pi=None):
    h, y, G = graf()
    I = W.inanc(d, kesinlik, bulma, yol_pi=yol_pi)
    sert = [q.no for q in I.yer if q.sinif == "kapat" and d.isaret[q.bina] == 2]
    s = OlasilikServisi(h, I, bildirim_yolu, y, graf=G, lam={"a_uydu_yok": 0.0, "b_s7": 0.0, "b2_s7_yedekli": 0.0, "d_gercegi_bilen": 0.0}.get(yontem, float(yontem.split("@")[1]) if "@" in yontem else LAM_ANA), sert=sert if yontem in ("b_s7", "b2_s7_yedekli") else ())
    if yontem in ("b_s7", "b2_s7_yedekli"):                       # S7: isaretli binanin 15 m'sindeki yol +50 m gecikme
        s.ek50 = [q.no for q in I.yer if d.isaret[q.bina] and q.no not in s.sert]
        asil = s.tablo

        def tablo(hedefler, lam=None, inanc=None):
            a = (tuple(hedefler), I.surum, s.sayac, len(s.yasak))
            if a not in s._V:
                engel = {p: list(k) for p, k in s.kapali.items()}
                risk = {}
                for p, L in s.nokta.items():
                    for i, y_ in L:
                        if I.gor[y_] == 1 or (y_ in s.sert and I.gor[y_] == -1):
                            engel.setdefault(p, []).append(i)
                        elif y_ in E50 and I.gor[y_] == -1:
                            risk.setdefault(p, []).append((i, 50.0 / V_DUZ))
                from beyin.olasilik import kalan
                s._V[a] = (*kalan(s.G, hedefler, engel, risk), engel, risk)
            return s._V[a]
        E50 = set(s.ek50)
        s.tablo = tablo
        s.yedekli = yontem == "b2_s7_yedekli"                     # yol kalmazsa isaretleri birak (adil rakip)
        s._asil_tablo = asil
    if yontem == "d_gercegi_bilen":
        for q in I.yer:
            if d.kapali[q.no]:
                I.gor[q.no] = 1
            else:
                I.gor[q.no] = 0
        I.surum += 1
    return s


def surus(s, d_kapali, A, hedefler, karar=None, sinir=CEZA_SN):
    """Graf uzerinde yolculuk. d_kapali: yer basina bool (hakem). karar(s, konum): rota istenmeden once cagirilir (c2). -> dict"""
    P, G = s.h.parcalar, s.G
    t, m, cikmaz, iz = BASLA_SN, 0.0, 0, []                       # iz: [(parca, sira)] gecilen noktalar
    p, i = A
    gercek = {}
    for y in s.I.yer:
        if d_kapali[y.no]:
            for q, k in y.nokta:
                gercek.setdefault(q, []).append((k, y.no))
    while t < sinir:
        if karar:
            karar(s, (p, i), hedefler)
        r = s.rota((p, i), hedefler)
        if r is None and getattr(s, "yedekli", False) and s.sert:
            s.sert.clear()
            s.sayac += 1
            continue
        if r is None:
            return {"vardi": 0, "sure": CEZA_SN, "yol": m, "cikmaz": cikmaz, "neden": "yol yok"}
        carpti = None
        for k, q in enumerate(r["parcalar"]):
            i0 = r["bas"] if k == 0 else 0
            i1 = r["son"] if k == len(r["parcalar"]) - 1 else len(P[q].s) - 1
            e = sorted(z for z in gercek.get(q, ()) if i0 <= z[0] <= i1)
            if e:
                j, y = e[0]
                ds = max(0.0, P[q].s[j] - P[q].s[i0] - GOR_M)     # engelden GOR_M once dur (onceki parcaya tasma ihmal)
                jj = i0 + int(np.searchsorted(P[q].s[i0:j + 1] - P[q].s[i0], ds))
                t += ds / (3.2 if P[q].kavsak else V_DUZ) + BAK_SN
                m += ds
                iz += [(q, z) for z in range(i0, min(jj, len(P[q].s) - 1) + 1, 3)]
                s.gecti(q, jj)
                carpti = (q, j, y)
                break
            t += G.sure(q, i0, i1)
            m += P[q].s[i1] - P[q].s[i0]
            iz += [(q, z) for z in range(i0, i1 + 1, 3)]
            s.gecti(q, i1)
        if carpti is None:
            return {"vardi": 1, "sure": min(t, CEZA_SN), "yol": m, "cikmaz": cikmaz, "neden": ""}
        cikmaz += 1
        q, j, y = carpti
        s.I.gordu(y, True)
        for a_, b_ in s.I.yer[y].nokta:
            s.kapali.setdefault(a_, []).append(b_)
        s.sayac += 1
        if karar:
            karar(s, iz[-1], hedefler)
        en, geri = None, 0.0
        if getattr(s, "yedekli", False) and s.sert and not any(s.rota(z, hedefler) for z in iz[::-7]):
            s.sert.clear()
            s.sayac += 1
        V, S, engel, risk = s.tablo(hedefler)
        en, geri = None, 0.0                                      # izden geri: en ucuz cikis yeri
        for n in range(len(iz) - 1, -1, -1):
            if n < len(iz) - 1:
                geri += math.dist(P[iz[n][0]].xy[iz[n][1]], P[iz[n + 1][0]].xy[iz[n + 1][1]])
            if geri > 400 or (en and geri / V_GERI > en[0]):
                break
            r2 = s._izle(iz[n], hedefler, V, S, engel, risk)
            if r2:
                c = geri / V_GERI + r2["uz"] / V_DUZ
                if en is None or c < en[0]:
                    en = (c, n, geri)
        if en is None:                                            # basladigi yerin gerisi: haritadan onceki seritler (Beyin._geri_izi gibi, en cok 60 m)
            a, top = iz[0], 0.0
            on = a[0]
            top += P[on].s[a[1]]
            while top < 60 and G.once[on]:
                on = min(G.once[on], key=lambda z: abs(math.remainder(P[z].aci[0] - P[on].aci[-1], 2 * math.pi)))
                top += P[on].uz
                r2 = s._izle((on, 0), hedefler, V, S, engel, risk)
                if r2:
                    en = (0, -1, geri + top)
                    p, i = on, 0
                    break
            if en is None:
                return {"vardi": 0, "sure": CEZA_SN, "yol": m, "cikmaz": cikmaz, "neden": "yol yok"}
            iz = [(p, i)]
        else:
            p, i = iz[en[1]]
            iz = iz[:en[1] + 1]
        t += en[2] / V_GERI + 3.0
        m += en[2]
    return {"vardi": 0, "sure": CEZA_SN, "yol": m, "cikmaz": cikmaz, "neden": "sure doldu"}


def karar_c2(rng, ornek=40, cesit=True):
    """Risk katsayisini benzetimle secer: inanctan dunyalar cek, her lam ile yolculugu benzet, ortalamasi en kisa olani kullan."""
    def f(s, konum, hedefler):
        I = s.I
        acik = np.nonzero(I.gor == -1)[0]
        aday = {}
        for l in LAMLAR:                                          # ayni rotayi veren lam'lari bir kez dene
            s.lam = l
            r = s.rota(konum, hedefler)
            if r:
                aday.setdefault(tuple(r["parcalar"]), l)
        if len(aday) < 2:
            s.lam = TABAN
            return
        n = I.P.copy()
        top = {l: 0.0 for l in aday.values()}
        for _ in range(ornek):
            yik = rng.random(len(n)) < n
            kap = np.zeros(len(I.yer), bool)
            kap[acik] = yik[I.b[acik]] & (rng.random(len(acik)) < I.pi[acik])
            kap[I.gor == 1] = True
            for l in top:                                         # ilk rota l ile secilir, yolda engel cikarsa TABAN ile surer
                k = kopya(s, l)
                top[l] += surus(k, kap, konum, hedefler, karar=ilk_sonra_taban(l))["sure"]
        s.lam = min(top, key=lambda l: (top[l], abs(l - 1)))
    return f


def ilk_sonra_taban(l):
    n = [0]

    def f(s, konum, hedefler):
        s.lam = l if n[0] == 0 else TABAN
        n[0] += 1
    return f


def kopya(s, lam):
    k = OlasilikServisi.__new__(OlasilikServisi)
    k.__dict__.update(s.__dict__)
    k.I, k.lam, k.kapali, k._V, k.sayac = s.I.kopya(), lam, {p: list(v) for p, v in s.kapali.items()}, {}, 0
    return k


def cift(d, tohum, en_az=500.0, en_cok=1800.0):
    """A (parca, sira), hedefler. Gercekte (kapalilar bilinerek) gidilebilen, projenin sahasinda rastgele bir cift."""
    h, _, G = graf()
    rng = np.random.default_rng(tohum * 31 + 5)
    s = servis_yap("d_gercegi_bilen", d)
    kap = {(p, i) for y in s.I.yer if d.kapali[y.no] for p, i in y.nokta}
    L = [p for p in h.parcalar if not p.kavsak and p.uz > 25]
    for _ in range(3000):
        a, b = L[int(rng.integers(len(L)))], L[int(rng.integers(len(L)))]
        i, j = len(a.s) // 2, len(b.s) // 2
        if not 300 < math.dist(a.xy[i], b.xy[j]) < 1300 or any(q in (a.no, b.no) for q, _ in kap):
            continue
        H = s.hedefler(*b.xy[j], b.aci[j])
        r = s.rota((a.no, i), H)
        if r is None:
            continue
        uz = sum(h.parcalar[q].uz for q in r["parcalar"])
        if en_az < uz < en_cok:
            return (a.no, i), H, uz
    raise RuntimeError("cift yok")


def tek(a):
    tohum, ad, kes, bul, yontemler, sanilan = a[:6]
    d = W.uret(tohum, kes, bul, pi_gercek=a[6] if len(a) > 6 else None)
    A, H, uz = cift(d, tohum)
    R = []
    for y in yontemler:
        t0 = time.time()
        s = servis_yap(y, d, *(sanilan or (None, None)))
        r = surus(s, d.kapali, A, H, karar=karar_c2(np.random.default_rng(tohum)) if y.startswith("c2") else None)
        R.append(dict(oran=ad, kesinlik=kes, bulma=bul, tohum=tohum, yontem=y, vardi=r["vardi"], sure_sn=round(r["sure"], 1), yol_m=round(r["yol"]), cikmaz=r["cikmaz"], neden=r["neden"], en_kisa_m=round(uz), islem_sn=round(time.time() - t0, 2)))
    return R


ALAN = ["sinav", "oran", "kesinlik", "bulma", "sanilan", "tohum", "yontem", "vardi", "sure_sn", "yol_m", "cikmaz", "neden", "en_kisa_m", "islem_sn"]


def tablo(R, baslik=""):
    for ad in dict.fromkeys(r["oran"] for r in R):
        q = [r for r in R if r["oran"] == ad]
        Y = list(dict.fromkeys(r["yontem"] for r in q))
        S = {y: np.array([float(r["sure_sn"]) for r in sorted((r for r in q if r["yontem"] == y), key=lambda r: int(r["tohum"]))]) for y in Y}
        print("\n**%s%s** (n=%d)\n\n| Yöntem | Vardı | Ortalama süre (sn) | Ortanca | En kötü %%10 | Çıkmaz / yolculuk | a'ya göre fark (sn, %%95) | b2'ye göre fark (sn, %%95) |\n|---|---|---|---|---|---|---|---|" % (baslik, ad, len(S[Y[0]])))
        for y in Y:
            z, s = [r for r in q if r["yontem"] == y], S[y]
            f = lambda b: "–" if b not in S or b == y else "%+.0f (%+.0f … %+.0f)" % ortalama_ga(s - S[b])
            print("| %s | %s | %.0f | %.0f | %.0f | %.2f | %s | %s |" % (y, oran(sum(int(r["vardi"]) for r in z), len(z)), s.mean(), np.median(s), np.sort(s)[-max(1, len(s) // 10):].mean(), np.mean([int(r["cikmaz"]) for r in z]), f("a_uydu_yok"), f("b2_s7_yedekli")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ne", choices=["gelistirme", "sinav", "egri", "yanlis_oran", "pi"])
    ap.add_argument("ilk", type=int)
    ap.add_argument("adet", type=int)
    ap.add_argument("--sinav", type=int, default=0)
    ap.add_argument("--yontem", default="")
    a = ap.parse_args()
    if (a.ilk >= 1000) != bool(a.sinav):
        sys.exit("Tohum 1000+ yalniz --sinav ile kosulur; gelistirme 0-99")
    T = range(a.ilk, a.ilk + a.adet)
    Y = tuple(a.yontem.split(",")) if a.yontem else YONTEM
    if a.ne == "egri":
        Y = tuple(a.yontem.split(",")) if a.yontem else ("a_uydu_yok", "b2_s7_yedekli", "c1_beklenen", "d_gercegi_bilen")
        is_ = [(t, "%.2f" % q, max(q, 0.035), q, Y, None) for q in (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.65, 0.8, 0.9, 1.0) for t in T]
    elif a.ne == "pi":                                            # kamyon %50 saniyor; gercekte yikik bina yolu daha az ya da cok kapatiyor
        Y = ("a_uydu_yok", "b2_s7_yedekli", "c1_beklenen")
        is_ = [(t, "%s, gerçekte %%%d kapatıyor (kamyon %%50 sanıyor)" % (ad, 100 * q), *o, Y, None, q) for ad, o in W.ORAN.items() for q in (0.25, 0.5, 0.75) for t in T]
    elif a.ne == "yanlis_oran":
        is_ = [(t, "%s dünyası, kamyon %s sanıyor" % (ad, ob), *W.ORAN[ad], Y, W.ORAN[ob]) for ad, ob in (("maras", "islahiye"), ("islahiye", "maras")) for t in T]
    else:
        is_ = [(t, ad, *o, Y, None) for ad, o in W.ORAN.items() for t in T]
    W.yerler(), graf()                                            # cocuk surecler hazir alsin
    t0 = time.time()
    with ProcessPoolExecutor(int(os.environ.get("SUREC", 14))) as e:
        R = [r for q in e.map(tek, is_, chunksize=4) for r in q]
    yol = os.path.join(KOK, "sonuclar", {"sinav": "uydu_yarisi", "egri": "uydu_dogruluk_egrisi", "yanlis_oran": "uydu_yanlis_oran", "pi": "uydu_pi_duyarlilik"}.get(a.ne, "") + ".csv") if a.sinav else os.path.join(KOK, "logs", "uydu_%s.csv" % a.ne)
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ALAN, extrasaction="ignore")
        w.writeheader()
        for r in R:
            w.writerow({**r, "sinav": a.sinav or ""})
    tablo(R)
    print("%.0f sn | %s" % (time.time() - t0, yol))


if __name__ == "__main__":
    main()
