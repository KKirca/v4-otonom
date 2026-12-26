"""Asama 6-7: uydu -> hasar -> rota -> kamyon. Kahramanmaras'ta ayni A-B yolculugu.

  ./py -m araclar.zincir            hafif simulatorde: engelsiz + 5 engel x (bildirim acik / kapali) -> sonuclar/zincir_hafif.csv
Uydunun gormedigi engelleri BIZ KOYARIZ. Hasar isaretleri model sonucu, enkaz varsayimdir.
"""
import csv
import functools
import json
import math
import os
import sys
import numpy as np
from araclar import maras as M
from beyin.arac import AracOlcu
from beyin.haritalar import KOK, yukle
from beyin.karar import Beyin, YAN_PAY

UZUN = AracOlcu()                                    # 8 m'lik kamyon
CARLA_ARAC = AracOlcu(5.204, 2.627, 2.665, 1.396)    # CARLA'da olculen kamyon (carlacola); iki simulatorde de bu kullanilir
YER = (0.2, 0.35, 0.5, 0.65, 0.8)      # engellerin uydu rotasindaki yeri (oran); kosulardan once secildi


def _uygun(h, x, y, a):
    from shapely.geometry import Polygon
    g = Polygon(UZUN.kose(x, y, a)).buffer(1.0)
    return not any(g.intersects(Polygon(e)) for e in M.enkaz())


def _rota(h, arac, A, B):
    b = Beyin(h, arac, B, servis=M.servis(arac=arac))
    return b._ana_yol(A)


@functools.lru_cache(maxsize=2)
def ab(arac=CARLA_ARAC):
    """A-B ve uzerindeki 5 engel yeri. Once projenin kendi A ve B'si (kutunun %15 icerisi), olmazsa sabit tohumla rastgele ciftler.
    Sart: uydu rotasi surulebilir ve uzerinde baska yolu olan 5 engel yeri var. -> A, B, yol, nasil, yerler, atlanan"""
    h, D = yukle("maras"), M.uydu_yollari()
    P = [M.metre([q[1], q[0]])[0] for q in (D["A"], D["B"])]
    aday = []
    for s_, t_ in ((0, 1), (1, 0)):
        i0, i1 = h.agac.query(P[s_], k=60)[1], h.agac.query(P[t_], k=60)[1]
        for i in i0[::12]:
            for j in i1[::12]:
                if not (h.Nk[i] or h.Nk[j]):
                    aday.append([(float(h.N[q][0]), float(h.N[q][1]), float(h.Naci[q])) for q in (i, j)] + ["projenin A-B noktalari" + (" (B'den A'ya)" if s_ else "")])
    rng = np.random.default_rng(46)
    from araclar.senaryo import _yer
    for _ in range(300):
        A, B = _yer(h, rng, True), _yer(h, rng)
        if math.dist(A[:2], B[:2]) > 400:
            aday.append([A, B, "rastgele cift (tohum 46)"])
    neden = {}
    for A, B, ad in aday:
        if not (_uygun(h, *A) and _uygun(h, *B)):
            neden[ad] = neden.get(ad, "") or "enkazin icinde"
            continue
        y = _rota(h, arac, A, B)
        if not y:
            neden[ad] = "surulebilir rota yok"
            continue
        if not 600 < y[0].uz < 1600:
            neden[ad] = "rota %.0f m (600-1600 disinda)" % y[0].uz
            continue
        Y, atla = _yerler(h, arac, A, B, y[0])
        if len(Y) == 5:
            return A, B, y[0], ad + "".join("; %s olmadi: %s" % q for q in neden.items() if q[0] != ad), Y, atla
        neden[ad] = "baska yolu olan engel yeri %d < 5" % len(Y)
    raise RuntimeError("Maras'ta A-B bulunamadi %s" % neden)


