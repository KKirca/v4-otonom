"""K-18 modelinin rotaya etkisi (yontem DURUM.md'de, olcumden once yazildi). Model CALISMAZ; isaret dosyasi okunur.

  LC_ALL=C python -m scripts.model_rota_etkisi      -> logs/model_rota_etkisi.md
Kahramanmaras sahasi, 2023-02-05 haritasi, 1000 rastgele kavsak cifti (tohum 0), kappa = 3.
Gercek: BRIGHT "yikilmis" (3) etiketli binalar; YALNIZ olcu icin, rotaya girmez.
"""
import argparse
import random
from pathlib import Path

import networkx as nx
import numpy as np
from shapely.geometry import LineString, shape
from shapely.ops import unary_union

from dr import model_isaret as M
from dr.belirsiz import _kullanilan, guvenli_graf
from dr.routing import edge_cost

ROOT = Path(__file__).resolve().parents[1]
SAHA, TARIH, N, TOHUM, KAPPA, R = "MARAS_MODEL", "2023-02-05", 1000, 0, 3.0, 25.0
DURUMLAR = ("modelsiz en kisa", "modelli en kisa", "modelli en guvenli")


def yikik_binalar(kutu_utm):
    """BRIGHT'ta yikilmis pikseller -> poligon (EPSG:32637). Harita BRIGHT'a gore docs/son_olcum_kayma.json kadar
    kaymis olculdu (yaklasik 1 m); poligonlar ters yonde o kadar tasinir. Karo sinirinda kesilen bina birlestirilir."""
    import rasterio
    from rasterio.features import shapes
    from shapely.affinity import translate

    from scripts import son_olcum as S
    from scripts.temiz_olc import DIS
    kay, P = S.kaymalar()["maras_bright"], []
    for r in S.bright_satirlari("Kahramanmaras"):
        with rasterio.open(DIS / "data/raw/bright/target/{}_building_damage.tif".format(r["tile"])) as s:
            if s.crs.to_epsg() != 32637:
                raise SystemExit("beklenmeyen projeksiyon: {}".format(s.crs))
            if not kutu_utm.intersects(shape({"type": "Polygon", "coordinates": [[(s.bounds.left, s.bounds.bottom),
                    (s.bounds.right, s.bounds.bottom), (s.bounds.right, s.bounds.top), (s.bounds.left, s.bounds.top),
                    (s.bounds.left, s.bounds.bottom)]]})):
                continue
            m = (s.read(1) == 3).astype(np.uint8)
            dy, dx = kay[r["catalog_id"]][:2]
            P += [translate(shape(g), xoff=-dx, yoff=dy) for g, _ in shapes(m, mask=m > 0, transform=s.transform)]
    u = unary_union(P)
    return [g for g in getattr(u, "geoms", [u]) if g.intersects(kutu_utm)]


def kenar_geometri(G, u, v, d):
    return d.get("geometry") or LineString([(G.nodes[u]["x"], G.nodes[u]["y"]), (G.nodes[v]["x"], G.nodes[v]["y"])])


def yakin_m(G, alan):
    """Her kenarin `alan` (yikik binalar + R) icinde kalan uzunlugu 'yikik_m' olarak yazilir."""
    from shapely.prepared import prep
    p = prep(alan)
    for u, v, d in G.edges(data=True):
        g = kenar_geometri(G, u, v, d)
        d["yikik_m"] = g.intersection(alan).length if p.intersects(g) else 0.0


def rota_olc(G, s, t):
    """-> (gercek uzunluk m, yikik bina yakininda gecen m) ya da None (acik rota yok). Maliyet: edge_cost (degismez)."""
    try:
        yol = nx.shortest_path(G, s, t, weight=edge_cost)
    except nx.NetworkXNoPath:
        return None
    k = [_kullanilan(G, u, v) for u, v in zip(yol[:-1], yol[1:])]
    return sum(d["length"] for d in k), sum(d["yikik_m"] for d in k)


def ciftler(G, n=N, tohum=TOHUM):
    rnd, dugum = random.Random(tohum), sorted(G.nodes)
    return [tuple(rnd.sample(dugum, 2)) for _ in range(n)]


def karsilastir(temiz, modelli, cift, kappa=KAPPA):
    """-> [n, 3, 2] dizi (uzunluk, yikik yakini); acik rota yoksa nan. Sira DURUMLAR."""
    graflar = (temiz, modelli, guvenli_graf(modelli, kappa))
    return np.array([[rota_olc(G, s, t) or (np.nan, np.nan) for G in graflar] for s, t in cift], float)


def yollar(G, kosul=lambda d: True):
    """Tekil yollar: cift yonlu yol bir kez (K-15 ile ayni anahtar). -> [kenar verisi]"""
    out = {}
    for u, v, d in G.edges(data=True):
        o = d.get("osmid")
        if kosul(d):
            out.setdefault((min(u, v), max(u, v), tuple(sorted(o)) if isinstance(o, list) else o, round(d["length"], 2)), d)
    return list(out.values())


