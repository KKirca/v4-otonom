"""Hafif simulatorde gosterim: S1, S2, S3'ten birer yolculuk ve Maras zinciri; kus bakisi video.   ./py -m araclar.goster [S1|S2|S3|maras ...]"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from beyin.haritalar import KOK

ORNEK = {"S1": 1001, "S2": 1001, "S3": 1001}
AD = {"S1": "S1: A'dan B'ye sürüş", "S2": "S2: engelin yanından geçme", "S3": "S3: kapalı yol, bildirim, yeni rota", "maras": "Kahramanmaraş: kapalı yol, yeni rota"}


def tek(k):
    from araclar.ciz import video
    from araclar.kosu import kos
    from beyin.arac import AracOlcu
    from beyin.haritalar import yukle
    from beyin.karar import Beyin
    from sim_hafif.sim import HafifSim
    kayit = []
    if k == "maras":
        from araclar import maras as M, zincir as Z
        arac, h = Z.CARLA_ARAC, yukle("maras")
        A, B, _, _, Y, _ = Z.ab(arac)
        sn = {"A": A, "B": B, "engeller": M.enkaz() + [Z.engel(1, Y[1])[0]]}
        b = Beyin(h, arac, B, servis=M.servis(arac=arac))
    else:
        from araclar.senaryo import senaryo
        arac = AracOlcu()
        sn = senaryo(k, ORNEK[k], arac=arac)
        h = yukle(sn["harita"])
        b = Beyin(h, arac, sn["B"])
    r = kos(HafifSim(arac, *sn["A"], engeller=sn["engeller"], tohum=1), b, kayit=kayit, sure_sinir=900)
    yol = os.path.join(KOK, "videolar", "%s_hafif.mp4" % k)
    video(yol, kayit, h, arac, sn, AD[k])
    return "%-6s vardı=%d süre=%.0f sn yol=%.0f m çarpma=%d  -> %s" % (k, r["vardi"], r["sure_sn"], r["yol_m"], r["carpti"], yol)


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as h:
        for s in h.map(tek, sys.argv[1:] or list(AD)):
            print(s, flush=True)
