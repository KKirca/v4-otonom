"""Toplu rota olcumu: 3 bolge x 2 harita x 9 durum x N rastgele cift (tohum 0).

Kullanim:
  LC_ALL=C python -m scripts.toplu_olcum --dene                      # AOI17: A->B 4270 / 4522 m kontrolu + 20 cift
  LC_ALL=C python -m scripts.toplu_olcum --aoi AOI17 --tarih bugun   # tek bolge ve harita, 1000 cift
  LC_ALL=C python -m scripts.toplu_olcum --tablo                     # docs/OLCUM_TABLOLARI.md + grafikler
Cikti: outputs/toplu/<AOI>_<tarih>.csv, satir satir; yarida kesilirse kaldigi yerden devam eder.

Yontem ve esikler var olan betiklerle ayni: dr/ fonksiyonlari, edge_cost, dugum ciftleri arasinda en kisa yol
(run_belirsiz.py ve run_sivilasma.py gibi nx.shortest_path). Rota koduna dokunulmaz.
Butun durumlarda ayni ciftler kullanilir. 'Possibly damaged' (R=25) isareti ve sivilasma degeri yalniz olcmek icin
her durumda yazilir; maliyeti degistirmez.
"""
import argparse
import csv
import os
import random

import networkx as nx

from dr.aoi import emsr_uygula, gercek_uzunluk, hasar_bloklari, kutu_ve_noktalar
from dr.belirsiz import belirsiz_isaretle, guvenli_graf, rota_riski
from dr.katmanlar import fay_cizgileri, fay_kapat, sivilasma_degerleri, sivilasma_geciktir
from dr.routing import edge_cost, load_graph, shortest_route

BOLGELER = ["AOI17", "AOI16", "AOI04"]
TARIHLER = {"bugun": None, "2023-02-05": "2023-02-05"}
KAPPALAR = [1.0, 3.0, 10.0]
DURUMLAR = ["hasarsiz", "emsr_R10", "emsr_R25", "emsr_R40", "emsr_R25+fay", "emsr_R25+fay+siv",
            "guvenli_k1", "guvenli_k3", "guvenli_k10"]
SIV_ESIK, FAY_R = 0.10, 20.0
ALAN = ["cift", "durum", "bas", "son", "acik", "uzunluk_m", "uzama_m", "uzama_yuzde", "belirsiz_m", "sivilasma_m"]
KLASOR = "outputs/toplu"


def durum_graflari(G0, bloklar, cizgiler, siv):
    """{durum adi: graf}. G0 degismez."""
    olas = list(bloklar[bloklar["damage_gra"] == "Possibly damaged"].geometry)
    taban = G0.copy()
    belirsiz_isaretle(taban, olas, R=25.0)
    sivilasma_geciktir(taban, siv, esik=float("inf"))         # yalniz 'liq' yazar, gecikme eklemez
    out = {"hasarsiz": taban}
    for R in (10, 25, 40):
        out["emsr_R{}".format(R)] = emsr_uygula(taban.copy(), bloklar, R=float(R))
    F = out["emsr_R25"].copy()
    fay_kapat(F, cizgiler, R=FAY_R)
    out["emsr_R25+fay"] = F
    S = F.copy()
    sivilasma_geciktir(S, siv, esik=SIV_ESIK, carpan=1.0)
    out["emsr_R25+fay+siv"] = S
    for k in KAPPALAR:
        out["guvenli_k{:.0f}".format(k)] = guvenli_graf(S, k)
    return out


def sivilasma_metre(G, path, esik=SIV_ESIK):
    """Rotadaki riskli metre; kenar secimi rota_riski ile ayni (acik paralel kenarlarin en ucuzu)."""
    from dr.belirsiz import _kullanilan
    return sum(d["length"] for d in (_kullanilan(G, u, v) for u, v in zip(path[:-1], path[1:])) if d.get("liq", 0) > esik)


def olc(G, s, t):
    """(uzunluk, belirsiz_m, sivilasma_m) ya da None (acik rota yok)."""
    try:
        p = nx.shortest_path(G, s, t, weight=edge_cost)
    except nx.NetworkXNoPath:
        return None
    r = rota_riski(G, p)
    return r["uzunluk_m"], r["belirsiz_m"], sivilasma_metre(G, p)


def ciftler(G, n, tohum=0):
    rnd, dugum = random.Random(tohum), sorted(G.nodes)
    return [tuple(rnd.sample(dugum, 2)) for _ in range(n)]


