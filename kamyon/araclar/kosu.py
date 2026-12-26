"""Bir yolculugu kosar ve HAKEM olarak olcer. Hakem gercek engelleri bilir, beyin bilmez."""
import math
import numpy as np
from beyin.anlat import anlat

YOL_DISI_SINIR = 0.5
VARIS_YARI = 6.0


def kos(sim, beyin, sure_sinir=600.0, kayit=None, adim_say=2, hata=None):
    """-> sonuc sozlugu. kayit: liste verilirse her adim_say adimda durum eklenir (video icin).
    hata: konum hatasi (araclar.konum_hatasi); yalniz BEYIN hatali konumu gorur, asagidaki butun olcumler gercek konumladir."""
    B = beyin.arac.cevre(0.5)
    yol, onceki, en_disari, n, neden = 0.0, None, -9.0, 0, ""
    sapma = []
    bittikten = 0
    if kayit is not None:
        beyin.ilk_kapali = {p: list(i) for p, i in beyin.servis.kapali.items()}      # panel icin: uydunun basta kapali/belirsiz dedikleri
        beyin.ilk_ceza = dict(beyin.servis.ceza)
    while True:
        g = sim.gozlem()
        k = beyin.adim(hata(g) if hata else g)
        sim.uygula(k)
        if onceki is not None:
            yol += math.hypot(g.x - onceki[0], g.y - onceki[1])
        onceki = (g.x, g.y)
        c, s = math.cos(g.aci), math.sin(g.aci)
        d = float(beyin.h.disari(np.c_[g.x + B[:, 0] * c - B[:, 1] * s, g.y + B[:, 0] * s + B[:, 1] * c]).max())
        en_disari = max(en_disari, d)
        if beyin.yol is not None and not beyin.bitti:
            i = beyin.surucu.i
            sapma.append(abs(float(np.hypot(*(beyin.yol.xy[i] - (g.x, g.y))))))
        if kayit is not None and n % adim_say == 0:
            kayit.append({"t": g.t, "x": g.x, "y": g.y, "aci": g.aci, "hiz": g.hiz, "durum": beyin.durum, "engel": beyin.algi.engel,
                          "yol": beyin.yol, "lidar": g.lidar, "cumle": anlat(beyin, g), "kalan": float(beyin.yol.uz - beyin.yol.s[beyin.surucu.i]) if beyin.yol is not None and beyin.surucu.yol is beyin.yol else 0.0,
                          "kapali": [(b["x"], b["y"]) for b in beyin.servis.bildirimler]})
        n += 1
        if sim.carpti:
            neden = "carpma"
            break
        if d > YOL_DISI_SINIR:
            neden = "yol disi"
            break
        if beyin.bitti:
            bittikten += 1
            if abs(g.hiz) < 0.05 and bittikten > 10:
                neden = beyin.durum
                break
        if g.t > sure_sinir:
            neden = "sure doldu"
            break
    vardi = neden == "BITTI" and math.hypot(g.x - beyin.hedef[0], g.y - beyin.hedef[1]) <= VARIS_YARI
    return {"vardi": int(vardi), "carpti": int(sim.carpti), "yol_disi": int(d > YOL_DISI_SINIR), "sure_sn": round(g.t, 1), "yol_m": round(yol, 1),
            "en_yakin_m": round(sim.en_yakin, 2) if sim.en_yakin < 1e6 else "", "en_cok_tasma_m": round(en_disari, 2),
            "sapma_p95_m": round(float(np.percentile(sapma, 95)), 2) if sapma else "", "bildirim": len(beyin.servis.bildirimler),
            "bitis": neden if neden != "BITTI" or vardi else "yanlis yer"}
