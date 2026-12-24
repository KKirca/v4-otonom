"""Taze sinama: ilk 60 disindaki butun yol parcalari (docs/YOL_KAPATMA.md, Bolum 8). Model CALISMAZ, varsayilan kural degismez.

  LC_ALL=C python -m scripts.yol_taze sec        # 181 parca -> docs/yol_etiket/taze_secim.csv
  LC_ALL=C python -m scripts.yol_taze kesit      # iki bakis icin levhalar -> outputs/yol_kontrol/taze/ (git disi)
  LC_ALL=C python -m scripts.yol_taze birlestir  # taze_bakis1.csv + taze_bakis2.csv -> taze_etiket.csv
"""
import argparse
import csv
import random
from concurrent.futures import ProcessPoolExecutor

from scripts import yol_etiket as E

TOHUM, ILK_NO, KARO, SUTUN, SATIR = 0, 101, 520, 3, 2


def sec():
    """Numaralar 101'den baslar: ilk 60 ile karismaz."""
    eski = {(r["u"], r["v"], r["k"]) for r in E.oku("secim.csv")}
    S = [dict(q, grup=g) for g, x in E.adaylar().items() for q in x if (str(q["u"]), str(q["v"]), str(q["k"])) not in eski]
    random.Random(TOHUM).shuffle(S)
    with open(E.KLASOR / "taze_secim.csv", "w", newline="") as f:
        w = csv.DictWriter(f, ["no", "grup", "highway", "u", "v", "k", "bas_m", "son_m", "wkt"])
        w.writeheader()
        w.writerows({"no": ILK_NO + i, **q} for i, q in enumerate(S))
    print(len(S), "parca |", {g: sum(q["grup"] == g for q in S) for g in ("ana", "ara")})


def sira(bakis, satirlar):
    """Bakis 1: numara sirasi (zaten karisik). Bakis 2: baska karisik sira ve cevirme; -> [(kod, satir, ceyrek donus)]"""
    S = list(satirlar)
    if bakis == 1:
        return [(r["no"], r, 0) for r in S]
    rnd = random.Random(TOHUM + 2)
    rnd.shuffle(S)
    return [("K{:03d}".format(i + 1), r, rnd.choice((1, 2, 3))) for i, r in enumerate(S)]


def _karo(a):
    import cv2
    import numpy as np
    kod, r, don = a
    im = E.resim(r, numara=False)
    if im is None:
        im = np.zeros((KARO, KARO, 3), np.uint8)
    im = cv2.resize(np.rot90(im, don).copy(), (KARO, KARO), interpolation=cv2.INTER_AREA)
    for kal, renk in ((5, (0, 0, 0)), (2, (255, 255, 255))):
        cv2.putText(im, kod, (8, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, renk, kal, cv2.LINE_AA)
    im[[0, -1]] = im[:, [0, -1]] = 255
    return im


def kesit():
    import cv2
    import numpy as np
    out = E.CIKTI / "taze"
    out.mkdir(parents=True, exist_ok=True)
    S, n = E.oku("taze_secim.csv"), SUTUN * SATIR
    with ProcessPoolExecutor(6) as h:
        for b in (1, 2):
            L = sira(b, S)
            K = list(h.map(_karo, L))
            K += [np.zeros_like(K[0])] * (-len(K) % n)
            for i in range(0, len(K), n):
                lev = np.vstack([np.hstack(K[i + s * SUTUN:i + (s + 1) * SUTUN]) for s in range(SATIR)])
                cv2.imwrite(str(out / "b{}_{:02d}.jpg".format(b, i // n + 1)), lev[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])


def birlestir():
    """Iki bakis -> taze_etiket.csv. Ikinci bakis K kodlariyla yazilir, numaraya burada cevrilir. Fark = kararsiz."""
    from collections import Counter
    S = E.oku("taze_secim.csv")
    kod = {k: r["no"] for k, r, _ in sira(2, S)}
    A = {r["no"]: r["etiket"] for r in E.oku("taze_bakis1.csv")}
    B = {kod[r["kod"]]: r["etiket"] for r in E.oku("taze_bakis2.csv")}
    no = [r["no"] for r in S]
    if set(A) != set(no) or set(B) != set(no) or (set(A.values()) | set(B.values())) - set(E.ETIKETLER):
        raise SystemExit("iki bakis da butun parcalari gecerli etiketle icermeli")
    with open(E.KLASOR / "taze_etiket.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["no", "bakis1", "bakis2", "etiket"])
        w.writerows([n, A[n], B[n], E.son_etiket(A[n], B[n])] for n in no)
    print("uyum: {} / {}".format(sum(A[n] == B[n] for n in no), len(no)))
    print("farklar:", dict(Counter((A[n], B[n]) for n in no if A[n] != B[n])))
    print("son:", dict(Counter(E.son_etiket(A[n], B[n]) for n in no)))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("is_", choices=("sec", "kesit", "birlestir"))
    a = p.parse_args(argv)
    import pyproj  # noqa: F401
    {"sec": sec, "kesit": kesit, "birlestir": birlestir}[a.is_]()


if __name__ == "__main__":
    main()
