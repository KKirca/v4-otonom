"""Tanitim videosunun yolculugu: buyuk kamyon, Kahramanmaras, gercek uydu isaretleri; yolda once yanindan gecilebilen, sonra yolu kapatan bir engel (ikisini de BIZ KOYDUK).

  ./py -m araclar.tanitim_yolu        en iyi adayi secer -> logs/tanitim_yolu.json (hafif simulatorde sinanmis)
"""
import json
import math
import os
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from araclar import maras as M, zincir as Z
from araclar.dar_sokak import BUYUK
from beyin.haritalar import KOK, yukle

DOSYA = os.path.join(KOK, "logs", "tanitim_yolu.json")


def dene(t):
    from araclar.kosu import kos
    from araclar.senaryo import _engel_yeri, _yer, engel_yap, yol_araligi
    from beyin.ayar import TUR4
    from beyin.karar import Beyin
    from sim_hafif.sim import HafifSim
    h, rng = yukle("maras"), np.random.default_rng(t)
    for _ in range(60):
        A, B = _yer(h, rng, True), _yer(h, rng)
        if not 150 < math.dist(A[:2], B[:2]) or not (Z._uygun(h, *A) and Z._uygun(h, *B)):
            continue
        s = M.servis(arac=BUYUK)
        yer = h.bul(*A)
        r = yer and s.rota(yer, s.hedefler(*B))
        if not r or not 280 < r["uz"] < 900:
            continue
        y = Z._rota(h, BUYUK, A, B)
        if y:
            break
    else:
        return None
    Y, _ = Z._yerler(h, BUYUK, A, B, y[0])
    if not Y:
        return None
    k = Y[-1]
    if k[4] < 120:
        return None
    E = [engel_yap(np.random.default_rng(t + 1), *k[:3], k[3][0] - 0.2, k[3][1] + 0.2, "moloz")]
    # once gecilebilen engel: kapanan yerden onceki duz parcada, sag serit kapali
    g = None
    for i in np.nonzero((y[0].s > 45) & (y[0].s < k[4] - 55))[0][::20]:
        q = h.bul(*y[0].xy[i], y[0].aci[i], kavsak=False, yari=2.0)
        if q is None:
            continue
        p = h.parcalar[q[0]]
        if p.s[q[1]] < 14 or p.uz - p.s[q[1]] < 14:
            continue
        x, z, a = *map(float, p.xy[q[1]]), float(p.aci[q[1]])
        r_, l = yol_araligi(h, x, z, a)
        if l - r_ > 6.2:
            g = (x, z, a, r_, l)
            break
    if g:
        E.insert(0, engel_yap(np.random.default_rng(t + 2), *g[:3], g[3] - 0.2, g[4] - 4.35, "moloz"))
    b = Beyin(h, BUYUK, B, servis=M.servis(arac=BUYUK), ayar=TUR4)
    r = kos(HafifSim(BUYUK, *A, engeller=M.enkaz() + E, tohum=1), b, sure_sinir=500)
    o = [q["olay"] for q in b.olay]
    return dict(tohum=t, A=list(map(float, A)), B=list(map(float, B)), engel=[e.tolist() for e in E], gecilebilen=g and list(map(float, g)), kapali=[float(v) for v in (*k[:3], *k[3])], vardi=r["vardi"], sure=r["sure_sn"], yol=r["yol_m"], olaylar=o)


if __name__ == "__main__":
    from beyin.karar import donus_yasaklari
    donus_yasaklari(yukle("maras"), BUYUK), M.uydu_bilgisi()
    with ProcessPoolExecutor(5) as e:
        R = [r for r in e.map(dene, range(60)) if r]
    for r in R:
        print(r["tohum"], r["vardi"], r["sure"], r["yol"], r["olaylar"])
    iyi = [r for r in R if r["vardi"] and "gecis" in r["olaylar"] and "kapali_bildirildi" in r["olaylar"] and r["olaylar"].index("gecis") < r["olaylar"].index("kapali_bildirildi")] or [r for r in R if r["vardi"] and "kapali_bildirildi" in r["olaylar"]]
    if iyi:
        r = min(iyi, key=lambda q: abs(q["sure"] - 170) + 200 * ("gecis" not in q["olaylar"]))
        json.dump(r, open(DOSYA, "w"))
        print("SECILEN", r["tohum"], r["sure"], r["yol"], r["olaylar"])
