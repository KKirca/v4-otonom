"""Kontrol sahalari: Maxar acik veri katalogundan yalniz istenen kareyi okuyup keser.

Kullanim:
  LC_ALL=C python -m scripts.kontrol_sahasi                 # SAHALAR listesindeki butun kareler
  LC_ALL=C python -m scripts.kontrol_sahasi --saha maras    # tek saha
Cikti: inputs/kontrol/<saha>_<tarih>_<katalog>.tif ve .png (var olan dosya yeniden indirilmez)

maxar_crop.py'den farki: dosya adinda saha var (farkli sahalar birbirinin ustune yazilmaz) ve kare
katalog karosunun kenarina denk gelirse ayni cekimin komsu karolari da okunup birlestirilir.
Goruntuler Maxar Open Data, CC BY-NC 4.0; git'e eklenmez.
"""
import argparse
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np

URL = ("https://raw.githubusercontent.com/opengeos/maxar-open-data/master/"
       "datasets/Kahramanmaras-turkey-earthquake-23.geojson")
KLASOR = "inputs/kontrol"
# saha: (enlem, boylam, [(tarih, katalog no, "once" | "sonra")])
SAHALAR = {
    "maras": (37.5800, 36.9300, [("2022-07-26", "10300100D797E100", "once"),
                                 ("2023-02-08", "10300500D9F8D200", "sonra"),
                                 ("2023-02-11", "10300100E19A4400", "sonra"),
                                 ("2023-02-28", "10300100E3154100", "sonra")]),
    "adiyaman": (37.7613, 38.2760, [("2023-01-18", "10300500D8F90C00", "once"),
                                    ("2023-02-08", "10300500D9F8CC00", "sonra")]),
    "malatya": (38.3550, 38.3090, [("2021-08-18", "104001006D138700", "once"),
                                   ("2023-02-10", "10300100E29F9100", "sonra")]),
    "nurdagi": (37.1771, 36.7383, [("2023-02-11", "10300100E19A4400", "sonra")]),
    "turkoglu": (37.3909, 36.8666, [("2023-02-11", "10300100E19A4400", "sonra")]),
}


def dosya_adi(saha, tarih, katalog, klasor=KLASOR):
    return os.path.join(klasor, "{}_{}_{}.tif".format(saha, tarih, katalog))


def birlestir(parcalar):
    """Ayni pencerenin farkli karolardan okunmus parcalari: bos (0) pikseller sonraki parcadan doldurulur."""
    out = parcalar[0].copy()
    for p in parcalar[1:]:
        bos = (out == 0).all(axis=0)
        out[:, bos] = p[:, bos]
    return out


def bos_oran(data):
    """Uc bandi da 0 olan piksel orani."""
    return float((data[:3] == 0).all(axis=0).mean())


def kare_oku(gdf, katalog, lat, lon, boyut):
    """(data, profile): merkez (lat, lon) olan boyut x boyut metrelik kare, karonun kendi CRS ve pikselinde."""
    import rasterio
    from pyproj import Transformer
    from rasterio.windows import from_bounds
    from shapely.geometry import box

    epsg = int(gdf[gdf["catalog_id"] == katalog]["proj:epsg"].iloc[0])
    x, y = Transformer.from_crs("EPSG:4326", epsg, always_xy=True).transform(lon, lat)
    h = boyut / 2
    kutu = box(x - h, y - h, x + h, y + h)
    aday = gdf[(gdf["catalog_id"] == katalog) & (gdf["proj:epsg"] == epsg)]
    aday = aday[aday.to_crs(epsg).intersects(kutu)]
    if aday.empty:
        raise ValueError("{} cekimi bu noktayi kapsamiyor".format(katalog))
    parcalar, prof = [], None
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY=3, GDAL_HTTP_RETRY_DELAY=2):
        for url in aday["visual"]:
            with rasterio.open(url) as src:
                if prof is None:
                    n = int(round(boyut / src.res[0]))
                win = from_bounds(*kutu.bounds, src.transform).round_offsets()
                win = rasterio.windows.Window(win.col_off, win.row_off, n, n)
                parcalar.append(src.read(window=win, boundless=True, fill_value=0))
                if prof is None:
                    prof = {"driver": "GTiff", "width": n, "height": n, "count": src.count, "dtype": src.dtypes[0],
                            "crs": src.crs, "transform": src.window_transform(win), "compress": "deflate"}
    return birlestir(parcalar), prof


def kes(gdf, saha, lat, lon, tarih, katalog, boyut=1000.0, klasor=KLASOR):
    import rasterio
    from PIL import Image
    yol = dosya_adi(saha, tarih, katalog, klasor)
    if not os.path.exists(yol):
        data, prof = kare_oku(gdf, katalog, lat, lon, boyut)
        gecici = yol + ".yarim"
        with rasterio.open(gecici, "w", **prof) as dst:
            dst.write(data)
        Image.fromarray(np.moveaxis(data[:3], 0, -1)).save(yol.replace(".tif", ".png"))
        os.replace(gecici, yol)
    with rasterio.open(yol) as r:
        return yol, r.shape, r.res[0], bos_oran(r.read())


def main():
    import geopandas as gpd
    ap = argparse.ArgumentParser()
    ap.add_argument("--saha", choices=sorted(SAHALAR), default=None)
    ap.add_argument("--boyut", type=float, default=1000.0, help="kare kenari (m)")
    ap.add_argument("--klasor", default=KLASOR)
    a = ap.parse_args()
    os.makedirs(a.klasor, exist_ok=True)
    gdf = gpd.read_file(URL)
    isler = [(s, la, lo, t, k) for s, (la, lo, kareler) in SAHALAR.items() if a.saha in (None, s)
             for t, k, _ in kareler]
    print("dosya,boyut_px,piksel_m,bos_oran,gsd_m,bakis_acisi_derece")
    with ThreadPoolExecutor(5) as h:
        for (s, la, lo, t, k), (yol, bicim, piksel, bos) in zip(
                isler, h.map(lambda i: kes(gdf, *i, boyut=a.boyut, klasor=a.klasor), isler)):
            satir = gdf[gdf["catalog_id"] == k].iloc[0]
            print("{},{}x{},{:.3f},{:.4f},{},{}".format(yol, bicim[0], bicim[1], piksel, bos, satir["gsd"],
                                                        satir["view:off_nadir"]), flush=True)


if __name__ == "__main__":
    main()