def f(x, n=0):
    return "{:,.{}f}".format(x, n).replace(",", " ").replace(".", ",")


def rapor(A, modelli):
    acik, ortak = ~np.isnan(A[:, :, 0]), ~np.isnan(A[:, :, 0]).any(1)
    out = ["# Modelin rotaya etkisi (K-18)\n",
           "Saha {}, harita {}, {} cift (tohum {}), kappa {}, R {} m. Uc durumda da acik rotasi olan cift: {}.\n".format(
               SAHA, TARIH, len(A), TOHUM, f(KAPPA), f(R), int(ortak.sum())),
           "| Durum | Acik rota | Ort. uzunluk (m) | Medyan uzunluk (m) | Yikik binaya 25 m'den yakin yol, ort. (m) | Boyle yolu hic olmayan rota |",
           "|---|---|---|---|---|---|"]
    for i, ad in enumerate(DURUMLAR):
        L, y = A[ortak, i, 0], A[ortak, i, 1]
        out.append("| {} | {} / {} (%{}) | {} | {} | {} | %{} |".format(
            ad, int(acik[:, i].sum()), len(A), f(100 * acik[:, i].mean(), 1), f(L.mean()), f(np.median(L)), f(y.mean(), 1),
            f(100 * (y == 0).mean(), 1)))
    out.append("\nAcik rota orani butun ciftlerde; diger sutunlar yalniz uc durumda da acik olan ciftlerde.")
    for i in (1, 2):
        fark = A[ortak, i, :] - A[ortak, 0, :]
        out.append("- {} - {}: uzunluk ort. {} m; yikik yakini ort. {} m (azalan cift {}, artan {}, ayni {}).".format(
            DURUMLAR[i], DURUMLAR[0], f(fark[:, 0].mean(), 1), f(fark[:, 1].mean(), 1), int((fark[:, 1] < -0.5).sum()),
            int((fark[:, 1] > 0.5).sum()), int((abs(fark[:, 1]) <= 0.5).sum())))
    hepsi = yollar(modelli)
    kapali = [d for d in hepsi if d.get("neden") == "model"]
    belirsiz = [d for d in hepsi if d.get("model_belirsiz")]
    yikik = [d for d in hepsi if d["yikik_m"] > 0]
    out += ["", "## Modelin kapattigi yollar (cift yonlu yol bir kez)", "",
            "| Yol grubu | Sayi | 25 m yakininda gercek yikik bina var |", "|---|---|---|"]
    for ad, g in (("modelin kapattigi", kapali), ("modelin belirsiz dedigi", belirsiz), ("sahadaki butun yollar", hepsi)):
        n = sum(d["yikik_m"] > 0 for d in g)
        out.append("| {} | {} | {} (%{}) |".format(ad, len(g), n, f(100 * n / max(len(g), 1), 1)))
    n = sum(d.get("neden") == "model" for d in yikik)
    out.append("\nYakininda yikik bina olan {} yolun {} tanesini (%{}) model kapatti.".format(len(yikik), n, f(100 * n / max(len(yikik), 1), 1)))
    return "\n".join(out) + "\n"


def main(argv=None):
    argparse.ArgumentParser(description=__doc__).parse_args(argv)
    import pyproj  # noqa: F401
    from shapely.geometry import box
    from shapely.ops import transform

    from dr.senaryo import MODEL_SAHALARI, saha_grafi
    temiz, kutu, _, _ = saha_grafi(SAHA, TARIH)
    if temiz.graph["crs"] != "EPSG:32637" and pyproj.CRS(temiz.graph["crs"]).to_epsg() != 32637:
        raise SystemExit("beklenmeyen graf projeksiyonu")
    tr = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:32637", always_xy=True).transform
    Y = yikik_binalar(transform(tr, box(*kutu)).buffer(R))
    yakin_m(temiz, unary_union([p.buffer(R) for p in Y]))
    modelli = temiz.copy()
    kap, bel = M.uygula(modelli, M.oku(ROOT / M.dosya(MODEL_SAHALARI[SAHA]["isaret"]), modelli.graph["crs"]), R=R, kural="25m")  # K-18 olcumu
    metin = rapor(karsilastir(temiz, modelli, ciftler(temiz)), modelli)
    metin += "\nGraf: {} kavsak, {} kenar; model {} kenar kapatti, {} kenari belirsiz yapti (yonlu kenar). BRIGHT yikik bina parcasi: {}.\n".format(
        len(temiz.nodes), len(temiz.edges), kap, bel, len(Y))
    (ROOT / "logs/model_rota_etkisi.md").write_text(metin)
    print(metin)


if __name__ == "__main__":
    main()
