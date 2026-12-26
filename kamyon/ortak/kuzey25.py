"""Tur 4: bizim beyin, Kuzey'in 25 basit senaryosunda, KUZEY'IN kosucusu ve hakemiyle (dal kamyon-ortak, sim/ortak_kos.py; degistirilmedi).

  KUZEY_YOLU=veri/kuzey_ortak ./py -m ortak.kuzey25 --gelistirme gecme,kapali 0 10      (tohum 0-99)
  KUZEY_YOLU=veri/kuzey_ortak ./py -m ortak.kuzey25 --sinav 4000                        -> sonuclar/kuzey25.csv (bir kez)
Yalniz surucu sinifi bizimkiyle degistirilir. Kosucunun verdigi algilayicilara iki tane eklenir (ortak sinavdaki gibi; ilk rota da kosucunun verdigidir): yon (0,5 derece hatali) ve kaldirim noktalari.
"""
import argparse
import csv
import json
import math
import os
import sys
import numpy as np
from ortak.cekirdek import KOK, KUZEY

AYAR = os.environ.get("AYAR", "T4")
SON = []                                       # son kurulan gercek arac: yalniz algilayici benzetimi (yon, kaldirim) icin


class _Konum:
    z = (0.0, 0.0, 0.0)


class Bizim:
    """sim.surucu.Surucu ile ayni arayuz; icinde bizim beyin."""

    def __init__(self, G, bas, hedef, alan, poz, olcu=None, lidar_ileri=4.4, lidar_yukseklik=3.0, gnss=0.3, yol=None, son_care=False, bildir=None, hiz=None, yavas_hiz=None, **_):
        import ortak.bizim as O
        from beyin.arac import AracOlcu
        assert not son_care
        O.OLCU = AracOlcu(olcu.boy, olcu.en, olcu.dingil, olcu.arka, olcu.maks_direksiyon)
        self.E = [(u, v, float(d.get("width") or 7.0), d["geometry"].wkt) for u, v, d in G.edges(data=True)]
        sn = {"harita": None, "yol_wkt": HARITA[0].wkt, "yol_alani": HARITA[0], "G": {"nodes": {str(n): [d["x"], d["y"]] for n, d in G.nodes(data=True)}, "edges": self.E}, "hedef": hedef, "B_poz": None}
        self.yon_hata = math.radians(0.5) * np.random.default_rng(int(abs(poz[0] * 10)) + bas).choice([-1, 1])
        self.i = O.Bizim(sn, poz, ayar=AYAR, tohum=bas)
        self.arac, self.t = SON[-1], 0.0
        if yol:                                # kosucunun verdigi ilk rota: ilk "kapali" bildirimine kadar oteki sokaklar 50 kat uzun sayilir
            ust = {(a, b) for a, b in zip(yol[:-1], yol[1:])}
            h = self.i.h
            self.i.b.servis.ceza = {p.no: 50.0 for p in h.parcalar if not p.kavsak and tuple(self.E[p.anahtar[0]][:2]) not in ust}
        self.konum, self.plan, self.olaylar, self.bildir = _Konum(), None, [], bildir

    def adim(self, dt, v, donme, gnss=None, noktalar=None):
        a = self.arac
        self.i.gercek = (a.x, a.y, a.yon)
        if self.i.b.servis.ceza and self.i.b.servis.bildirimler:
            self.i.b.servis.ceza = {}
        k = self.i.adim(self.t, dt, gnss, v, donme, a.yon + self.yon_hata, noktalar)
        self.t += dt
        p = self.i.b.konum.poz
        self.konum.z = p if p else (a.x, a.y, a.yon)
        return float(k[0]), float(k[1])

    @property
    def durum(self):
        return {"VARDI": "VARDI", "YOL_YOK": "CARESIZ", "DURDU": "CARESIZ"}.get(self.i.durum, "SUR")

    @property
    def bildirimler(self):
        L = []
        for b in self.i.b.servis.bildirimler:
            for q in b["kapanan_yol"]:
                i = int(q.split("/")[0])
                if i < 10000:
                    L.append({"u": self.E[i][0], "v": self.E[i][1], "t": b["zaman_sn"], "x": b["x"], "y": b["y"]})
        self.olaylar = [{"olay": o["olay"], "t": o["t"]} for o in self.i.b.olay]
        return L

    @property
    def manevra_sayisi(self):
        return self.i.manevra


HARITA = [None]


def bir(s, **k):
    from sim import kosu, ortak, ortak_kos
    HARITA[0] = ortak.harita(s["harita"]["ad"])[1]
    if kosu.Surucu is not Bizim:
        asil = kosu.Arac

        def arac(*a, **m):
            SON.append(asil(*a, **m))
            return SON[-1]
        kosu.Surucu, kosu.Arac = Bizim, arac
    return ortak_kos.bir(s, bildirim_dosyasi=os.devnull)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gelistirme", nargs=3)
    ap.add_argument("--sinav", type=int)
    a = ap.parse_args()
    os.chdir(KUZEY)                            # onun kodu goreli yol kullanir (cache/)
    from sim import ortak_kos, ortak_senaryo
    if a.gelistirme:
        if int(a.gelistirme[2]) > 100:
            sys.exit("gelistirme tohumlari 0-99")
        S = [ortak_senaryo.uret(k, t) for k in a.gelistirme[0].split(",") for t in range(int(a.gelistirme[1]), int(a.gelistirme[2]))]
    else:
        S = [json.load(open("sim/senaryolar/%s_%d.json" % (k, t), encoding="utf-8")) for k, n in (("surus", 10), ("gecme", 10), ("kapali", 5)) for t in range(a.sinav, a.sinav + n)]
    c = os.path.join(KOK, "sonuclar", "kuzey25.csv")
    if a.sinav and os.path.exists(c):
        sys.exit("bir kez kosulur")
    R = ortak_kos.paralel(S, int(os.environ.get("SUREC", 12)), islev=bir)
    for k in dict.fromkeys(r["asama"] for r in R):
        q = [r for r in R if r["asama"] == k]
        print("%s: geçti %d/%d (eşik %s), vardı %d, çarpma %d, dar geçide giren %d" % (k, sum(r["gecti"] for r in q), len(q), ortak_kos.ESIK[k], sum(r["vardi"] for r in q), sum(bool(r["carpisma"]) for r in q), sum(bool(r["dar_denendi"]) for r in q)))
    if a.sinav:
        with open(c, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, ["asama"] + ortak_kos.SUTUN)
            w.writeheader()
            w.writerows({"asama": r["asama"], **ortak_kos.csv_satiri(r)} for r in R)


if __name__ == "__main__":
    main()