def biten_ciftler(yol):
    """Butun durumlari yazilmis cift numaralari. Yarim kalan cift dosyadan atilir."""
    if not os.path.exists(yol):
        return set()
    with open(yol, newline="") as f:
        satir = [r for r in csv.DictReader(f) if r["sivilasma_m"] is not None]
    say = {}
    for r in satir:
        say[r["cift"]] = say.get(r["cift"], 0) + 1
    tam = {c for c, n in say.items() if n == len(DURUMLAR)}
    with open(yol + ".yarim", "w", newline="") as f:
        w = csv.DictWriter(f, ALAN)
        w.writeheader()
        w.writerows(r for r in satir if r["cift"] in tam)
    os.replace(yol + ".yarim", yol)
    return {int(c) for c in tam}


def cift_satirlari(graflar, i, s, t):
    out, taban = [], None
    for ad in DURUMLAR:
        r = olc(graflar[ad], s, t)
        if ad == "hasarsiz":
            taban = r[0] if r else None
        if r is None:
            out.append([i, ad, s, t, 0, "", "", "", "", ""])
            continue
        fark = r[0] - taban
        out.append([i, ad, s, t, 1, round(r[0], 1), round(fark, 1), round(100 * fark / taban, 2),
                    round(r[1], 1), round(r[2], 1)])
    return out


def hazirla(aoi, tarih_ad, veri="data/emsr648"):
    (W, S, E, N), A, B = kutu_ve_noktalar(aoi, veri)
    G0 = load_graph(W, S, E, N, tarih=TARIHLER[tarih_ad])
    bloklar = hasar_bloklari(aoi, G0.graph["crs"], veri)
    return G0, durum_graflari(G0, bloklar, fay_cizgileri(G0), sivilasma_degerleri(G0)), A, B


def calistir(aoi, tarih_ad, n=1000, klasor=KLASOR):
    G0, graflar, _, _ = hazirla(aoi, tarih_ad)
    os.makedirs(klasor, exist_ok=True)
    yol = os.path.join(klasor, "{}_{}.csv".format(aoi, tarih_ad))
    biten = biten_ciftler(yol)
    for ad, G in graflar.items():
        print(aoi, tarih_ad, ad, "| dugum", len(G.nodes), "| kenar", len(G.edges), "| kapali",
              sum(1 for *_, d in G.edges(data=True) if d.get("closed")), flush=True)
    yeni = not os.path.exists(yol)
    with open(yol, "a", newline="") as f:
        w = csv.writer(f)
        if yeni:
            w.writerow(ALAN)
        for i, (s, t) in enumerate(ciftler(G0, n)):
            if i in biten:
                continue
            w.writerows(cift_satirlari(graflar, i, s, t))
            f.flush()
            if i % 100 == 0:
                print(aoi, tarih_ad, "cift", i, "/", n, flush=True)
    print("BITTI", yol, flush=True)


def dene():
    """AOI17 A->B bilinen degerler: hasarsiz 4270 m, EMSR R=25 4522 m. Tutmazsa SystemExit."""
    G0, graflar, A, B = hazirla("AOI17", "bugun")
    p0, _ = shortest_route(graflar["hasarsiz"], A, B)
    p1, _ = shortest_route(graflar["emsr_R25"], A, B)
    a, b = round(gercek_uzunluk(G0, p0)), round(gercek_uzunluk(graflar["emsr_R25"], p1))
    print("A->B hasarsiz", a, "m | EMSR R=25", b, "m")
    for i, (s, t) in enumerate(ciftler(G0, 20)):
        for r in cift_satirlari(graflar, i, s, t):
            if i < 2:
                print(r)
    if (a, b) != (4270, 4522):
        raise SystemExit("BILINEN DEGERLER TUTMADI, buyuk hesap baslatilmamali")
    print("BILINEN DEGERLER TUTTU")


# ---------------------------------------------------------------- tablo ve grafik
def ozet(df):
    """Durum basina tek satir. Uzama ve risk yalniz acik rotasi olan ciftlerde hesaplanir."""
    out = []
    for ad in DURUMLAR:
        x = df[df["durum"] == ad]
        a = x[x["acik"] == 1]
        out.append({"durum": ad, "cift": len(x), "acik_yuzde": 100 * len(a) / max(len(x), 1),
                    "uzunluk_ort": a["uzunluk_m"].mean(), "uzama_ort": a["uzama_m"].mean(),
                    "uzama_ortanca": a["uzama_m"].median(), "uzama_p95": a["uzama_m"].quantile(0.95),
                    "uzayan_yuzde": 100 * (a["uzama_m"] > 0.5).mean(), "uzama_yuzde_ort": a["uzama_yuzde"].mean(),
                    "belirsiz_ort": a["belirsiz_m"].mean(), "sivilasma_ort": a["sivilasma_m"].mean()})
    return out


