"""Denetimden sonra eklenen olcumler (hafif simulator). Kod AYARLAMAK icin kullanilmadi, yalniz sinirlari gosterir.

  ./py -m araclar.ek_olcum uydu     24 rastgele A-B: uydu bilgisiyle / uydu bilgisi olmadan   -> sonuclar/uydu_farki_hafif.csv
  ./py -m araclar.ek_olcum konum    S2'de konum hatasi (sabit kayma)                          -> sonuclar/konum_hatasi_hafif.csv
  ./py -m araclar.ek_olcum bosluk   S2'de sinira yakin bosluklar                              -> sonuclar/sinir_bosluk_hafif.csv
  ./py -m araclar.ek_olcum eleme    S3 uretilirken "baska yol yok" diye elenen engel yerleri  -> sonuclar/s3_eleme.csv
"""
import csv
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from beyin.arac import AracOlcu
from beyin.haritalar import KOK, yukle
from beyin.karar import Beyin

UYDU_TOHUM, S_TOHUM = 7000, 8000


def uydu(t):
    from araclar import maras as M, zincir as Z
    from araclar.kosu import kos
    from araclar.senaryo import _yer
    from sim_hafif.sim import HafifSim
    h, arac, rng = yukle("maras"), Z.CARLA_ARAC, np.random.default_rng(UYDU_TOHUM + t)
    while True:
        A, B = _yer(h, rng, True), _yer(h, rng)
        if math.dist(A[:2], B[:2]) < 400 or not (Z._uygun(h, *A) and Z._uygun(h, *B)):
            continue
        y = Z._rota(h, arac, A, B)
        if y and 600 < y[0].uz < 1600:
            break
    r = {"tohum": UYDU_TOHUM + t}
    for ad in ("uydulu", "uydusuz"):
        s = M.servis(None, arac)
        if ad == "uydusuz":
            s.kapali, s.ceza = {}, {}
        q = kos(HafifSim(arac, *A, engeller=M.enkaz(), tohum=t), Beyin(h, arac, B, servis=s), sure_sinir=1500)
        r.update({ad + "_vardi": q["vardi"], ad + "_sure_sn": q["sure_sn"], ad + "_yol_m": q["yol_m"], ad + "_kapali_yola_girdi": q["bildirim"], ad + "_bitis": q["bitis"], ad + "_carpti": q["carpti"]})
    r["fark_sn"] = round(r["uydusuz_sure_sn"] - r["uydulu_sure_sn"], 1)
    return r


class Kayik:
    """Beyne kaymis konum verir; simulator ve olcum gercek konumda kalir."""

    def __init__(self, sim, dx, dy):
        self.s, self.dx, self.dy, self.tasma = sim, dx, dy, -9.0

    def __getattr__(self, a):
        return getattr(self.s, a)

    def gozlem(self):
        from dataclasses import replace
        g = self.s.gozlem()
        return replace(g, x=g.x + self.dx, y=g.y + self.dy)


def konum(a):
    kay, t = a
    from araclar.senaryo import senaryo
    from araclar.kosu import YOL_DISI_SINIR, kos
    from sim_hafif.sim import HafifSim
    arac = AracOlcu()
    sn = senaryo("S2", S_TOHUM + t, arac=arac)
    h, f = yukle(sn["harita"]), np.random.default_rng(t).uniform(0, 2 * math.pi)
    s = Kayik(HafifSim(arac, *sn["A"], engeller=sn["engeller"], tohum=t), kay * math.cos(f), kay * math.sin(f))
    C, asil = arac.cevre(0.5), s.s.uygula

    def uygula(k):
        asil(k)
        c, q = math.cos(s.s.aci), math.sin(s.s.aci)
        s.tasma = max(s.tasma, float(h.disari(np.c_[s.s.x + C[:, 0] * c - C[:, 1] * q, s.s.y + C[:, 0] * q + C[:, 1] * c]).max()))
    s.s.uygula = uygula
    import araclar.kosu as K
    K.YOL_DISI_SINIR = 99.0                                   # hakem kaymis konumu gorur; yol disini asagida GERCEK konumla olcuyoruz
    r = kos(s, Beyin(h, arac, sn["B"]))
    K.YOL_DISI_SINIR = YOL_DISI_SINIR
    dis = int(s.tasma > YOL_DISI_SINIR)
    return {"kayma_m": kay, "tohum": S_TOHUM + t, "carpti": r["carpti"], "gercek_tasma_m": round(s.tasma, 2), "yol_disi": dis, "basarili": int(r["vardi"] and not dis), "bitis": r["bitis"]}


