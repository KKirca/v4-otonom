"""Yolculuk kaydi: panelin oynattigi dosya (panel/kayitlar/*.json). CARLA olmadan da oynar.

  ./py -m araclar.kayit                 uc ornek kayit uretir (hafif simulator)
Icerik: yollar, uydunun kapali/belirsiz dedikleri, yikik binalar, engeller, rotalar, 5 kare/sn durum, 2,5 kare/sn lidar, olaylar.
"""
import json
import os
import sys
import numpy as np
from beyin.haritalar import KOK

KLASOR = os.path.join(KOK, "panel", "kayitlar")
OLAY = {"yeni_rota": "Yeni rota alındı", "gecis": "Engelin yanından geçiliyor", "bak": "Durdu, bakıyor", "kapali_bildirildi": "Yol kapalı, bildirildi", "geri": "Geri çıkıyor", "biraz_geri": "Biraz geri çekiliyor",
        "geride_engel": "Geride engel var", "son_an_freni": "Son an freni", "lidar_yok": "Sensör verisi kesildi", "lidar_geldi": "Sensör geri geldi", "BITTI": "Hedefe vardı", "YOL_YOK": "Açık yol kalmadı",
        "acik_yol_yok": "Açık yol bulunamadı", "TAKILDI": "Takıldı", "kapali_bildirim_yok": "Yol kapalı (bildirim kapalı)", "insan": "Yolda insan var, bekliyor", "arac": "Yolda araç var, bekliyor", "yol_bosaldi": "Yol boşaldı, devam", "alcak_engel": "Alçak engel gördü", "uzun_durdu": "Uzun durdu, yeniden değerlendiriyor"}
y1 = lambda A: np.round(np.asarray(A, float), 1).tolist()


def _yollar(h):
    """Serit parcalari: 3 m'de bir nokta, genislik."""
    L = []
    for p in h.parcalar:
        i = np.unique(np.r_[np.arange(0, len(p.xy), 3), len(p.xy) - 1])
        L.append([round(p.gen, 1), int(p.kavsak), y1(p.xy[i])])
    return L


def hazirla(kayit, h, arac, b, engeller, baslik, video=None, yikik=(), isaret=(), risk=None):
    """kayit: kos(..., kayit=liste). -> sozluk"""
    s, rot, son, K, L = b.servis, [], None, [], []
    kap0 = getattr(b, "ilk_kapali", None) or {}
    for n, q in enumerate(kayit):
        if q["yol"] is not son:
            son = q["yol"]
            rot.append(y1(son.xy[::8]) if son is not None else [])
        if n % 2 == 0:
            K.append([round(q["t"], 1), round(q["x"], 2), round(q["y"], 2), round(q["aci"], 3), round(q["hiz"] * 3.6, 1), len(rot) - 1, round(q.get("kalan", 0)), *q.get("cumle", ("", "", ""))])
        if n % 4 == 0 and q.get("lidar") is not None and len(q["lidar"]):
            P = q["lidar"]
            L.append([round(q["t"], 1), y1(P[np.linspace(0, len(P) - 1, min(len(P), 160)).astype(int)])])
    return {"baslik": baslik, "arac": [arac.uzunluk, arac.genislik, arac.arka], "yollar": _yollar(h), "kapali": {str(p): i for p, i in kap0.items()}, "belirsiz": sorted(getattr(b, "ilk_ceza", None) or {}),
            "risk": risk or [], "yikik": [y1(p) for p in yikik], "isaret": [y1(p) for p in isaret], "engeller": [y1(e) for e in engeller], "B": [round(float(v), 2) for v in b.hedef], "rotalar": rot, "kareler": K, "lidar": L,
            "olaylar": [[round(o["t"], 1), "Rota alındı, yola çıktı" if i == 0 and o["olay"] == "yeni_rota" else OLAY.get(o["olay"], o["olay"]), o["olay"]] for i, o in enumerate(b.olay)],
            "bildirimler": [[q["zaman_sn"], q["x"], q["y"], q["kalan_bosluk_m"]] for q in s.bildirimler], "video": video}


def yaz(yol, *a, **k):
    d = hazirla(*a, **k)
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    with open(yol + ".gecici", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(yol + ".gecici", yol)
    return d


class Canli(list):
    """kos(..., kayit=Canli(...)): yolculuk surerken her 2 sn'de bir logs/canli.json yazar; panel 'Canlı yolculuk' olarak gosterir."""

    def __init__(self, h, arac, b, engeller, baslik, **k):
        super().__init__()
        import time
        self.a, self.k, self.son, self.no = (h, arac, b, engeller, baslik), k, 0.0, time.time()

    def append(self, q):
        import time
        super().append(q)
        if time.time() - self.son > 2.0:
            self.yaz()
            self.son = time.time()

    def yaz(self):
        d = hazirla(self, *self.a, **self.k)
        d["no"] = self.no
        y = os.path.join(KOK, "logs", "canli.json")
        with open(y + ".gecici", "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(y + ".gecici", y)


def _ornek(k):
    from beyin.arac import AracOlcu
    from beyin.ayar import TUR2
    from beyin.haritalar import yukle
    from beyin.karar import Beyin
    from sim_hafif.sim import HafifSim
    from araclar.kosu import kos
    K = []
    if k in ("gecis", "kapali"):
        from araclar.senaryo import senaryo
        arac, (a, t) = AracOlcu(), {"gecis": ("S2", 1), "kapali": ("S3", 3)}[k]
        sn = senaryo(a, t, arac=arac)
        h, E, A = yukle(sn["harita"]), sn["engeller"], sn["A"]
        b, ad, ek = Beyin(h, arac, sn["B"], ayar=TUR2), {"gecis": "Türkoğlu: engelin yanından geçiş", "kapali": "Türkoğlu: kapalı yol, yeni rota"}[k], {}
    else:
        from araclar import dunya as W, uydu_surus as US, uydu_yarisi as U
        from araclar.zincir import CARLA_ARAC as arac
        d = W.uret(9, *W.ORAN["maras"])
        A_, H, _ = U.cift(d, 9)
        h, E = yukle("maras"), US.engeller(d)
        b, A, s = US.beyin_yap(d, "c1_beklenen", A_, H, 9)
        B, p = W.binalar(), s.I.p()
        ek = dict(yikik=[np.array(B[i].exterior.coords)[:-1] for i in np.nonzero(d.yikik)[0]], isaret=[np.array(B[i].exterior.coords)[:-1] for i in np.nonzero(d.isaret)[0]],
                  risk=[[round(q.x, 1), round(q.y, 1), round(float(p[q.no]), 2)] for q in s.I.yer if p[q.no] > 0.08])
        ad = "Kahramanmaraş: uydu yanılabilir, kamyon olasılıkla karar veriyor"
    r = kos(HafifSim(arac, *A, engeller=E, tohum=1), b, kayit=K, sure_sinir=1200)
    yaz(os.path.join(KLASOR, "%s.json" % k), K, h, arac, b, E, ad, **ek)
    return "%s: %s, %.0f sn, %d kare" % (k, r["bitis"], r["sure_sn"], len(K))


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(3) as e:
        for q in e.map(_ornek, sys.argv[1:] or ["gecis", "kapali", "maras"]):
            print(q)
