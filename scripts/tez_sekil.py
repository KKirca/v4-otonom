"""Tez sekilleri (siyah-beyaz baskida okunur) -> outputs/tez/ (git disi). Model CALISMAZ; kayitli ciktilar okunur.

  LC_ALL=C python -m scripts.tez_sekil
"""
import shutil

import pyproj  # noqa: F401
import numpy as np

from dr import bina_maske as B
from scripts import son_olcum as S

CIKTI = S.ROOT / "outputs/tez"
# (ad, sahne disi Dice, not) kaynak: logs/temiz_rapor.md
DENEMELER = [("Eski model, süzgeçsiz", 0.118, ""), ("BRIGHT ile devam (3 tohum), süzgeçsiz", 0.141, "sızıntılı"),
             ("Eski model + Microsoft süzgeci", 0.334, ""), ("BRIGHT ile devam + süzgeç", 0.343, "sızıntılı"),
             ("Temiz eğitim (3 tohum) + süzgeç", 0.408, "seçilen"), ("Dış proje d1 + süzgeç", 0.429, "deprem öncesi görüntü de ister")]
SAYILAR = [("Tohum 1\n(seçilen)", 8, 85), ("Tohum 2", 11, 122), ("Tohum 3", 29, 118)]  # logs/son_olcum.md


def virgul(x, n=3):
    return "{:.{}f}".format(x, n).replace(".", ",")


def _sade(ax):
    for k in ("top", "right", "left"):
        ax.spines[k].set_visible(False)
    ax.tick_params(length=0)


def denemeler(plt):
    fig, ax = plt.subplots(figsize=(8.6, 3.6))
    for i, (ad, v, n) in enumerate(DENEMELER[::-1]):
        ax.barh(i, v, height=0.55, color="black" if n == "seçilen" else "0.62")
        ax.text(v + 0.006, i, virgul(v) + (" ({})".format(n) if n else ""), va="center", fontsize=10)
    ax.set_yticks(range(len(DENEMELER)), [d[0] for d in DENEMELER[::-1]], fontsize=10)
    ax.set_xlim(0, 0.85); ax.set_xticks([]); ax.spines["bottom"].set_visible(False)
    ax.set_title("İslahiye, sahne dışı Dice (yüksek olan iyi)", fontsize=11, loc="left")
    _sade(ax)
    fig.tight_layout(); fig.savefig(CIKTI / "sekil1_adim6_denemeleri.png", dpi=200)


def enkazli_enkazsiz(plt):
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    for i, (ad, a, b) in enumerate(SAYILAR):
        for dx, v, r in ((-0.17, a, dict(color="white", edgecolor="black", hatch="////")), (0.17, b, dict(color="0.25", edgecolor="black"))):
            ax.bar(i + dx, v, 0.3, label=("Enkazsız, 26 Temmuz 2022" if dx < 0 else "Enkazlı, 11 Şubat 2023") if i == 0 else None, **r)
            ax.text(i + dx, v + 2, v, ha="center", fontsize=10)
    ax.set_xticks(range(3), [s[0] for s in SAYILAR]); ax.set_yticks([]); ax.set_ylim(0, 150)
    ax.legend(frameon=False, ncol=2, loc="upper center", fontsize=10)
    ax.set_title("Kahramanmaraş, işaretlenen bina sayısı (aynı 1358 bina)", fontsize=11, loc="left")
    _sade(ax)
    fig.tight_layout(); fig.savefig(CIKTI / "sekil2_enkazsiz_enkazli_sayilar.png", dpi=200)