def bosluk(a):
    b, t = a
    from araclar.kosu import kos
    from araclar.senaryo import engel_yap, senaryo
    from sim_hafif.sim import HafifSim
    arac = AracOlcu()
    sn = senaryo("S2", S_TOHUM + 100 + t, arac=arac)
    h, (r, l) = yukle(sn["harita"]), sn["kenar"]
    e = engel_yap(np.random.default_rng(t), *sn["engel_yeri"], r - 0.2, l - b, sn["tur"])
    B = Beyin(h, arac, sn["B"])
    q = kos(HafifSim(arac, *sn["A"], engeller=[e], tohum=t), B)
    return {"bosluk_m": b, "tohum": S_TOHUM + 100 + t, "yandan_gecti": int(q["vardi"] and not q["bildirim"]), "vardi": q["vardi"], "carpti": q["carpti"], "yol_disi": q["yol_disi"], "bitis": q["bitis"]}


def eleme(t):
    import araclar.senaryo as S
    n, asil = [0], S._engel_yeri

    def say(*a, **k):
        r = asil(*a, **k)
        n[0] += r is not None
        return r
    S._engel_yeri = say
    sn = S.senaryo("S3", S_TOHUM + 200 + t)
    S._engel_yeri = asil
    return {"tohum": S_TOHUM + 200 + t, "harita": sn["harita"], "denenen_yer": n[0], "baska_yol_yok_diye_elenen": n[0] - 1}


def main():
    ne = sys.argv[1]
    is_, ad = {"uydu": (range(24), "uydu_farki_hafif"), "konum": ([(k, t) for k in (0.0, 0.3, 0.6, 1.0) for t in range(20)], "konum_hatasi_hafif"),
               "bosluk": ([(b, t) for b in (3.0, 3.2, 3.35, 3.5) for t in range(20)], "sinir_bosluk_hafif"), "eleme": (range(40), "s3_eleme")}[ne]
    with ProcessPoolExecutor(10) as h:
        R = list(h.map(globals()[ne], is_))
    with open(os.path.join(KOK, "sonuclar", ad + ".csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, R[0])
        w.writeheader()
        w.writerows(R)
    if ne == "uydu":
        d = np.array([r["fark_sn"] for r in R if r["uydulu_vardi"] and r["uydusuz_vardi"]])
        print("uydulu vardi %d/%d, uydusuz %d/%d | sure farki (uydusuz - uydulu): ortanca %.0f, ortalama %.0f, en az %.0f, en cok %.0f sn | 30 sn'den cok kazanc %d, 30 sn'den cok kayip %d | kapali yola giren yolculuk: uydulu %d, uydusuz %d | carpma %d" % (
            sum(r["uydulu_vardi"] for r in R), len(R), sum(r["uydusuz_vardi"] for r in R), len(R), np.median(d), d.mean(), d.min(), d.max(), (d > 30).sum(), (d < -30).sum(),
            sum(r["uydulu_kapali_yola_girdi"] > 0 for r in R), sum(r["uydusuz_kapali_yola_girdi"] > 0 for r in R), sum(r["uydulu_carpti"] + r["uydusuz_carpti"] for r in R)))
    elif ne == "eleme":
        for m in ("izgara", "turkoglu"):
            q = [r for r in R if r["harita"] == m]
            print(m, "denenen", sum(r["denenen_yer"] for r in q), "elenen", sum(r["baska_yol_yok_diye_elenen"] for r in q))
    else:
        k0 = list(R[0])[0]
        for v in sorted({r[k0] for r in R}):
            q = [r for r in R if r[k0] == v]
            print(k0, v, {k: sum(r[k] for r in q) for k in q[0] if isinstance(q[0][k], int) and k != "tohum"}, "/", len(q))


if __name__ == "__main__":
    main()