def tablo(klasor=KLASOR, belge="docs/OLCUM_TABLOLARI.md"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd
    satir = ["# Toplu rota ölçümü tabloları", "",
             "Üreten komut: `LC_ALL=C python -m scripts.toplu_olcum --tablo`. Ham veri: `outputs/toplu/*.csv` (git'e girmez).", "",
             "Her tabloda aynı rastgele düğüm çiftleri (tohum 0) bütün durumlarda kullanıldı. Uzama, aynı çiftin hasarsız",
             "rotasına göredir. Uzunluk, uzama ve risk yalnız **açık rotası olan** çiftlerin ortalamasıdır; bu yüzden açık",
             "rota oranı farklı olan durumlar arasında ortalamalar doğrudan karşılaştırılamaz. \"En kötü %5\", uzamanın",
             "95. yüzdelik değeridir. `guvenli_k*` durumları EMSR R=25 + fay + sıvılaşma üstüne κ cezasıdır.", ""]
    veri = {}
    for t in TARIHLER:
        for a in BOLGELER:
            yol = os.path.join(klasor, "{}_{}.csv".format(a, t))
            if not os.path.exists(yol):
                satir += ["## {}, {}".format(a, t), "", "Ölçülemedi: `{}` yok.".format(yol), ""]
                continue
            veri[(a, t)] = ozet(pd.read_csv(yol))
            satir += ["## {}, {} haritası ({} çift)".format(a, t, veri[(a, t)][0]["cift"]), "",
                      "| Durum | Açık rota | Ort. uzunluk (m) | Ort. uzama (m) | Ortanca uzama (m) | En kötü %5 (m) | Uzayan rota | Ort. uzama | Belirsiz (m) | Sıvılaşma riskli (m) |",
                      "|---|---|---|---|---|---|---|---|---|---|"]
            for r in veri[(a, t)]:
                satir.append("| {durum} | %{acik_yuzde:.1f} | {uzunluk_ort:.0f} | {uzama_ort:.1f} | {uzama_ortanca:.1f} | {uzama_p95:.1f} | %{uzayan_yuzde:.1f} | %{uzama_yuzde_ort:.2f} | {belirsiz_ort:.1f} | {sivilasma_ort:.1f} |".format(**r))
            satir.append("")
    open(belge, "w").write("\n".join(satir))
    if not veri:
        return
    renk = {"AOI17": "#1f77b4", "AOI16": "#d95f02", "AOI04": "#1b9e77"}
    for dosya, alan, baslik, durumlar in (
            ("acik_rota", "acik_yuzde", "Acik rotasi olan ciftler (%)", DURUMLAR[:6]),
            ("uzama", "uzama_ort", "Ortalama uzama (m), hasarsiz rotaya gore", DURUMLAR[1:]),
            ("uzama_p95", "uzama_p95", "En kotu %5: uzamanin 95. yuzdeligi (m)", DURUMLAR[1:]),
            ("belirsiz", "belirsiz_ort", "Rota basina belirsiz yol (m)", DURUMLAR[5:])):
        fig, eks = plt.subplots(1, 2, figsize=(13, 4.5), sharey=True)
        for ax, t in zip(eks, TARIHLER):
            var = [a for a in BOLGELER if (a, t) in veri]
            for j, a in enumerate(var):
                d = {r["durum"]: r[alan] for r in veri[(a, t)]}
                ax.bar([i + (j - 1) * 0.27 for i in range(len(durumlar))], [d[x] for x in durumlar], 0.25, color=renk[a], label=a)
            ax.set_xticks(range(len(durumlar)), durumlar, rotation=25, ha="right", fontsize=8)
            ax.set_title("harita: " + t)
            ax.grid(axis="y", alpha=0.3)
            ax.set_axisbelow(True)
        fig.suptitle(baslik)
        fig.legend(*eks[0].get_legend_handles_labels(), loc="upper right", ncol=3)
        fig.tight_layout()
        fig.savefig("outputs/toplu_{}.png".format(dosya), dpi=110)
        plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--aoi", choices=BOLGELER, default="AOI17")
    ap.add_argument("--tarih", choices=list(TARIHLER), default="bugun")
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--dene", action="store_true")
    ap.add_argument("--tablo", action="store_true")
    a = ap.parse_args()
    if a.dene:
        dene()
    elif a.tablo:
        tablo()
    else:
        calistir(a.aoi, a.tarih, a.n)
