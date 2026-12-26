"""Asama 12 grafigi: uydu ne kadar dogruysa ne kazandirir?   ./py -m araclar.uydu_grafik  -> sonuclar/uydu_grafik.png"""
import csv
import os
import numpy as np
from araclar.istatistik import ortalama_ga
from beyin.haritalar import KOK

RENK = {"c1_beklenen": "#257de0", "b2_s7_yedekli": "#f47230"}
AD = {"c1_beklenen": "Yeni yöntem (olasılıklı)", "b2_s7_yedekli": "Bugünkü kural (S7), yol\nkalmazsa uyduyu bırakır"}


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12, "text.color": "#191919", "axes.labelcolor": "#666666", "xtick.color": "#666666", "ytick.color": "#666666"})
    R = list(csv.DictReader(open(os.path.join(KOK, "sonuclar", "uydu_dogruluk_egrisi.csv"), encoding="utf-8")))
    S = {}
    for r in R:
        S.setdefault((float(r["oran"]), r["yontem"]), {})[int(r["tohum"])] = float(r["sure_sn"])
    X = sorted({q for q, _ in S})
    f, a = plt.subplots(figsize=(10.4, 6.2), dpi=130)
    f.subplots_adjust(left=0.085, right=0.76, top=0.83, bottom=0.12)
    a.axhline(0, color="#666666", lw=1.5, ls=(0, (6, 4)), zorder=1)
    a.annotate("Uydu hiç kullanılmasa (0)", (1.0, 0), xytext=(10, -4), textcoords="offset points", fontsize=11, color="#666666")
    for y in ("b2_s7_yedekli", "c1_beklenen"):
        G = np.array([ortalama_ga([S[x, "a_uydu_yok"][t] - S[x, y][t] for t in S[x, y]]) for x in X])
        a.fill_between(X, G[:, 1], G[:, 2], color=RENK[y], alpha=0.13, lw=0, zorder=2)
        a.plot(X, G[:, 0], color=RENK[y], lw=2, marker="o", ms=8, mec="white", mew=2, solid_capstyle="round", zorder=4)
        a.annotate(AD[y], (1.0, G[-1, 0]), xytext=(12, 8 if y[0] == "c" else -24), textcoords="offset points", fontsize=12, color="#191919", va="center")
        print(y, [(x, round(g[0]), round(g[1]), round(g[2])) for x, g in zip(X, G)])
    a.set_xlim(-0.02, 1.02)
    a.set_xticks(np.arange(0, 1.01, 0.2), ["%%%d" % q for q in range(0, 101, 20)])
    a.set_xlabel("Uydunun doğruluğu (işaretlerin gerçekten yıkık olanı = yıkıkların bulunanı)")
    a.set_ylabel("Yolculuk başına kazanılan süre (sn)")
    a.grid(axis="y", color="#e6e6e6", lw=1)
    a.set_axisbelow(True)
    for k in ("top", "right", "left"):
        a.spines[k].set_visible(False)
    a.spines["bottom"].set_color("#cccccc")
    a.tick_params(length=0)
    f.text(0.02, 0.945, "Uydu yanılınca bugünkü kural zaman kaybettiriyor; yeni yöntemde kesin kayıp yok", fontsize=15, fontweight="bold")
    f.text(0.02, 0.895, "Benzetim: her noktada 200 yolculuk, Kahramanmaraş 1 km. Gölge: %95 güven aralığı. Gerçek hasar haritası değil.", fontsize=11, color="#666666")
    f.savefig(os.path.join(KOK, "sonuclar", "uydu_grafik.png"), facecolor="white")


if __name__ == "__main__":
    main()
