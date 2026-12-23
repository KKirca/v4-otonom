"""Koordinatli bir etiket dosyasini Maxar acik goruntusunun ustune cizer (veri seti incelemesi, model yok).

python -m scripts.veri_ciz --etiket <vektor dosyasi> --ad hotosm_tur --katalog 10300100E19A4400 --cikti outputs/veri_hotosm_tur.png
"""
import argparse

import numpy as np

KATALOG = "https://raw.githubusercontent.com/opengeos/maxar-open-data/master/datasets/{}.geojson"
OLAY = "Kahramanmaras-turkey-earthquake-23"


def noktalar_sec(x, y, n=5, ara=1500.0, tohum=0):
    """Birbirinden en az `ara` metre uzak, en cok n nokta (karisik sirayla). Donus: indeksler."""
    sira, sec = np.random.default_rng(tohum).permutation(len(x)), []
    for i in sira:
        if all(np.hypot(x[i] - x[j], y[i] - y[j]) >= ara for j in sec):
            sec.append(int(i))
        if len(sec) == n:
            break
    return sec


def oku(url, x, y, kenar, epsg, piksel=0.4):
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import from_origin
    from rasterio.vrt import WarpedVRT
    n = int(kenar / piksel)
    T = from_origin(x - kenar / 2, y + kenar / 2, piksel, piksel)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY=4, GDAL_HTTP_RETRY_DELAY=3):
        with rasterio.open(url) as r, WarpedVRT(r, crs=epsg, transform=T, width=n, height=n, resampling=Resampling.bilinear) as v:
            return np.moveaxis(v.read([1, 2, 3]), 0, -1)


def main():
    import geopandas as gpd
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from concurrent.futures import ThreadPoolExecutor
    from shapely.geometry import box
    ap = argparse.ArgumentParser()
    ap.add_argument("--etiket", required=True)
    ap.add_argument("--olay", default=OLAY)
    ap.add_argument("--katalog", nargs="+", required=True, help="Maxar catalog_id; ilk uygun olan kullanilir")
    ap.add_argument("--kenar", type=float, default=200.0)
    ap.add_argument("--cikti", required=True)
    a = ap.parse_args()
    g = gpd.read_file(a.etiket)
    g = g[g.geometry.notna() & g.geom_type.isin(["Polygon", "MultiPolygon"])].to_crs(4326)
    epsg = g.estimate_utm_crs()
    k = gpd.read_file(KATALOG.format(a.olay))
    c = g.geometry.representative_point()
    u = c.to_crs(epsg)
    fig, ax = plt.subplots(2, 5, figsize=(25, 10.4))
    adaylar, kullan = [], k[k["catalog_id"].isin(a.katalog)]
    icinde = np.array(c.within(kullan.union_all()))
    ix = np.flatnonzero(icinde)
    print("poligon", len(g), "| cekimlerin icinde", len(ix))
    for j in noktalar_sec(np.array(u.x)[ix], np.array(u.y)[ix]):
        i = ix[j]
        h = kullan[kullan.contains(c.iloc[i])].iloc[0]
        adaylar.append((h, u.iloc[i].x, u.iloc[i].y))
    with ThreadPoolExecutor(5) as h:
        im = list(h.map(lambda t: oku(t[0]["visual"], t[1], t[2], a.kenar, epsg), adaylar))
    gu = g.to_crs(epsg)
    for q, ((h, x, y), m) in enumerate(zip(adaylar, im)):
        r = a.kenar / 2
        for s in (0, 1):
            ax[s, q].imshow(m, extent=(x - r, x + r, y - r, y + r))
            ax[s, q].axis("off")
        gu[gu.intersects(box(x - r, y - r, x + r, y + r))].boundary.plot(ax=ax[0, q], color="red", linewidth=1.6)
        ax[0, q].set_xlim(x - r, x + r)
        ax[0, q].set_ylim(y - r, y + r)
        ax[0, q].set_title("{} {}".format(str(h["datetime"])[:10], h["catalog_id"]), fontsize=11)
        print(q, h["catalog_id"], str(h["datetime"])[:10], c.iloc[ix[0]].geom_type, round(x), round(y))
    fig.tight_layout()
    fig.savefig(a.cikti, dpi=70)


if __name__ == "__main__":
    main()
