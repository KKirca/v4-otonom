"""Islahiye'de 60 yol parcasinin fotograftan etiketlenmesi (docs/YOL_KAPATMA.md, A2). Model ve kural KULLANMAZ.

  LC_ALL=C python -m scripts.yol_etiket sec       # 60 parca (tohum 0; 30 ana cadde + 30 ara sokak) -> docs/yol_etiket/secim.csv
  LC_ALL=C python -m scripts.yol_etiket kesit     # deprem sonrasi kesitler -> outputs/yol_kontrol/kesit/NN.jpg (git disi)
  LC_ALL=C python -m scripts.yol_etiket birlestir # iki bakis -> docs/yol_etiket/etiket.csv + uyum yuzdesi

Yol parcasi: iki kavsak arasindaki yol; 100 m'den uzunsa yikik binaya en yakin noktanin cevresindeki 100 m.
Kesitte yalniz numara ve yol cizgisi vardir; yikik bina, kural ya da model isareti cizilmez.
"""
import argparse
import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KLASOR, CIKTI = ROOT / "docs/yol_etiket", ROOT / "outputs/yol_kontrol"
TOHUM, GRUP_N, YAKIN_M, PARCA_M, EN_KISA_M, PAY_M, BOY = 0, 30, 30.0, 100.0, 15.0, 22.0, 900
ANA = {"trunk", "primary", "secondary", "tertiary", "trunk_link", "primary_link", "secondary_link", "tertiary_link"}
ETIKETLER = ("acik", "kismen", "kapali", "kararsiz")


def ana_mi(highway):
    h = highway if isinstance(highway, list) else [highway]
    return any(x in ANA for x in h)


def tekil(G):
    """Cift yonlu yol bir kez (K-15 anahtari). -> [(u, v, k, d)], sirali."""
    out = {}
    for u, v, k, d in sorted(G.edges(keys=True, data=True), key=lambda e: e[:3]):
        o = d.get("osmid")
        out.setdefault((min(u, v), max(u, v), tuple(sorted(o)) if isinstance(o, list) else o, round(d["length"], 2)), (u, v, k, d))
    return list(out.values())


def parca_araligi(cizgi, hedef, boy=PARCA_M):
    """Cizginin `hedef`e en yakin noktasi cevresindeki en cok `boy` metrelik araligi (metre)."""
    from shapely.ops import nearest_points
    L = cizgi.length
    if L <= boy:
        return 0.0, L
    o = cizgi.project(nearest_points(cizgi, hedef)[0])
    a = min(max(o - boy / 2, 0.0), L - boy)
    return a, a + boy


def adaylar():
    """Yikik binaya 30 m'den yakin butun yol parcalari. -> {"ana": [...], "ara": [...]} (sirasi sabit)"""
    from shapely.ops import substring, unary_union

    from dr import islahiye as I
    from dr.routing import load_graph
    G = load_graph(*I.genis_kutu(), tarih=I.TARIH)
    Y, kapsama = I.bright(3)
    Y, gruplar = unary_union(Y), {"ana": [], "ara": []}
    for u, v, k, d in tekil(G):
        c = I.yol_cizgi(G, u, v, d)
        if c.length < EN_KISA_M or c.distance(Y) > YAKIN_M:
            continue
        a, b = parca_araligi(c, Y)
        p = substring(c, a, b)
        if not p.buffer(PAY_M).within(kapsama):
            continue
        gruplar["ana" if ana_mi(d.get("highway")) else "ara"].append(
            {"u": u, "v": v, "k": k, "bas_m": round(a, 2), "son_m": round(b, 2), "highway": d.get("highway"),
             "wkt": p.simplify(0).wkt})
    return gruplar


def sec():
    gruplar = adaylar()
    print("aday:", {g: len(x) for g, x in gruplar.items()})
    rnd, S = random.Random(TOHUM), []
    for g, x in gruplar.items():
        S += [dict(q, grup=g) for q in rnd.sample(x, min(GRUP_N, len(x)))]
    rnd.shuffle(S)
    KLASOR.mkdir(parents=True, exist_ok=True)
    with open(KLASOR / "secim.csv", "w", newline="") as f:
        w = csv.DictWriter(f, ["no", "grup", "highway", "u", "v", "k", "bas_m", "son_m", "wkt"])
        w.writeheader()
        w.writerows({"no": i + 1, **q} for i, q in enumerate(S))