def _yerler(h, arac, A, B, yol):
    """Uydu rotasi uzerinde 5 yer. Baska yol kalmayan nokta atlanir: orada iki secenek de durmak zorunda, fark olculemez."""
    from araclar.senaryo import yol_araligi
    Y, atla = [], 0
    for o in YER:
        bas = o * yol.uz
        for k in range(12):                                       # orandan baslayip 10 m'lik adimlarla iki yana
            s = bas + 10 * ((k + 1) // 2) * (-1) ** k
            if not 40 < s < yol.uz - 30 or any(abs(s - q[4]) < 40 for q in Y):
                continue
            i = int(np.searchsorted(yol.s, s))
            q = h.bul(*yol.xy[i], yol.aci[i], kavsak=False, yari=2.5)
            if q is None:
                continue
            p = h.parcalar[q[0]]
            if p.s[q[1]] < 10 or p.uz - p.s[q[1]] < 6:
                continue
            x, y, a = float(p.xy[q[1]][0]), float(p.xy[q[1]][1]), float(p.aci[q[1]])
            rr, l = yol_araligi(h, x, y, a)
            if l - rr > 16:
                continue
            b = Beyin(h, arac, B, servis=M.servis(arac=arac))
            b.servis.noktayi_kapat(x, y, a)
            if b._ana_yol(A) is None:
                atla += 1
                continue
            Y.append((x, y, a, (rr, l), s))
            break
    return Y, atla


def engel(no, yer):
    from araclar.senaryo import TURLER, engel_yap
    x, y, a, (r, l), _ = yer
    tur = list(TURLER)[no % len(TURLER)]
    return engel_yap(np.random.default_rng(100 + no), x, y, a, r - 0.2, l + 0.2, tur), tur


ALAN = ["engel_no", "engel_turu", "uydu_bilgisi", "bildirim_ve_yeni_rota", "vardi", "sure_sn", "yol_m", "carpti", "yol_disi", "en_cok_tasma_m", "en_yakin_m", "belirsiz_yol_m", "kapali_yol_m", "bitis", "olaylar"]


def yol_sinifi_m(iz):
    """Gecilen izin uydu sinifina gore uzunlugu: 'belirsiz' ve 'kapali' yolda gidilen metre."""
    h = yukle("maras")
    _, _, sinif, _ = M.uydu_bilgisi()
    P = np.array(iz)
    d = np.r_[0, np.hypot(*np.diff(P, axis=0).T)]
    _, i = h.agac.query(P)
    s = sinif[i]
    return round(float(d[[q == "belirsiz" for q in s]].sum())), round(float(d[[q in ("model", "kapali", "fay") for q in s]].sum()))


def tek(a):
    no, acik, uydu = a
    from araclar.kosu import kos
    from sim_hafif.sim import HafifSim
    h, arac = yukle("maras"), CARLA_ARAC
    A, B, yol, _, Y, _ = ab(arac)
    E, tur, ek = list(M.enkaz()), "yok", []
    if no >= 0:
        e, tur = engel(no, Y[no])
        ek = [e]
    bd = os.path.join(KOK, "logs", "bildirim_maras_%d_%d%d.jsonl" % (no + 1, acik, uydu))
    if os.path.exists(bd):
        os.remove(bd)
    sv = M.servis(bd, arac)
    if not uydu:                                                  # uydu bilgisi olmasaydi: kapali yollari yalniz lidarla ogrenir
        sv.kapali, sv.ceza = {}, {}
    b = Beyin(h, arac, B, servis=sv, bildirim=bool(acik))
    kayit = []
    r = kos(HafifSim(arac, *A, engeller=E + ek, tohum=no + 50), b, kayit=kayit, sure_sinir=900)
    bel, kap = yol_sinifi_m([(k["x"], k["y"]) for k in kayit])
    r.update(engel_no=no + 1 if no >= 0 else "-", engel_turu=tur, uydu_bilgisi="var" if uydu else "yok", bildirim_ve_yeni_rota="açık" if acik else "kapalı", belirsiz_yol_m=bel, kapali_yol_m=kap,
             olaylar=" ".join("%s@%.0f" % (o["olay"], o["t"]) for o in b.olay))
    sn = {"A": A, "B": B, "engeller": E + ek}
    from araclar.ciz import ozet
    ozet(os.path.join(KOK, "logs", "zincir_%d_%d%d.png" % (no + 1, acik, uydu)), kayit, h, arac, sn, "Maraş engel %s, bildirim %s: %s" % (r["engel_no"], r["bildirim_ve_yeni_rota"], r["bitis"]))
    return r


def main():
    from concurrent.futures import ProcessPoolExecutor
    A, B, yol, nasil, Y, atla = ab()
    print("A-B:", nasil, "| uydu rotasi %.0f m | baska yolu olmadigi icin atlanan engel yeri: %d" % (yol.uz, atla))
    M.ciz(os.path.join(KOK, "videolar", "maras_rota.png"), rota=yol.xy[::4], engeller=[engel(i, q)[0] for i, q in enumerate(Y)])
    with ProcessPoolExecutor(6) as h:
        R = list(h.map(tek, [(-1, 1, 1), (-1, 1, 0)] + [(i, k, 1) for i in range(len(Y)) for k in (1, 0)]))
    with open(os.path.join(KOK, "sonuclar", "zincir_hafif.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ALAN, extrasaction="ignore")
        w.writeheader()
        w.writerows(R)
    for q in R:
        print({k: q.get(k) for k in ALAN})


if __name__ == "__main__":
    main()
