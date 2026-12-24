"""Son olcumde isaretlenen Kahramanmaras binalari, iki tarih yan yana. Model CALISTIRMAZ: outputs/son_olcum/binalar.npz'yi okur.

Kullanim: LC_ALL=C python -m scripts.son_olcum_ciz   -> outputs/son_olcum_maras.png (git disi)
"""
import numpy as np

from scripts import son_olcum as S

TARIHLER = [("maras_2022-07-26", "2022-07-26 (enkazsiz)"), ("maras_2023-02-11", "2023-02-11 (enkazli)")]


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d, kay, h = np.load(S.BINALAR), S.kaymalar(), S.harita("maras")
    fig, eks = plt.subplots(len(S.TOHUMLAR), 2, figsize=(18, 9 * len(S.TOHUMLAR) + 1), squeeze=False)
    G = {g: S.goruntu_oku(S.ROOT / S.GORUNTU[g]) for g, _ in TARIHLER}
    for sat, ad in zip(eks, S.TOHUMLAR):
        ortak = np.all([d["{}/{}/tam".format(ad, g)] for g, _ in TARIHLER], 0)
        for ax, (g, baslik) in zip(sat, TARIHLER):
            x, tr, _, _ = G[g]
            sec = ortak & (d["{}/{}/p".format(ad, g)] > S.ESIK)
            ax.imshow(x[::2, ::2], extent=(0, x.shape[1], x.shape[0], 0))
            for p in S.kaydir(h, *kay[g][:2]).geometry[sec]:
                for q in getattr(p, "geoms", [p]):
                    X, Y = ~tr * np.array(q.exterior.coords.xy)
                    ax.plot(X, Y, color="red", lw=1.5)
                    ax.plot(X.mean(), Y.mean(), "o", mfc="none", mec="yellow", ms=16, mew=1.2)
            ax.set_xlim(0, x.shape[1]); ax.set_ylim(x.shape[0], 0); ax.axis("off")
            ax.set_title("{} | {} | isaretli {} / {}".format(ad, baslik, sec.sum(), ortak.sum()), fontsize=14)
    fig.suptitle("Kirmizi: modelin enkaz dedigi Microsoft binasi (sari daire yerini gosterir). Goruntu: Maxar Open Data, CC BY-NC 4.0", fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, 0.985))
    fig.savefig(S.ROOT / "outputs/son_olcum_maras.png", dpi=80)


if __name__ == "__main__":
    main()