def oku(ad):
    with open(KLASOR / ad, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def resim(satir, numara=True):
    """secim.csv satiri -> deprem sonrasi kesit (rgb), yalniz yol cizgisi ve istenirse numara. Goruntu yoksa None."""
    import cv2
    import numpy as np
    from shapely import wkt

    from dr import islahiye as I
    c = wkt.loads(satir["wkt"])
    x0, y0, x1, y1 = c.bounds
    rgb, f = I.goruntu_kesit(((x0 + x1) / 2, (y0 + y1) / 2), max(x1 - x0, y1 - y0) / 2 + PAY_M, BOY)
    if rgb is None:
        return None
    alt, ust = np.percentile(rgb[rgb.max(-1) > 0], (1, 99.5))
    rgb = np.clip((rgb.astype(float) - alt) * 255 / max(ust - alt, 1), 0, 255).astype(np.uint8)
    xy = np.stack(f(*np.array(c.coords).T), 1).round().astype(np.int32)
    ust_ = rgb.copy()
    cv2.polylines(ust_, [xy], False, (0, 255, 255), 2, cv2.LINE_AA)
    rgb = cv2.addWeighted(ust_, 0.65, rgb, 0.35, 0)
    for p in (xy[0], xy[-1]):
        cv2.circle(rgb, tuple(int(q) for q in p), 6, (0, 255, 255), 1, cv2.LINE_AA)
    if numara:
        for kal, renk in ((6, (0, 0, 0)), (2, (255, 255, 255))):
            cv2.putText(rgb, satir["no"], (12, 44), cv2.FONT_HERSHEY_SIMPLEX, 1.4, renk, kal, cv2.LINE_AA)
    return rgb


def kesit():
    import cv2
    (CIKTI / "kesit").mkdir(parents=True, exist_ok=True)
    for r in oku("secim.csv"):
        rgb = resim(r)
        if rgb is None:
            print(r["no"], "goruntu yok"); continue
        cv2.imwrite(str(CIKTI / "kesit" / "{:02d}.jpg".format(int(r["no"]))), rgb[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])


def uyum(a, b):
    """Iki bakisin ayni karari verdigi parcalarin orani."""
    return sum(x == y for x, y in zip(a, b)) / max(len(a), 1)


def son_etiket(a, b):
    """Iki bakis farkliysa kararsiz."""
    return a if a == b else "kararsiz"


def birlestir():
    b1, b2 = ({r["no"]: r for r in oku("bakis{}.csv".format(i))} for i in (1, 2))
    no = [r["no"] for r in oku("secim.csv")]
    if set(b1) != set(no) or set(b2) != set(no):
        raise SystemExit("iki bakis da butun parcalari icermeli")
    A, B = [b1[n]["etiket"] for n in no], [b2[n]["etiket"] for n in no]
    if set(A + B) - set(ETIKETLER):
        raise SystemExit("bilinmeyen etiket: {}".format(set(A + B) - set(ETIKETLER)))
    with open(KLASOR / "etiket.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["no", "bakis1", "bakis2", "etiket"])
        w.writerows([n, a, b, son_etiket(a, b)] for n, a, b in zip(no, A, B))
    from collections import Counter
    print("uyum: %{:.1f} ({} / {})".format(100 * uyum(A, B), sum(x == y for x, y in zip(A, B)), len(no)))
    print("son etiketler:", dict(Counter(son_etiket(a, b) for a, b in zip(A, B))))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("is_", choices=["sec", "kesit", "birlestir"])
    import pyproj  # noqa: F401
    {"sec": sec, "kesit": kesit, "birlestir": birlestir}[ap.parse_args(argv).is_]()


if __name__ == "__main__":
    main()
