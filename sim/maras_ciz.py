"""Kahramanmaras'ta tek kosunun resmi, videosu ve olay kaydi (outputs/sim/, git disi).

LC_ALL=C python -m sim.maras_ciz 5 zincir [--video]"""
import json
import sys

import cv2
import numpy as np
from shapely.geometry import Polygon, box

from sim import maras, rota
from sim.arac import kose
from sim.ciz import RENK, Tuval

ROTA_RENK = [(200, 120, 20), (40, 150, 40), (170, 50, 170), (20, 150, 200), (120, 120, 0)]      # BGR


def zemin(kutu, px):
    dn, b = maras.D["dunya"], box(*kutu)
    t = Tuval(*kutu, px)
    y = dn.yol.intersection(b)
    for g in getattr(y, "geoms", [y]):
        if g.geom_type == "Polygon":
            t.alan(g, (205, 205, 205))
    for i in dn._agac.query(b, predicate="intersects"):
        t.alan(dn.engeller[i].sekil, RENK[dn.engeller[i].tur])
    return t


def ozet(r, G, yol, px=2):
    xy = np.vstack([[[k["x"], k["y"]] for k in r["kayit"]], *[q["ref"] for q in r["rotalar"]]])
    a, b = xy.min(0) - 40, xy.max(0) + 40
    t = zemin((*a, *b), px)
    for u, v, d in G.edges(data=True):
        if d.get("closed"):
            t.cizgi(np.asarray(rota.cizgi(G, u, v, d).coords)[:, :2], (0, 0, 0), 2)
    for i, q in enumerate(r["rotalar"]):
        t.cizgi(q["ref"], ROTA_RENK[i % 5], 2)
    t.cizgi([[k["x"], k["y"]] for k in r["kayit"]], (30, 30, 220), 2)
    for q in r["bildirimler"]:
        cv2.drawMarker(t.r, tuple(int(v) for v in t.n([[q["x"], q["y"]]])[0] // 16), (0, 0, 255), cv2.MARKER_TILTED_CROSS, 26, 5)
    for k, ad in ((r["kayit"][0], "BAS"), (r["kayit"][-1], "SON")):
        c = tuple(int(v) for v in t.n([[k["x"], k["y"]]])[0] // 16)
        cv2.circle(t.r, c, 8, (0, 0, 0), -1); cv2.putText(t.r, ad, (c[0] + 10, c[1]), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2, cv2.LINE_AA)
    cv2.imwrite(yol, t.r)


def video(r, yol, yari=32.0, px=11, atla=4):
    n = int(2 * yari * px) // 2 * 2
    w, taban, m = cv2.VideoWriter(yol, cv2.VideoWriter_fourcc(*"mp4v"), 20, (n, n)), None, None
    for k in r["kayit"][::atla]:
        c = np.array([k["x"], k["y"]])
        if m is None or np.abs(c - m).max() > 40:            # zemin 144 m'lik parcalar halinde cizilir
            m = c; taban = zemin((*(m - 40 - yari - 2), *(m + 40 + yari + 2)), px)
        a, b = taban.n([c])[0] // 16 - n // 2
        t = Tuval(0, 0, 1, 1, px); t.r = taban.r[b:b + n, a:a + n].copy(); t.x0, t.y1 = taban.x0 + a / px, taban.y1 - b / px
        if k["nokta"] is not None:
            p = k["nokta"]; p = p[p[:, 2] > 0.25][::3]
            s, q = np.sin(k["yon"]), np.cos(k["yon"])
            for u in t.n(p[:, :2] @ np.array([[q, s], [-s, q]]) + c) // 16:
                cv2.circle(t.r, tuple(int(v) for v in u), 1, (0, 140, 255), -1)
        t.cizgi(r["rotalar"][k["rota"] - 1]["ref"], (200, 140, 40), 1)
        if k["plan"] is not None:
            t.cizgi(k["plan"], (60, 170, 60), 3)
        t.alan(Polygon(kose(k["x"], k["y"], k["yon"])), (40, 40, 190))
        ad = {"SUR": "suruyor", "PARCA": "manevra / geri", "VARDI": "vardi", "CARESIZ": "acik rota yok"}[k["durum"]]
        cv2.putText(t.r, "{:.0f} s  {:.0f} km/sa  {}  kapali bildirimi: {}".format(k["t"], abs(k["v"]) * 3.6, ad, k["bildirim"]), (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2, cv2.LINE_AA)
        w.write(t.r)
    w.release()


def main():
    tohum, kip = int(sys.argv[1]), sys.argv[2]
    maras.D.update(maras.yukle(enkaz_tohum=tohum // 1000), kayit=True)
    r = maras._bir(tohum, kip)
    print(maras.satir(r))
    yer = f"outputs/sim/maras_{tohum}_{kip}"
    json.dump({k: r[k] for k in ("gecti", "neden", "bas", "hedef", "sure", "mesafe", "bildirimler", "olaylar")} | {"rotalar": [{"t": q["t"], "kavsaklar": q["yol"]} for q in r["rotalar"]]},
              open(yer + ".json", "w"), default=str, ensure_ascii=False, indent=1)
    ozet(r, maras.D["modelli"], yer + ".png")
    if "--video" in sys.argv:
        video(r, yer + ".mp4")


if __name__ == "__main__":
    main()
