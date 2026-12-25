"""Modelin zayif yani, YALNIZ Islahiye (egitim yok): kacan yikiklar, yanlis isaretler; tohum ve cevirme ortalamasi.

  LC_ALL=C python -m scripts.islahiye_hata tahmin   # `temiz` ortami, GPU -> outputs/islahiye_hata/<ad>.npy (git disi)
  LC_ALL=C python -m scripts.islahiye_hata rapor    # -> logs/islahiye_hata.md, outputs/islahiye_hatalar.png
Bina olcusu scripts.son_olcum prova ile ayni (duzeltilmis harita, 3 m pay, tekil bina). Sonuclar yalniz "aday"dir.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pyproj  # noqa: F401
import numpy as np

from scripts import son_olcum as S

ROOT = Path(__file__).resolve().parents[1]
CIKTI = ROOT / "outputs/islahiye_hata"
ADLAR = {"tohum1": "Tohum 1 (varsayılan)", "tohum2": "Tohum 2", "tohum3": "Tohum 3", "uc_tohum": "3 tohum ortalaması",
         "tohum1_cevir": "Tohum 1, 8 yön ortalaması", "uc_tohum_cevir": "3 tohum × 8 yön"}
BOYLAR = ((0, 60), (60, 120), (120, 250), (250, 1e9))


def sekiz_yon(f, x):
    """Sekiz cevirme/dondurme ile tahmin; her sonuc geri cevrilip ortalanir."""
    top = 0
    for ayna in (False, True):
        for k in range(4):
            y = np.rot90(x[:, ::-1] if ayna else x, k)
            p = np.rot90(f(np.ascontiguousarray(y)), -k)
            top = top + (p[:, ::-1] if ayna else p)
    return top / 8


def tahmin():
    F = [S.model_yukle(t) for t in S.TOHUMLAR]
    out = {a: [] for a in ADLAR}
    for r in S.bright_satirlari("Islahiye"):
        x = S.bright_karo(r)[0]
        H, W = x.shape[:2]
        y = np.pad(x, ((0, -H % 32), (0, -W % 32), (0, 0)))
        tek = [f(np.ascontiguousarray(y))[:H, :W] for f in F]
        cev = [sekiz_yon(f, y)[:H, :W] for f in F]
        for a, p in zip(ADLAR, (*tek, np.mean(tek, 0), cev[0], np.mean(cev, 0))):
            out[a].append(p.astype(np.float32))
    CIKTI.mkdir(parents=True, exist_ok=True)
    for a, p in out.items():
        np.save(CIKTI / (a + ".npy"), np.stack(p))
    print({a: np.stack(p).shape for a, p in out.items()})


def _olc(ad):
    P = np.load(CIKTI / (ad + ".npy"), mmap_mode="r")
    sira = iter(range(len(P)))
    kay = {k: v[:2] for k, v in S.kaymalar()["islahiye"].items()}
    px, L = S.bright_olc(lambda y: _pad(P[next(sira)], y.shape[:2]), "Islahiye", S.harita("islahiye"), kay)
    return px, S.tekille(L)


def _pad(p, boy):
    q = np.zeros(boy, np.float32)
    q[:p.shape[0], :p.shape[1]] = p
    return q


def ap(p, y):
    """Ortalama kesinlik (esiksiz siralama basarisi)."""
    s = np.argsort(-p, kind="stable")
    y = y[s]
    return float((np.cumsum(y) / np.arange(1, len(y) + 1))[y].sum() / max(y.sum(), 1))


def fark_araligi(a, b, y, n=2000, tohum=0):
    """AP(b) - AP(a) icin binalari yeniden ornekleyerek %95 aralik."""
    r = np.random.default_rng(tohum)
    d = [ap(b[i], y[i]) - ap(a[i], y[i]) for i in (r.integers(0, len(y), len(y)) for _ in range(n))]
    return np.percentile(d, (2.5, 97.5))


def f(x, n=3):
    return "{:.{}f}".format(x, n).replace(".", ",")


def rapor():
    with ProcessPoolExecutor(6) as h:
        R = dict(zip(ADLAR, h.map(_olc, ADLAR)))
    L = R["tohum1"][1]
    hrt, satir = S.harita("islahiye"), S.bright_satirlari("Islahiye")
    alan = hrt.geometry.area.to_numpy()[L[:, 1].astype(int)]
    sahne = np.array([satir[int(i)]["catalog_id"] for i in L[:, 0]])
    c, p = L[:, 2], L[:, 3]
    out = ["# Modelin zayıf yanı: İslahiye (eğitim yok; sonuçlar yalnız aday)\n",
           "Varsayılan model (tohum 1). İşaret = ortalama olasılık > 0,5; parantez içinde K-18'in kapatma eşiği (≥ 0,60).\n",
           "| Grup | Yıkık bina | Bulunan | Sağlam bina | Yanlış işaretlenen |", "|---|---|---|---|---|"]
    gruplar = [("{}–{} m²".format(a, b) if b < 1e8 else "{} m² ve üstü".format(a), (alan >= a) & (alan < b)) for a, b in BOYLAR]
    gruplar += [("Sahne " + s, sahne == s) for s in sorted(set(sahne))] + [("Toplam", np.ones(len(p), bool))]
    say = lambda m: "{} ({})".format(int((p[m] > S.ESIK).sum()), int((p[m] >= 0.6).sum()))
    for ad, g in gruplar:
        y, s = g & (c == 3), g & (c == 1)
        out.append("| {} | {} | {}, %{} | {} | {}, %{} |".format(ad, int(y.sum()), say(y), f(100 * (p[y] > 0.5).mean(), 0) if y.any() else "—",
                                                                int(s.sum()), say(s), f(100 * (p[s] > 0.5).mean(), 1) if s.any() else "—"))
    y3 = p[c == 3]
    out += ["", "Kaçan {} yıkığın {} tanesinde olasılık 0,2'nin altında: model onları hiç görmüyor, eşik düşürmek yetmez.".format(
        int((y3 <= .5).sum()), int((y3 < .2).sum())), "",
        "## Tek model mi, ortalama mı?\n", "| Yöntem | Piksel Dice / P / R | Bulunan yıkık (> 0,5) | Yanlış sağlam | Kapat (≥ 0,60): yıkık / sağlam | AP | AP farkı, %95 aralık |",
        "|---|---|---|---|---|---|---|"]
    m0 = (c == 3) | (c == 1)
    for a, (px, Q) in R.items():
        if not np.array_equal(Q[:, :3], L[:, :3]):
            raise SystemExit("bina listeleri ayni degil")
        q = Q[:, 3]
        ar = "—" if a == "tohum1" else "{} … {}".format(*(f(v) for v in fark_araligi(p[m0], q[m0], c[m0] == 3)))
        out.append("| {} | {} | {} / {} | {} / {} | {} / {} | {} | {} |".format(
            ADLAR[a], " / ".join(f(v) for v in S.dpr(px)), int((q[c == 3] > .5).sum()), int((c == 3).sum()), int((q[c == 1] > .5).sum()),
            int((c == 1).sum()), int((q[c == 3] >= .6).sum()), int((q[c == 1] >= .6).sum()), f(ap(q[m0], c[m0] == 3)), ar))
    metin = "\n".join(out) + "\n"
    (ROOT / "logs/islahiye_hata.md").write_text(metin)
    print(metin)
    ciz(L, alan, hrt, satir)


def ciz(L, alan, hrt, satir):
    """Ustte kacan yikiklar, altta yanlis isaretlenen saglam binalar (olasilik ve boya gore yayilmis 6'sar ornek)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    kay = S.kaymalar()["islahiye"]
    c, p = L[:, 2], L[:, 3]
    fig, ax = plt.subplots(2, 6, figsize=(15, 5.9))
    for satir_ax, sec, ad in ((ax[0], (c == 3) & (p <= .5), "Kaçan yıkık"), (ax[1], (c == 1) & (p > .5), "Yanlış işaret")):
        i = np.flatnonzero(sec)
        i = i[np.argsort(alan[i])][np.linspace(0, len(i) - 1, 6).round().astype(int)]
        for a, j in zip(satir_ax, i):
            r = satir[int(L[j, 0])]
            post, _, _, tr = S.bright_karo(r)
            g = S.kaydir(hrt.iloc[[int(L[j, 1])]], *kay[r["catalog_id"]][:2]).geometry.iloc[0]
            x, y = (np.array(v) for v in ~tr * (np.array(g.exterior.xy[0]), np.array(g.exterior.xy[1])))
            cx, cy = x.mean(), y.mean()
            a.imshow(post)
            a.plot(x, y, color="black", lw=3.2); a.plot(x, y, color="white", lw=1.4)
            a.set_xlim(cx - 75, cx + 75); a.set_ylim(cy + 75, cy - 75)
            a.set_xticks([]); a.set_yticks([])
            a.set_title("{}\n{:.0f} m², olasılık {}".format(ad, alan[j], f(p[j], 2)), fontsize=10)
    fig.text(0.5, 0.01, "İslahiye, BRIGHT etiketine göre; her kesit yaklaşık 46 m. Görüntü: Maxar Open Data (CC BY-NC 4.0)", ha="center", fontsize=9)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.91, bottom=0.05, wspace=0.04, hspace=0.22)
    fig.savefig(ROOT / "outputs/islahiye_hatalar.png", dpi=150)


def main(argv=None):
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("is_", choices=("tahmin", "rapor"))
    {"tahmin": tahmin, "rapor": rapor}[ap_.parse_args(argv).is_]()


if __name__ == "__main__":
    main()
