"""Her goruntunun Microsoft bina haritasina gore kaymasi (MODEL CALISTIRMAZ). Yontem: dr/kayma.py.

Islahiye: yontem sinamasi. Sonra sahalar: genel kayma olculur, harita kaydirilir, kalan kayma YENIDEN olculur.
Kullanim: LC_ALL=C python -m scripts.kayma_olc     -> docs/son_olcum_kayma.json, logs/kayma_olc.md
JSON degeri: [dy guneye m, dx doguya m, duzeltmeden once medyan, sonra medyan, guvenilir parca, butun parca]
"""
import csv
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from dr import bina_maske as B
from dr import kayma as Y
from scripts import son_olcum as S

SINIR_M = 3.0


def goruntu_kaymasi(ad):
    x, tr, _, _ = S.goruntu_oku(S.ROOT / S.GORUNTU[ad])
    h = S.harita(ad.split("_")[0])
    g, p = Y.olc(x, B.maske(h, tr, x.shape[:2]), tr.a)
    _, q = Y.olc(x, B.maske(S.kaydir(h, *g[:2]), tr, x.shape[:2]), tr.a)
    return ad, g, Y.medyan_uzaklik(p)[0], *Y.medyan_uzaklik(q), len(q), [t for t in q if t[3]]


def bright_karo_puani(is_):
    """Karo basina puan yuzeyi; sahne genel kaymasi bunlarin toplamindan. Ayrica bilinen kaymayla sinama."""
    import rasterio
    from scripts.temiz_olc import DIS
    sehir, r, kay = is_
    x, e, _, tr = S.bright_karo(r)
    h = S.harita("islahiye" if sehir == "Islahiye" else "maras")
    if kay:
        h = S.kaydir(h, *kay[r["catalog_id"]][:2])
    m = B.maske(h, tr, e.shape)
    p, k = Y.puan_yuzeyi(x, m, tr.a)
    ham = etk = None
    if sehir == "Islahiye" and not kay:
        with rasterio.open(DIS / "data/interim/post_raw/{}_post_raw.tif".format(r["tile"])) as s:
            ham = Y.tepe(Y.puan_yuzeyi(np.ascontiguousarray(np.moveaxis(s.read([1, 2, 3]), 0, -1)), m, tr.a)[0], tr.a)
        b = B.kayma(e, m)
        etk = None if b is None else (-b[0] * tr.a, -b[1] * tr.a)
    return r["tile"], r["catalog_id"], k, p, tr.a, ham, etk


def bright_kaymasi(ex, sehir):
    """-> {catalog_id: JSON degeri}, ilk gecisin karo sonuclari."""
    satir = S.bright_satirlari(sehir)
    ilk = list(ex.map(bright_karo_puani, [(sehir, r, None) for r in satir], chunksize=4))
    genel = {}
    for c in sorted({q[1] for q in ilk}):
        P = [q[3] for q in ilk if q[1] == c and q[2] >= Y.EN_AZ_KENAR]
        genel[c] = Y.tepe(sum(P), S.PIKSEL) if P else (0.0, 0.0, 0.0)
    ikinci = list(ex.map(bright_karo_puani, [(sehir, r, genel) for r in satir], chunksize=4))
    f = lambda L, c: [(*Y.tepe(q[3], q[4]), q[2] >= Y.EN_AZ_KENAR and Y.tepe(q[3], q[4])[2] >= Y.EN_AZ_Z) for q in L if q[1] == c]
    out = {}
    for c, g in genel.items():
        son, n = Y.medyan_uzaklik(f(ikinci, c))
        out[c] = [round(g[0], 2), round(g[1], 2), Y.medyan_uzaklik(f(ilk, c))[0], son, n, len(f(ikinci, c))]
    return out, ilk


def sinama(ilk, genel):
    from scripts.temiz_olc import DIS
    with open(DIS / "data/processed/turkey_optical/alignment_log.csv") as f:
        L = {l["tile"]: l for l in csv.DictReader(f)}
    fark = []
    for t, c, k, p, px, ham, _ in ilk:
        a = Y.tepe(p, px)
        if k >= Y.EN_AZ_KENAR and a[2] >= Y.EN_AZ_Z and ham[2] >= Y.EN_AZ_Z:
            # hizalanmis = ham + (dy, dx): haritanin ham goruntuye gore kaymasi (dy, dx) kadar kucuk cikmali
            fark.append(np.hypot(a[0] - ham[0] - float(L[t]["dy"]) * px, a[1] - ham[1] - float(L[t]["dx"]) * px))
    out = ["Bilinen kaymadan (ham -> hizalanmis karo) sapma: medyan {:.2f} m, %90 {:.2f} m ({} karo)".format(
        np.median(fark), np.percentile(fark, 90), len(fark)), ""]
    out += ["| Islahiye sahnesi | goruntuden (guney, dogu) | BRIGHT etiketinden (guney, dogu) |", "|---|---|---|"]
    for c, g in genel.items():
        e = np.median([q[6] for q in ilk if q[1] == c and q[6]], 0)
        out.append("| {} | {:+.1f}, {:+.1f} | {:+.1f}, {:+.1f} |".format(c, g[0], g[1], *e))
    return out


def main():
    J, md = {}, []
    satir = lambda ad, v: "| {} | {:+.1f} | {:+.1f} | {:.1f} | {:.1f} | {}/{} | {} |".format(
        ad, *v, "tamam" if v[3] <= SINIR_M else "**> 3 m**")
    bas = ["| goruntu | guneye (m) | doguya (m) | once medyan (m) | kalan medyan (m) | guvenilir/toplam parca | sinir 3 m |", "|---|---|---|---|---|---|---|"]
    with ProcessPoolExecutor(8) as ex:
        saha = ex.map(goruntu_kaymasi, list(S.GORUNTU))
        J["islahiye"], ilk = bright_kaymasi(ex, "Islahiye")
        md += ["# Kayma olcumu (model yok)\n", "## Islahiye sinamasi\n", *sinama(ilk, J["islahiye"]), "", *bas]
        md += [satir("Islahiye " + c, v) for c, v in J["islahiye"].items()]
        md += ["\n## Son olcum goruntuleri\n", *bas]
        for ad, g, once, son, n, top, q in saha:
            J[ad] = [round(g[0], 2), round(g[1], 2), once, son, n, top]
            md.append(satir(ad, J[ad]))
            print(ad, "z {:.1f}".format(g[2]), "parcalar:", " ".join("({:+.1f},{:+.1f})".format(*t[:2]) for t in q), flush=True)
        J["maras_bright"], _ = bright_kaymasi(ex, "Kahramanmaras")
        md += [satir("Kahramanmaras BRIGHT " + c, v) for c, v in J["maras_bright"].items()]
    S.KAYMA.write_text(json.dumps(J, indent=1, default=float) + "\n")
    (S.ROOT / "logs/kayma_olc.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