def enkazli_harita(plt):
    d, kay, h = np.load(S.BINALAR), S.kaymalar(), S.harita("maras")
    G = ("maras_2022-07-26", "maras_2023-02-11")
    ortak = np.all([d["temiz_seed1/{}/tam".format(g)] for g in G], 0)
    fig, eks = plt.subplots(1, 2, figsize=(13, 6.9))
    for ax, g, ad in zip(eks, G, ("Enkazsız, 26 Temmuz 2022", "Enkazlı, 11 Şubat 2023")):
        x, tr, _, _ = S.goruntu_oku(S.ROOT / S.GORUNTU[g])
        gri = x[::3, ::3].astype(float).mean(-1)
        ax.imshow(gri, cmap="gray", vmin=0, vmax=np.percentile(gri, 99) * 1.05, extent=(0, x.shape[1], x.shape[0], 0))
        sec = ortak & (d["temiz_seed1/{}/p".format(g)] > S.ESIK)
        for p in S.kaydir(h, *kay[g][:2]).geometry[sec]:
            X, Y = ~tr * (p.centroid.x, p.centroid.y)
            ax.plot(X, Y, "o", mfc="none", mec="black", ms=12, mew=3.4); ax.plot(X, Y, "o", mfc="none", mec="white", ms=12, mew=1.7)
        ax.set_title("{}: {} işaret".format(ad, int(sec.sum())), fontsize=13); ax.set_xticks([]); ax.set_yticks([])
    fig.text(0.5, 0.012, "Daire: modelin enkaz dediği bina (tohum 1). Görüntü: Maxar Open Data (CC BY-NC 4.0)", ha="center", fontsize=10)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.94, bottom=0.05, wspace=0.03)
    fig.savefig(CIKTI / "sekil2b_enkazsiz_enkazli_harita.png", dpi=170)


def suzgec(plt):
    """En cok yikik pikseli olan Islahiye karosu: goruntu + etiket, suzgecsiz ve suzgecli tahmin (tohum 1)."""
    P = np.load(S.ROOT / "outputs/islahiye_hata/tohum1.npy", mmap_mode="r")
    satir = S.bright_satirlari("Islahiye")
    i = max(range(len(satir)), key=lambda k: int((S.bright_karo(satir[k])[1] == 3).sum()))
    post, e, kap, tr = S.bright_karo(satir[i])
    g = S.kaydir(S.harita("islahiye"), *S.kaymalar()["islahiye"][satir[i]["catalog_id"]][:2])
    g = g[g.intersects(B._karo_kutusu(tr, e.shape))].reset_index(drop=True)
    t = (np.asarray(P[i]) > S.ESIK) & kap
    m = B.maske(g, tr, e.shape, S.PAY_M)
    gri = post.astype(float).mean(-1)
    fig, ax = plt.subplots(1, 3, figsize=(14, 5.4))
    for a, k, ad in zip(ax, (e == 3, t, t & m), ("Gerçek yıkık binalar (BRIGHT)", "Model, süzgeçsiz", "Model, Microsoft süzgeciyle")):
        a.imshow(gri, cmap="gray", vmin=0, vmax=np.percentile(gri, 99) * 1.5)
        a.contourf(k.astype(float), levels=[0.5, 1.5], colors=["white"], alpha=0.8)
        a.contour(k.astype(float), levels=[0.5], colors="black", linewidths=1.2)
        a.set_title(ad, fontsize=13); a.set_xticks([]); a.set_yticks([])
    fig.text(0.5, 0.015, "İslahiye, 312 m × 312 m. Beyaz alan: enkaz. Görüntü: Maxar Open Data (CC BY-NC 4.0)", ha="center", fontsize=10)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.93, bottom=0.06, wspace=0.03)
    fig.savefig(CIKTI / "sekil3_suzgec.png", dpi=170)
    print("karo", satir[i]["tile"], e.shape, tr.a)


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    CIKTI.mkdir(parents=True, exist_ok=True)
    for f in (denemeler, enkazli_enkazsiz, enkazli_harita, suzgec):
        f(plt); plt.close("all")
    shutil.copy(S.ROOT / "outputs/yol_kapatma_karsilastirma.png", CIKTI / "sekil4_yol_kapatma.png")
    if (S.ROOT / "outputs/islahiye_hatalar.png").exists():
        shutil.copy(S.ROOT / "outputs/islahiye_hatalar.png", CIKTI / "sekil5_islahiye_hatalar.png")


if __name__ == "__main__":
    main()
