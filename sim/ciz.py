"""Kosu cizimi: PNG ozet ve MP4 video (outputs/sim/, git disi).

python -m sim.ciz enkaz 1 [--video]"""
import os
import sys

import cv2
import numpy as np

from sim import kosu, senaryo
from sim.arac import kose
from sim.dunya import _parcalar

RENK = {"bina": (150, 150, 158), "enkaz": (40, 90, 170), "arac": (170, 120, 60), "insan": (60, 60, 230)}      # BGR


class Tuval:
    def __init__(self, x0, y0, x1, y1, px):
        self.x0, self.y1, self.px = x0, y1, px
        self.r = np.full((int((y1 - y0) * px), int((x1 - x0) * px), 3), 235, np.uint8)

    def n(self, xy):
        xy = np.asarray(xy, float)
        return np.round(np.column_stack([(xy[:, 0] - self.x0) * self.px, (self.y1 - xy[:, 1]) * self.px]) * 16).astype(np.int32)

    def alan(self, p, renk):
        for g in _parcalar(p):
            cv2.fillPoly(self.r, [self.n(g.exterior.coords)] + [self.n(i.coords) for i in g.interiors], renk, cv2.LINE_AA, 4)

    def cizgi(self, xy, renk, kal=2):
        if len(xy) > 1:
            cv2.polylines(self.r, [self.n(xy)], False, renk, kal, cv2.LINE_AA, 4)


def zemin(s, kutu, px):
    t = Tuval(*kutu, px)
    t.alan(s.dunya.yol, (205, 205, 205))
    for e in s.dunya.engeller:
        t.alan(e.sekil, RENK[e.tur])
    return t


def ozet(s, r, yol, px=5):
    x0, y0, x1, y1 = s.dunya.yol.bounds
    t = zemin(s, (x0 - 15, y0 - 15, x1 + 15, y1 + 15), px)
    for i, q in enumerate(r["rotalar"]):
        t.cizgi(q["ref"], [(200, 140, 40), (60, 160, 60), (170, 60, 170)][i % 3], 2)
    t.cizgi(np.array([[k["x"], k["y"]] for k in r["kayit"]]), (30, 30, 200), 2)
    for k in r["kayit"][:: max(1, len(r["kayit"]) // 60)]:
        cv2.polylines(t.r, [t.n(kose(k["x"], k["y"], k["yon"]))], True, (30, 30, 200), 1, cv2.LINE_AA, 4)
    for b in r["bildirimler"]:
        c = t.n([[b["x"], b["y"]]])[0] // 16
        cv2.drawMarker(t.r, tuple(int(v) for v in c), (0, 0, 255), cv2.MARKER_TILTED_CROSS, 30, 5)
    cv2.imwrite(yol, t.r)


def video(s, r, yol, yari=32.0, px=11, hiz=2):
    """Kamyonu izleyen kare; hiz: kac tarama atlanir (10 Hz tarama, 20 kare/s)."""
    x0, y0, x1, y1 = s.dunya.yol.bounds
    taban = zemin(s, (x0 - 45, y0 - 45, x1 + 45, y1 + 45), px)
    n = int(2 * yari * px) // 2 * 2
    w = cv2.VideoWriter(yol, cv2.VideoWriter_fourcc(*"mp4v"), 20, (n, n))
    for k in r["kayit"][::hiz]:
        cx, cy = taban.n([[k["x"], k["y"]]])[0] // 16
        a, b = int(np.clip(cx - n // 2, 0, taban.r.shape[1] - n)), int(np.clip(cy - n // 2, 0, taban.r.shape[0] - n))
        t = Tuval(0, 0, 1, 1, px)
        t.r = taban.r[b:b + n, a:a + n].copy()
        t.x0, t.y1 = taban.x0 + a / px, taban.y1 - b / px
        for h in s.dunya.hareketli:
            t.alan(h.sekil(k["t"]), RENK[h.tur])
        if k["nokta"] is not None:
            p = k["nokta"]; p = p[p[:, 2] > 0.25][::3]
            c, q = np.cos(k["yon"]), np.sin(k["yon"])
            for u in t.n(p[:, :2] @ np.array([[c, q], [-q, c]]) + [k["x"], k["y"]]) // 16:
                cv2.circle(t.r, tuple(int(v) for v in u), 1, (0, 140, 255), -1)
        t.cizgi(r["rotalar"][k["rota"] - 1]["ref"], (200, 140, 40), 1)
        if k["plan"] is not None:
            t.cizgi(k["plan"], (60, 170, 60), 3)
        t.alan(__import__("shapely").Polygon(kose(k["x"], k["y"], k["yon"])), (40, 40, 190))
        ad = {"SUR": "suruyor", "PARCA": "manevra / geri", "VARDI": "vardi", "CARESIZ": "acik rota yok"}[k["durum"]]
        cv2.putText(t.r, "{:.0f} s  {:.0f} km/sa  {}  kapali bildirimi: {}".format(k["t"], abs(k["v"]) * 3.6, ad, k["bildirim"]), (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2, cv2.LINE_AA)
        w.write(t.r)
    w.release()


def main():
    aile, tohum = sys.argv[1], int(sys.argv[2])
    s = senaryo.AILE[aile](tohum)
    r = kosu.kos(s.G, s.dunya, s.bas, s.hedef, s.poz, tohum=tohum, yol=s.yol, kayit=True)
    os.makedirs("outputs/sim", exist_ok=True)
    ozet(s, r, f"outputs/sim/{s.ad}.png")
    if "--video" in sys.argv:
        video(s, r, f"outputs/sim/{s.ad}.mp4")
    print(s.ad, senaryo.degerlendir(s, r), r["olaylar"])


if __name__ == "__main__":
    main()
